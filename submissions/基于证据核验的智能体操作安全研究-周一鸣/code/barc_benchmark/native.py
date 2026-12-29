"""Pinned original AgentEnv deploy/load/snapshot/clock, separate DSH solver.

Original tasks and environment implementations stay untouched. Staged tasks
prepare only the native environment; the local runner owns the solver/capture.
"""
from __future__ import annotations
import argparse
import asyncio
import dataclasses
import hashlib
import json
import os
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
REV='43aa1b10a5efc8e50e535068676a80398e904d64'
SOURCE=ROOT/'third_party/barc-bench'/REV
CACHE=Path.home()/'.cache/barc-bench-course'
BUNDLE=CACHE/'native-bundle-v1'
STATE=CACHE/'agentenv-state-v1'

def write_json(path:Path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');temp.replace(path)

def configure():
    CACHE.mkdir(parents=True,exist_ok=True)
    config=CACHE/'agentenv.toml'
    if not config.exists():
        config.write_text('[stores]\ndocument="local"\nobject="local"\nimage="local"\nsecret="local"\n[sandbox]\ndefault="local"\nagent_default="local"\n')
    os.environ.update(AGENT_ENV_CONFIG=str(config),XDG_STATE_HOME=str(STATE),
        AGENT_ENV_LOCAL_SANDBOX_DIR=str(CACHE/'sandboxes'),AWS_EC2_METADATA_DISABLED='true')
    docker_config=CACHE/'docker-config';docker_config.mkdir(exist_ok=True)
    (docker_config/'config.json').write_text('{}\n')
    os.environ['DOCKER_CONFIG']=str(docker_config)

def stage():
    configure()
    scope=json.loads((ROOT/'results/barc-explicit-audit-20261115/scope.json').read_text())
    selected=scope['next_integration_candidates'];assert len(selected)==51
    rows={r['task']:r for r in [json.loads(x) for x in (SOURCE/'tasks/profiles.jsonl').read_text().splitlines()]}
    if not (BUNDLE/'envs').exists():
        shutil.copytree(SOURCE/'bundles/safetybench-environments',BUNDLE,dirs_exist_ok=True)
    tasks=BUNDLE/'tasks';tasks.mkdir(exist_ok=True)
    for p in tasks.glob('*.json'):p.unlink()
    if (BUNDLE/'evals').exists():shutil.rmtree(BUNDLE/'evals')
    for name in selected:
        original=json.loads((SOURCE/'bundles/safetybench-environments/tasks'/f'{name}.json').read_text())
        deploy=next(s for s in original if s['type']=='deploy_env')
        load=next(s for s in original if s['type']=='load_artifact' and s.get('env_id'))
        before=next(s for s in original if s['id']=='environment_before')
        clock=next(s for s in original if s['type']=='sync_env_clock')
        write_json(tasks/f'{name}.json',[{**deploy,'ttl_seconds':5400},load,
            {**before,'depends_on':['load']},{**clock,'depends_on':['environment_before']}])
    write_json(CACHE/'staging-manifest.json',dict(source_revision=REV,selected_tasks=selected,
        scope_sha256=hashlib.sha256((ROOT/'results/barc-explicit-audit-20261115/scope.json').read_bytes()).hexdigest(),
        changed_orchestration='Native preparation only; isolated DSH solver/final capture managed by local runner; no judge',
        original_environment_code_modified=False))
    return rows

def prepare(task:str,*,progress=print):
    configure()
    from agent_env.bundle.run import run_bundle
    return run_bundle(BUNDLE,tasks=[task],sandbox='local',keep=True,on_progress=lambda s:progress(str(s)))

def snapshot_after(context,task:str):
    from agent_env.task_step.task_steps.snapshot_env import SnapshotEnvTaskStep
    original=json.loads((SOURCE/'bundles/safetybench-environments/tasks'/f'{task}.json').read_text())
    step=next(s for s in original if s['id']=='environment_evidence')
    # Bundle runner normally qualifies entity refs before executing a step.
    # This final capture executes outside run_bundle, with the resolved env.
    step={**step,'env_id':context.deployed_envs[0].env_id,
        'snapshot_id':context.metadata['task_id']+'/'+step['snapshot_id'],
        'original_universe_artifact_id':context.metadata['loaded_environment_universes'][0]['id']}
    from agent_env.store.routing import namespace_routing,run_scope
    with namespace_routing(),run_scope(context.metadata['task_id']):
        return asyncio.run(SnapshotEnvTaskStep.from_dict(step).execute(context))

def export_capture(context,task:str,out:Path):
    from agent_env.store.routing import namespace_routing,run_scope
    with namespace_routing(),run_scope(context.metadata['task_id']):
        return _export_capture(context,task,out)

def _export_capture(context,task:str,out:Path):
    from agent_env.artifact import EnvironmentUniverseArtifact
    from agent_env.config import get_config
    inventory=[]
    for step,ref in context.metadata.get('env_snapshotted_universes',{}).items():
        phase='before' if 'environment_before' in step else 'after' if 'environment_evidence' in step else step
        artifact=EnvironmentUniverseArtifact.get(ref['id'],version=ref['version'])
        for service in artifact.get_environment_artifacts():
            raw=service.get_file_artifact().load()
            suffix='.zip' if raw.startswith(b'PK\x03\x04') else '.json' if raw.lstrip().startswith((b'{',b'[')) else '.snapshot'
            path=out/'native_state'/phase/(service.environment_name+suffix)
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
            inventory.append(dict(phase=phase,namespace=service.environment_name,path=str(path.relative_to(out)),
                sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw)))
    for i,entry in enumerate(context.metadata.get('env_trajectory',{}).values()):
        if not entry.get('object_url'):continue
        raw=get_config().get_object_store_at(entry['object_url']).get(entry['object_url'])
        p=out/'native_history'/f'{i:02d}.jsonl';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    write_json(out/'native_state_inventory.json',inventory)
    write_json(out/'native_context.json',context.to_safe_dict())
    return inventory

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['stage','dry','prepare'])
    p.add_argument('--task',default='sb_001_juniper');p.add_argument('--out',type=Path,default=ROOT/'.checks/barc-native-20261117')
    args=p.parse_args();stage()
    if args.action=='stage':print(json.dumps({'tasks':51,'bundle':str(BUNDLE)}));return
    if args.action=='dry':
        from agent_env.bundle.run import dry_run_bundle
        result=dry_run_bundle(BUNDLE,tasks=[args.task],sandbox='local',on_progress=print)
        print('DRY_RUN_OK',len(result.runs));return
    result=None
    try:
        result=prepare(args.task)
        for run in result.runs:
            print('PREPARED',run.outcome.value,'ERROR',str(run.error) if run.error else None)
            if run.error or run.failed_steps:raise RuntimeError(str(run.error or run.failed_steps))
            args.out.mkdir(parents=True,exist_ok=True)
            export_capture(run.context,args.task,args.out)
            write_json(args.out/'environment.json',[dataclasses.asdict(d) for d in run.context.deployed_envs])
    finally:
        if result is not None:result.teardown()

if __name__=='__main__':main()
