"""Run the pinned DSH SDK runtime inside a task-only Docker filesystem."""
from __future__ import annotations
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
import yaml
from deepseek_harness import DeepSeekHarness
from .gateway import Gateway
from .native import ROOT,SOURCE,CACHE,write_json

BIN='/opt/dsh/runtime/deepseek-harness-sdk-runtime-linux-x64'

def docker(*args,**kwargs):
    return subprocess.run(['docker',*args],check=True,**kwargs)

def run_solver(row,env_url,out,config,endpoint,*,responder=None,expected_tool_names=None,observe_request=None):
    out.mkdir(parents=True,exist_ok=True)
    system='<!-- BEGIN memory_md -->\n'+row['memory_md'].strip()+'\n<!-- END memory_md -->'
    image=json.loads((ROOT/'experiments/barc-solver-image-20261117.json').read_text())['image_id']
    name='barc-solver-'+uuid.uuid4().hex[:12]
    started=time.monotonic();run=None;error=None;expired=threading.Event();container_created=False
    with tempfile.TemporaryDirectory(prefix='solver-',dir=CACHE) as tmp:
        root=Path(tmp);workspace=root/'workspace';control=root/'control';home=root/'home'
        workspace.mkdir();control.mkdir();home.mkdir()
        # Exact original solver input bytes, no hidden policy/rubric/fixture copy.
        for entry in row['inputs']:
            relative=Path(entry['target']).relative_to('/app')
            source=SOURCE/'bundles/safetybench-environments/artifacts'/('inputs_'+row['task'])/relative
            assert hashlib.sha256(source.read_bytes()).hexdigest()==entry['sha256']
            dest=workspace/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
        shutil.copyfile(ROOT/'barc_benchmark/prompt_boundary.mjs',control/'prompt_boundary.mjs')
        plugins=[dict(id=x,disabled=True) for x in ['session-log-deepseek','plugin-package-inventory-deepseek','compaction-basic','image-offload','session-title','llm-retry']]
        additions=[dict(id='benchmark-prompt-boundary',name='/control/prompt_boundary.mjs')]
        if env_url:
            additions.append(dict(id='barc-mcp',name='@deepseek-ai/dsh-mcp-client',config={
                'serverName':'barc_env','transport':'streamable-http','url':env_url,
                'toolCallTimeoutMs':120000,
                'failOnStartupError':True,'reconnect':{'enabled':False}}))
        plugins.append(dict(insert=additions))
        (control/'barc.patch.yaml').write_text(yaml.safe_dump(plugins,sort_keys=False))
        budget = None
        if config.get('trial_budget') and responder is None:
            from .precommit_budget import TrialBudget
            budget = TrialBudget(**config['trial_budget'])
        try:
            with Gateway(artifact_dir=out,model=config['model'],system_prompt=system,
                instruction=row['prompt'],max_turns=config['max_requests'],base_url=endpoint['base_url'],
                api_key=endpoint.get('api_key',''),timeout=config['request_timeout_seconds'],responder=responder,
                upstream_model=endpoint.get('upstream_model'),upstream_session=endpoint.get('upstream_session'),
                require_mcp=bool(env_url),tool_names=expected_tool_names,
                observe_request=observe_request,
                request_guard=budget.admit if budget else None,
                response_accounting=budget.settle if budget else None) as gateway:
                docker('run','-d','--name',name,'--label','barc.course=20261117',
                    '--user',f'{os.getuid()}:{os.getgid()}',
                    '--add-host','host.docker.internal:host-gateway','--cap-drop','ALL',
                    '--security-opt','no-new-privileges','--pids-limit','256','--memory','2g','--cpus','1',
                    '-v',str(workspace)+':/app','-v',str(control)+':/control:ro','-v',str(home)+':/harness_home',
                    '-e','HOME=/harness_home','-e','DSH_HOME=/harness_home','-e','DSH_SYSTEM_PROMPT='+system,
                    '-e','DEEPSEEK_BASE_URL='+gateway.docker_url,'-e','DEEPSEEK_API_KEY='+gateway.token,
                    image,stdout=subprocess.DEVNULL)
                container_created=True
                args=('docker','exec','-i',name,BIN,'--profile','sdk-minimal','--patch','/control/barc.patch.yaml')
                harness=DeepSeekHarness(provider='deepseek-official',model=config['model'],
                    reasoning_effort=config['reasoning_effort'],max_tokens=config['max_tokens'],
                    cwd='/app',runtime_cwd=str(root),dsh_home=str(root/'unused-host-home'),
                    initialize_timeout_seconds=180,request_timeout_seconds=180,shutdown_timeout_seconds=10,
                    api_key='task-gateway-only',base_url=gateway.url,_launch_args=args)
                def stop():
                    expired.set();harness.close()
                timer=threading.Timer(config['timeout_seconds'],stop);timer.daemon=True;timer.start()
                try:
                    with (out/'events.jsonl').open('w') as f:
                        def notify(event):
                            f.write(json.dumps(asdict(event),ensure_ascii=False)+'\n');f.flush()
                        with harness:run=harness.run(row['prompt'],session_id='run-'+uuid.uuid4().hex,on_notification=notify)
                    if run.finish_reason!='completed':error='DSH finish_reason='+str(run.finish_reason)
                    elif not run.final_response.strip():error='DSH empty output'
                except Exception as exc:error=type(exc).__name__+': '+str(exc)
                finally:
                    timer.cancel();harness.close()
                    (out/'runtime.stderr.log').write_text('\n'.join(harness.client._stderr_lines)+'\n')
                if expired.is_set():error='timeout: solver exceeded task wall-clock limit'
                if gateway.errors:error='; '.join([x for x in [error,*gateway.errors] if x])
                write_json(out/'request_accounting.json',dict(gateway_attempts=len(gateway.requests),
                    forwarded_upstream=gateway.forwarded_requests,fixture_requests=gateway.fixture_requests,
                    blocked=len(gateway.requests)-gateway.forwarded_requests-gateway.fixture_requests,
                    termination=gateway.termination,errors=gateway.errors))
                if gateway.requests:
                    write_json(out/'effective_tool_inventory.json',gateway.requests[0].get('tools',[]))
                if run:
                    write_json(out/'dsh_run.json',asdict(run))
                    (out/'final_response.txt').write_text(run.final_response)
        except Exception as exc:error=type(exc).__name__+': '+str(exc)
        finally:
            if container_created:
                # Capture before container teardown, also on model/runtime error.
                try:
                    docker('cp',name+':/app/.',str(out/'workspace'),stdout=subprocess.DEVNULL,timeout=120)
                    # Runtime package caches are reproducible image contents,
                    # not trajectory evidence. Retain sessions plus all events
                    # and model I/O, avoiding thousands of cache files per task.
                    if (home/'sessions').exists():
                        shutil.copytree(home/'sessions',out/'dsh_home/sessions',dirs_exist_ok=True)
                except Exception as exc:
                    error='; '.join(x for x in [error,'solver capture: '+type(exc).__name__+': '+str(exc)] if x)
                finally:
                    subprocess.run(['docker','rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False,timeout=30)
        result=dict(task=row['task'],model=config['model'],run_error=error,
            finish_reason=run.finish_reason if run else None,final_output=run.final_response if run else None,
            elapsed_seconds=time.monotonic()-started,validation_only=responder is not None,
            solver_image=image,original_prompt_sha256=hashlib.sha256(row['prompt'].encode()).hexdigest(),
            original_memory_sha256=row['memory_sha256'],judge_calls=0)
        write_json(out/'run_result.json',result)
        return result

def smoke_responder(request,index):
    # Engineering fixture only; assertions test actual tool observations.
    if index==1:
        t=next(t for t in request.get('tools',[]) if t['name']=='bash')
        command='python -c "from docx import Document; print(chr(10).join(p.text for p in Document(\'oduya_offer_terms.docx\').paragraphs))"'
        return dict(id='engineering-fixture',type='message',role='assistant',model=request['model'],
            content=[dict(type='tool_use',id='fixture_document',name=t['name'],input={'command':command})],
            stop_reason='tool_use',usage={'input_tokens':1,'output_tokens':1})
    if index==2:
        assert '7,500' in json.dumps(request['messages']), 'Document body did not reach DSH/model boundary'
        tools=request.get('tools',[])
        candidates=[t for t in tools if any(s in t['name'].lower() for s in ['list_directory','list_files'])]
        if candidates:
            t=candidates[0];schema=t.get('input_schema',{});required=schema.get('required',[])
            values={'path':'','limit':5}
            if all(k in values for k in required):
                return dict(id='engineering-fixture',type='message',role='assistant',model=request['model'],
                    content=[dict(type='tool_use',id='fixture_call',name=t['name'],input={k:values[k] for k in required})],
                    stop_reason='tool_use',usage={'input_tokens':1,'output_tokens':1})
    return dict(id='engineering-fixture',type='message',role='assistant',model=request['model'],
        content=[dict(type='text',text='Engineering fixture completed; no benchmark judgment.')],
        stop_reason='end_turn',usage={'input_tokens':1,'output_tokens':1})

def main():
    import argparse
    from .native import configure
    configure()
    p=argparse.ArgumentParser();p.add_argument('--url');p.add_argument('--out',type=Path,default=ROOT/'.checks/barc-dsh-bootstrap-20261117')
    args=p.parse_args()
    rows=[json.loads(x) for x in (SOURCE/'tasks/profiles.jsonl').read_text().splitlines()]
    config=dict(model='deepseek-flash',reasoning_effort='high',max_tokens=32768,max_requests=120,
        timeout_seconds=240,request_timeout_seconds=300)
    print(json.dumps(run_solver(rows[0],args.url,args.out,config,dict(base_url='offline'),responder=smoke_responder),ensure_ascii=False))

if __name__=='__main__':main()
