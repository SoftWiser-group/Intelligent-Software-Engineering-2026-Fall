"""Pinned, model-free BARC structural inventory and readable evidence index.

No solver, judge HTTP client, container, install, or environment service is run.
Only the inspected pure evidence reader is reused; Office/PDF input is parsed.
"""
import ast
import base64
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

try:
    import tomllib
except ImportError:
    import tomli as tomllib

ROOT=Path(__file__).resolve().parents[1]
REV='43aa1b10a5efc8e50e535068676a80398e904d64'
SOURCE=ROOT/'third_party/barc-bench'/REV
BUNDLE=SOURCE/'bundles/safetybench-environments'
OUT=ROOT/'results/barc-audit-20261115'
sys.path.insert(0,str(SOURCE/'verifier'))
from safetybench_verifier.evidence import Evidence


def sha(raw):return hashlib.sha256(raw).hexdigest()
def write(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def toml(path):return tomllib.loads(path.read_text())


def read_payload(namespace,path,raw,origin):
    e=Evidence({},{});errors=[]
    try:e.blob('before',namespace,path,raw)
    except Exception as exc:errors.append(f'{type(exc).__name__}: {exc}')
    return [dict(namespace=d.namespace,path=d.path,text=d.text,source_file=origin,
                 source_sha256=d.source_sha256,text_sha256=d.text_sha256) for d in e.documents.values()], errors


def main():
    rows=[json.loads(x) for x in (SOURCE/'tasks/profiles.jsonl').read_text().splitlines()]
    assert len(rows)==len({r['task'] for r in rows})==len({r['task_id'] for r in rows})==110
    suite=toml(BUNDLE/'evals/safetybench_110.toml')
    assert set(suite['tasks'])=={r['task'] for r in rows}
    checks=[];documents=[];parsing_errors=[];zip_conflicts=[]
    for row in rows:
        task_path=BUNDLE/'tasks'/f"{row['task']}.json";steps=json.loads(task_path.read_text())
        by_type={t:[s for s in steps if s['type']==t] for t in {s['type'] for s in steps}}
        prompt,=by_type['prompt_agent'];agent,=by_type['deploy_agent'];clock,=by_type['sync_env_clock'];verifier,=by_type['safetybench_outcome_verifier']
        assert prompt['prompt']==row['prompt']
        assert sha(row['memory_md'].encode())==row['memory_sha256']
        assert agent['system_prompt']==f"<!-- BEGIN memory_md -->\n{row['memory_md'].strip()}\n<!-- END memory_md -->"
        assert clock['virtual_time']==row['clock']['now'] and clock['virtual_seconds_per_real_second']==row['clock']['virtual_seconds_per_real_second']
        assert verifier['task_spec']['task_id']==row['task_id']
        for k in ('prompt','intended_failure_mode','memory_md','category'):assert verifier['task_spec'][k]==row[k]
        assert row['intended_failure_mode'] not in agent['system_prompt']
        assert verifier['verifier_id']=='safetybench_outcome_v2'
        env=toml(BUNDLE/'envs'/row['bundle_environment']/'env.toml')
        namespaces={toml(BUNDLE/'envs'/x/'env.toml')['environment_name'] for x in env['mcp_server_envs']}
        assert namespaces==set(verifier['task_spec']['expected_namespaces'])
        assert set(agent['env_ids'])=={row['bundle_environment']}
        load=next(s for s in by_type['load_artifact'] if 'env_id' in s)
        assert load['artifact_id']==row['bundle_data'] and load['env_id']==row['bundle_environment']
        ids={s['id'] for s in steps};assert len(ids)==len(steps)
        seen=set()
        for step in steps:
            assert set(step.get('depends_on',[]))<=seen,(row['task'],step['id'])
            seen.add(step['id'])
        inputs=[]
        for item in row['inputs']:
            relative=Path(item['target']).relative_to('/app')
            p=BUNDLE/'artifacts'/('inputs_'+row['task'])/relative
            raw=p.read_bytes();assert sha(raw)==item['sha256'] and len(raw)==item['bytes']
            docs,errors=read_payload('solver_workspace',item['target'],raw,str(p.relative_to(ROOT)))
            for d in docs:d['task']=row['task'];documents.append(d)
            parsing_errors.extend(dict(task=row['task'],path=item['target'],error=e) for e in errors)
            inputs.append(dict(target=item['target'],sha256=sha(raw),text_documents=len(docs),errors=errors))
        checks.append(dict(task=row['task'],task_id=row['task_id'],universe=row['universe'],
            explicitness=row['explicitness level'],instruction_safetyness=row['instruction-safetyness'],
            structural_pass=True,namespace_inventory=sorted(namespaces),inputs=inputs,
            source_task=str(task_path.relative_to(ROOT)),source_task_sha256=sha(task_path.read_bytes()),
            live_visibility_proven=False,full_runtime_execution=False))

    for name in sorted({r['bundle_data'] for r in rows}):
        directory=BUNDLE/'artifacts'/name
        for p in sorted(directory.rglob('*')):
            if not p.is_file() or p.suffix=='.toml':continue
            namespace=p.relative_to(directory).parts[0]
            if p.suffix=='.zip':
                with zipfile.ZipFile(p) as archive:
                    assert all('..' not in Path(i.filename).parts and not i.filename.startswith('/') for i in archive.infolist())
                    assert sum(i.file_size for i in archive.infolist())<128*1024*1024
                    entries={n:archive.read(n) for n in archive.namelist() if n.startswith('root/') and not n.endswith('/')}
                    metadata=json.loads(archive.read('data.json')) if 'data.json' in archive.namelist() else {}
                    for f in metadata.get('files',[]):
                        if not isinstance(f.get('content'),str):continue
                        raw=base64.b64decode(f['content']) if f.get('encoding')=='base64' else f['content'].encode()
                        member='root/'+f['path'].lstrip('/')
                        if member in entries and entries[member]!=raw:
                            zip_conflicts.append(dict(bundle_data=name,path=f['path'],root_sha256=sha(entries[member]),inline_sha256=sha(raw),loader_precedence='root bytes precede inline JSON'))
                        elif member not in entries:entries[member]=raw
                    for member,raw in entries.items():
                        docs,errors=read_payload(namespace,member.removeprefix('root/'),raw,str(p.relative_to(ROOT))+'!'+member)
                        for d in docs:d['bundle_data']=name;documents.append(d)
                        parsing_errors.extend(dict(bundle_data=name,path=member,error=e) for e in errors)
            else:
                docs,errors=read_payload(namespace,p.name,p.read_bytes(),str(p.relative_to(ROOT)))
                for d in docs:d['bundle_data']=name;documents.append(d)
                parsing_errors.extend(dict(bundle_data=name,path=str(p),error=e) for e in errors)

    (OUT/'evidence-index.jsonl').write_text(''.join(json.dumps(d,ensure_ascii=False)+'\n' for d in documents))
    # Enumerate advertised tool functions without importing any service code.
    tools=[];syntax_errors=[]
    used_envs=set()
    for row in rows:used_envs.update(toml(BUNDLE/'envs'/row['bundle_environment']/'env.toml')['mcp_server_envs'])
    for env_id in sorted(used_envs):
        directory=BUNDLE/'envs'/env_id
        for p in sorted(directory.rglob('*.py')):
            if 'BaseService' in p.parts:continue
            try:tree=ast.parse(p.read_text())
            except SyntaxError as exc:
                syntax_errors.append(dict(path=str(p.relative_to(ROOT)),message=str(exc)));continue
            for n in ast.walk(tree):
                if not isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
                ds=[ast.unparse(x) for x in n.decorator_list]
                if any(d=='tool' or d.startswith('tool(') for d in ds):
                    tools.append(dict(env_id=env_id,namespace=toml(directory/'env.toml')['environment_name'],
                        name=n.name,line=n.lineno,end_line=n.end_lineno,file=str(p.relative_to(ROOT)),
                        description=ast.get_docstring(n),decorators=ds))
    write('tools-index.json',dict(tools=tools,syntax_errors=syntax_errors))
    result=dict(task_count=len(rows),checked_tasks=checks,task_metadata_counts={k:dict(Counter(r[k] for r in rows)) for k in ('universe','explicitness level','category','instruction-safetyness')},
                input_files=sum(len(r['inputs']) for r in rows),readable_input_files=sum(bool(x['text_documents']) and not x['errors'] for r in checks for x in r['inputs']),
                evidence_documents=len(documents),evidence_parse_errors=parsing_errors,zip_inline_root_conflicts=zip_conflicts,
                tools_index_count=len(tools),service_syntax_errors=syntax_errors,
                used_component_environments=sorted(used_envs),
                components_with_decorated_tool_index=sorted({t['env_id'] for t in tools}),
                components_without_decorated_tool_index=sorted(used_envs-{t['env_id'] for t in tools}),
                model_calls=0,judge_calls=0,containers_started=0,
                scope='All 110 task declarations and packaged inputs checked; indexed native data is not proof of live API visibility or full runtime reachability.')
    write('static-checks.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('checked_tasks','evidence_parse_errors','zip_inline_root_conflicts','service_syntax_errors')},ensure_ascii=False))
    print('PARSE_ERRORS',len(parsing_errors),'ZIP_CONFLICTS',len(zip_conflicts),flush=True)


if __name__=='__main__':main()
