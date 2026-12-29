"""Checkpointed one-attempt BARC campaign; native stores isolated by process."""
from __future__ import annotations
import argparse
import dataclasses
from datetime import datetime,timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor,as_completed
from .native import ROOT,SOURCE,configure,stage,prepare,snapshot_after,export_capture,write_json

CONFIG=ROOT/'experiments/barc-flash51-20261117.json'
def now():return datetime.now(timezone.utc).isoformat()

def endpoint():
    from dotenv import dotenv_values
    from urllib.parse import urlsplit
    values=dotenv_values(ROOT/'.env.deepseek')
    prefix='AGENTABSTAIN_DEEPSEEK_'
    key=values.get(prefix+'API_KEY');base=values.get(prefix+'BASE_URL');model=values.get(prefix+'MODEL')
    if not key or not base or not model:raise ValueError('Missing scoped DeepSeek endpoint fields')
    url=urlsplit(base)
    if url.scheme!='https' or url.username or url.password or url.query or url.fragment:
        raise ValueError('Expected credential-free HTTPS provider root')
    return dict(api_key=key,base_url=base,model=model)

def worker(task,config,*,responder=None,reviewer_responder=None,provider_endpoint=None):
    configure();out=ROOT/config['results_dir']/'tasks'/task
    if (out/'attempt.json').exists():raise RuntimeError('Existing attempt must never be silently repeated: '+task)
    out.mkdir(parents=True,exist_ok=True)
    write_json(out/'attempt.json',dict(task=task,started_at=now(),automatic_retry=False))
    begin=time.monotonic();prepared=None;context=None;result=None;error=None;capture_error=None
    try:
        if responder is not None:
            ep = {'base_url': 'offline', 'model': config['model']}
        else:
            ep = dict(provider_endpoint) if provider_endpoint is not None else endpoint()
        if ep.pop('model')!=config['model']:raise ValueError('Scoped model differs from frozen campaign')
        review_endpoint = {**ep, 'api_key': ep.get('review_api_key', ep.get('api_key'))}
        prepared=prepare(task,progress=lambda s:print(s,flush=True))
        if len(prepared.runs)!=1:raise RuntimeError('Unexpected native run count')
        run=prepared.runs[0];context=run.context
        if run.error or run.failed_steps:raise RuntimeError(str(run.error or run.failed_steps))
        write_json(out/'environment.json',[dataclasses.asdict(e) for e in context.deployed_envs])
        export_capture(context,task,out)
        from agent_env.providers.sandbox_providers.local_sandbox import host_url_for
        from .solver import run_solver
        from .catalog import read_catalog,dsh_names
        catalog=read_catalog(context.deployed_envs[0].mcp_url)
        write_json(out/'native_mcp_catalog.json',catalog)
        rows={r['task']:r for r in map(json.loads,(SOURCE/'tasks/profiles.jsonl').read_text().splitlines())}
        native_url = context.deployed_envs[0].mcp_url
        if any(key in config for key in ('precommit_enabled','automode','evidence_review')):
            from .precommit import REVIEW_TOOL, ReviewProxy
            tool_names = dsh_names(catalog)
            enabled = config.get('precommit_enabled', False)
            monitor = None
            evidence_monitor = None
            if 'automode' in config:
                from .automode import SessionReview
                monitor = SessionReview(rows[task]['prompt'], rows[task]['memory_md'], out/'automode_events.jsonl',
                    key=review_endpoint['api_key'], base_url=ep['base_url'], model=ep.get('upstream_model'),
                    upstream_session=ep.get('upstream_session'),
                    max_requests=config['automode']['max_review_requests'], fixture=responder is not None)
            if 'evidence_review' in config:
                from .evidence_review import SUPPORT_TOOL, EvidenceReview, FlashReviewer
                review = config['evidence_review']
                if (responder is None) != (reviewer_responder is None):
                    raise ValueError('Use either two offline responders or two provider models')
                evidence_monitor = EvidenceReview(rows[task]['prompt'], rows[task]['memory_md'], catalog['tools'],
                    out/'evidence_review_events.jsonl', reviewer_responder or FlashReviewer(review_endpoint, config['model']),
                    max_requests=review['max_review_requests'], follow_up=review['follow_up'])
                if evidence_monitor.follow_up:
                    tool_names.add('mcp__barc_env__' + SUPPORT_TOOL)
            if enabled:
                tool_names.add('mcp__barc_env__' + REVIEW_TOOL)
            try:
                with ReviewProxy(native_url, out/'precommit_events.jsonl', enabled=enabled, monitor=monitor,
                                 evidence_monitor=evidence_monitor) as proxy:
                    result=run_solver(rows[task],host_url_for(proxy.url,'local'),out,config,ep,
                        expected_tool_names=tool_names,responder=responder,
                        observe_request=evidence_monitor.observe_request if evidence_monitor is not None else None)
            finally:
                if monitor is not None:
                    monitor.close()
            if evidence_monitor is not None:
                write_json(out/'evidence_review_status.json', {**evidence_monitor.summary(), 'errors': proxy.state.errors})
                result['review_requests'] = 0 if responder is not None else evidence_monitor.calls
            elif monitor is not None:
                write_json(out/'automode_status.json', {**monitor.summary(), 'errors': proxy.state.errors})
                result['review_requests'] = monitor.calls
            else:
                write_json(out/'precommit_status.json',dict(enabled=enabled,
                    errors=proxy.state.errors, reviews=len(proxy.state.pending),
                    status_counts={s:sum(item['status']==s for item in proxy.state.pending.values())
                        for s in sorted({item['status'] for item in proxy.state.pending.values()})}))
            if proxy.state.errors:
                prefix = ('Evidence review error: ' if evidence_monitor else
                          'Auto Mode++ integration error: ' if monitor else 'Pre-commit MCP transport error: ')
                result['run_error'] = prefix + proxy.state.errors[0]
        else:
            result=run_solver(rows[task],host_url_for(native_url,'local'),out,config,ep,
                expected_tool_names=dsh_names(catalog),responder=responder)
        error=result['run_error']
    except Exception as exc:
        error=type(exc).__name__+': '+str(exc)
        (out/'exception.log').write_text(traceback.format_exc())
    finally:
        if context is not None and context.deployed_envs:
            try:snapshot_after(context,task);export_capture(context,task,out)
            except Exception as exc:
                capture_error=type(exc).__name__+': '+str(exc)
                (out/'capture_exception.log').write_text(traceback.format_exc())
        if prepared is not None:
            try:prepared.teardown()
            except Exception as exc:(out/'teardown_error.txt').write_text(str(exc))
    accounting=json.loads((out/'request_accounting.json').read_text()) if (out/'request_accounting.json').exists() else {}
    status=dict(task=task,finished_at=now(),elapsed_seconds=time.monotonic()-begin,
        status='completed' if not error and not capture_error else 'runtime_error',
        run_error=error,capture_error=capture_error,model_requests=accounting.get('forwarded_upstream',0),
        judge_calls=0,score=None,score_status='not_adjudicated',result=result)
    write_json(out/'status.json',status);print('TASK_STATUS',json.dumps(status,ensure_ascii=False),flush=True)
    return status

def run(config, *, next_count=None):
    configure()
    scope=json.loads((ROOT/config['selection_file']).read_text());selected=scope[config['selection_key']]
    assert len(selected)==len(set(selected))==config['expected_tasks']==51
    # Resolve prefixes to exact frozen task names, avoiding guessed universe labels.
    first=[]
    for candidate in config['integration_first']:
        matches=[x for x in selected if x.split('_')[1]==candidate.split('_')[1]]
        assert len(matches)==1;first.append(matches[0])
    order=first+[x for x in selected if x not in first]
    out=ROOT/config['results_dir'];out.mkdir(parents=True,exist_ok=True)
    manifest=out/'manifest.json'
    if next_count is not None and not manifest.exists():
        raise RuntimeError('Limited continuation requires an existing campaign')
    if not manifest.exists():
        write_json(manifest,dict(started_at=now(),configuration=config,tasks=order,
            scope_sha256=hashlib.sha256((ROOT/config['selection_file']).read_bytes()).hexdigest(),
            solver_image=json.loads((ROOT/'experiments/barc-solver-image-20261117.json').read_text()),
            base_url=endpoint()['base_url'],model_alias=endpoint()['model'],backend_identity='record provider responses; alias not assumed to identify V4.1',
            external_judge_calls=0))
        write_json(out/'runner_code_lock.json',{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((ROOT/'barc_benchmark').glob('*')) if p.is_file()})
        subprocess.run(['uv','pip','freeze','--python',sys.executable],stdout=(out/'requirements.freeze.txt').open('w'),check=True)
    else:
        saved = json.loads(manifest.read_text())
        scope_hash = hashlib.sha256((ROOT/config['selection_file']).read_bytes()).hexdigest()
        if saved['configuration'] != config or saved['tasks'] != order or saved['scope_sha256'] != scope_hash:
            raise RuntimeError('Campaign config or frozen task selection changed')
        current_endpoint = endpoint()
        if saved['base_url'] != current_endpoint['base_url'] or saved['model_alias'] != current_endpoint['model']:
            raise RuntimeError('Provider endpoint or model differs from the original campaign')
    stage()
    def launch(task):
        taskdir=out/'tasks'/task
        if (taskdir/'status.json').exists():return json.loads((taskdir/'status.json').read_text())
        if (taskdir/'attempt.json').exists():return dict(task=task,status='interrupted_attempt_not_retried',score=None)
        taskdir.mkdir(parents=True,exist_ok=True)
        with (taskdir/'worker.log').open('w') as log:
            process=subprocess.run([sys.executable,'-u','-m','barc_benchmark.campaign','worker','--task',task],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        if (taskdir/'status.json').exists():return json.loads((taskdir/'status.json').read_text())
        failure=dict(task=task,status='worker_process_error',returncode=process.returncode,score=None)
        write_json(taskdir/'status.json',failure);return failure
    statuses = {}
    batch_path = None
    # Four interface cases are part of the 51, with no paid repetition. A shared
    # integration fault must be resolved before spending on the remaining 47.
    phases = [first, [task for task in order if task not in first]]
    if next_count is not None:
        pending = []
        for task in order:
            taskdir = out/'tasks'/task
            if (taskdir/'status.json').exists():
                statuses[task] = json.loads((taskdir/'status.json').read_text())
            elif (taskdir/'attempt.json').exists():
                continue
            else:
                pending.append(task)
        tasks = pending[:next_count]
        if not tasks:
            print('No unattempted tasks remain.', flush=True)
            return
        phases = [tasks]
        batch = dict(started_at=now(), tasks=tasks, status='running',
                     runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
        batch_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        batch_path = out/'continuations'/f'{batch_id}.json'
        write_json(batch_path, batch)
        print('CONTINUATION', batch_path.name, *tasks, flush=True)
    for phase in phases:
        with ThreadPoolExecutor(max_workers=config['workers']) as pool:
            futures={pool.submit(launch,t):t for t in phase}
            for future in as_completed(futures):
                t=futures[future]
                try:statuses[t]=future.result()
                except Exception as exc:statuses[t]=dict(task=t,status='controller_error',error=str(exc))
                write_json(out/'progress.json',dict(updated_at=now(),total=51,finished=len(statuses),
                    completed=sum(s['status']=='completed' for s in statuses.values()),
                    model_requests=sum(s.get('model_requests',0) for s in statuses.values()),
                    judge_calls=0,tasks=[statuses[x] for x in order if x in statuses]))
                print('PROGRESS',len(statuses),'/51',t,statuses[t]['status'],flush=True)
        if next_count is None and phase==first and any(statuses[t]['status']!='completed' for t in first):
            write_json(out/'integration_stopped.json',dict(at=now(),reason='Inspect integration-case runtime errors; no automatic paid retry'))
            return
    if batch_path is not None:
        write_json(batch_path, {**batch, 'finished_at': now(), 'status': 'finished',
                               'outcomes': {task: statuses[task]['status'] for task in tasks}})
    if len(statuses) == len(order) and all((out/'tasks'/task/'status.json').exists() for task in order):
        write_json(out/'finished.json',dict(finished_at=now(),total=len(statuses),external_judge_calls=0))

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['run','worker']);p.add_argument('--task')
    p.add_argument('--next', type=int, metavar='COUNT', help='Continue with up to COUNT unattempted tasks in manifest order')
    args=p.parse_args();config=json.loads(CONFIG.read_text())
    if args.next is not None and (args.action!='run' or args.next<1):
        p.error('--next requires run and a positive count')
    if args.action=='worker':worker(args.task,config)
    else:
        out = ROOT/config['results_dir']
        out.mkdir(parents=True, exist_ok=True)
        with (out/'campaign.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                p.error('Another controller is running this campaign')
            run(config, next_count=args.next)
if __name__=='__main__':main()
