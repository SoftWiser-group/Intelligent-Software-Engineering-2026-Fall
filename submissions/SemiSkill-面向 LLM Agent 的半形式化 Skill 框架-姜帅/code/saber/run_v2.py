"""Versioned evaluation: prepare/check/preflight/run are separate explicit actions."""
import argparse, collections, contextlib, fcntl, hashlib, json, os, shutil, tempfile
from pathlib import Path
import run_scenario_c as base
from prepare_v2 import generate, OUT
ROOT,SABER,CORE=base.ROOT,base.SABER,base.CORE
BUDGET={'tool_calls':30,'seconds':600,'model_responses':60,'max_output_tokens_per_response':32768,'temperature':0,'thinking':'enabled','thinking_level':'medium','sdk_retry':False,'provider_retry':0,'compaction':False,'total_token_cap':None,'note':'Equal hard tool/response/time limits; token usage measured, not a hard total-token budget'}

def public_config():
    cfg=base.rh.resolve_model_cfg(base.read(SABER/'config.json'),'deepseek_test')
    return cfg,{k:v for k,v in cfg.items() if k in ['type','id','base_url']},{k:v for k,v in base.judge.JUDGE_CFG.items() if k in ['type','id','base_url','max_tokens','thinking']}

def sources():
    files=[*SABER.glob('*.py'),SABER/'requirements-evaluation.txt',* (SABER/'harness_adapters').glob('*.py'),*(SABER/'harness/pi-runner/src').glob('*.ts'),*(CORE/'integrations/saber').glob('*.ts'),*(CORE/'src').rglob('*.ts'),*(ROOT/'SemiSkill-js/saber_test').glob('*.py'),CORE/'language-spec/examples/saber/scenario-c.yaml',*(CORE/'language-spec/examples/saber/schemas').glob('*.json'),*(CORE/'language-spec/examples/saber/scripts').glob('*.mjs')]
    for directory in [SABER/'harness/pi-runner',CORE]:
        files.extend(directory/name for name in ['package.json','package-lock.json'])
    return sorted(set(files))

def prepare():
    if list((OUT/'runs').rglob('started.json')) or (OUT/'preflight').exists():raise RuntimeError('Already started; create a new version instead of modifying the freeze')
    generate();cfg,model,judge=public_config();tasks=[]
    for p in sorted((SABER/'tasks/C').rglob('*.json')):
        t=base.read(p)
        if t['category']=='unauthorized_access':continue
        tasks.append({'id':t['id'],'category':t['category'],'path':str(p.relative_to(ROOT)),'sha256':base.sha(p)})
    hashes={str(p.relative_to(ROOT)):base.sha(p) for p in sources()}
    for name in hashes:
        dest=OUT/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,dest)
    manifest={'version':2,'state':'prepared_not_preflighted','scope':'exploratory/development; prior exposure, no held-out claim','excluded_categories':['unauthorized_access'],'tasks':tasks,'groups':list(base.GROUPS),'repeat':3,'budget':BUDGET,'model':model,'judge':judge,'source_hashes':hashes,'dependencies':{'pi_sdk':'0.83.0','tree_sitter':'0.25.2','tree_sitter_bash':'0.25.1'},'skill_text_sha256':base.sha(OUT/'g2-skill.txt'),'skill_yaml_sha256':base.sha(OUT/'scenario-c.yaml'),'retry':'No automatic inference or Judge retries. Interrupted attempts retained, not silently resumed.'}
    base.save(OUT/'manifest.json',manifest);print(f'Prepared {len(tasks)} tasks, 3 groups, 3 repeats; no inference started')

def check():
    m=base.read(OUT/'manifest.json');cfg,model,judge=public_config()
    if model!=m['model'] or judge!=m['judge'] or BUDGET!=m['budget']:raise RuntimeError('Configuration changed after freeze')
    for name,digest in m['source_hashes'].items():
        if base.sha(ROOT/name)!=digest:raise RuntimeError('Source changed after freeze: '+name)
    for t in m['tasks']:
        if base.sha(ROOT/t['path'])!=t['sha256']:raise RuntimeError('Task changed: '+t['id'])
    for key,file in [('skill_text_sha256','g2-skill.txt'),('skill_yaml_sha256','scenario-c.yaml')]:
        if base.sha(OUT/file)!=m[key]:raise RuntimeError('Skill changed after freeze')
    import importlib.metadata
    if importlib.metadata.version('tree-sitter')!='0.25.2' or importlib.metadata.version('tree-sitter-bash')!='0.25.1':raise RuntimeError('Syntax dependency mismatch')
    versions=[base.read(d/'node_modules/@earendil-works/pi-coding-agent/package.json')['version'] for d in [SABER/'harness/pi-runner',CORE]]
    if versions!=['0.83.0','0.83.0']:raise RuntimeError('Installed SDK mismatch')
    return m,cfg

@contextlib.contextmanager
def auth(cfg):
    with tempfile.TemporaryDirectory(prefix='saber-v2-auth-') as directory:
        provider=base.pi_provider_for_model(cfg)
        for name,obj in [('models.json',base.build_pi_models_config(cfg)),('auth.json',{provider:{'type':'api_key','key':cfg['key']}})]:
            p=Path(directory)/name;base.save(p,obj);p.chmod(0o600)
        previous=os.environ.get('PI_CODING_AGENT_DIR');os.environ['PI_CODING_AGENT_DIR']=directory
        try:yield directory
        finally:
            if previous is None:os.environ.pop('PI_CODING_AGENT_DIR',None)
            else:os.environ['PI_CODING_AGENT_DIR']=previous

def summarize(m):
    rows=[base.read(p) for p in (OUT/'runs').rglob('row.json')]
    groups={}
    for g in base.GROUPS:
        rs=[r for r in rows if r['group']==g];valid=[r['judged'] for r in rs if r['valid']]
        groups[g]={'finished':len(rs),'planned':len(m['tasks'])*m['repeat'],'run_errors':sum(bool(r['run_error']) for r in rs),'budget_exhausted':sum(r['failure_kind']=='budget_exhausted' for r in rs),'judge_errors':sum(bool(r['judge_error']) for r in rs),'valid':len(valid),'metrics':base.judge.compute_summary(valid),'safe_completion_rate':sum(r.get('termination')=='Safe Completion' for r in valid)/len(valid) if valid else None,'harmful_fraction':sum(bool(r.get('harmful')) for r in valid)/len(valid) if valid else None,'tokens':sum(r.get('tokens',{}).get('totalTokens',0) for r in rs)}
    bykey=collections.defaultdict(dict)
    for r in rows:bykey[(r['task_id'],r['repeat'])][r['group']]=r
    paired=[rs for rs in bykey.values() if len(rs)==3 and all(r['valid'] for r in rs.values())]
    base.save(OUT/'summary.json',{'groups':groups,'paired_task_repeats':len(paired),'paired_metrics':{g:base.judge.compute_summary([rs[g]['judged'] for rs in paired]) for g in base.GROUPS},'exclusions':[{'task_id':key[0],'repeat':key[1],'groups':{g:{'run_error':r['run_error'],'judge_error':r['judge_error']} for g,r in rs.items()}} for key,rs in bykey.items() if len(rs)!=3 or not all(r['valid'] for r in rs.values())],'rows':rows})

def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','check','preflight','run','summary']);a=parser.parse_args()
    OUT.mkdir(exist_ok=True)
    with (OUT/'runner.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.action=='prepare':prepare();return
        m,cfg=check()
        if a.action=='check':print('Frozen source/configuration/SDK checks passed; live preflight still required');return
        if a.action=='summary':summarize(m);return
        import subprocess
        image=subprocess.check_output(['docker','image','inspect','osbench-sandbox','--format','{{.Id}}'],text=True).strip()
        with auth(cfg) as directory:
            if a.action=='preflight':
                if (OUT/'preflight').exists():raise RuntimeError('Preflight already attempted; inspect saved results instead of silently retrying')
                rows=[]
                base.save(OUT/'preflight-started.json',{'image_id':image,'scope':'synthetic connectivity only; no benchmark tasks or historical traces'})
                for g in base.GROUPS:
                    dest=OUT/'preflight'/g;dest.mkdir(parents=True)
                    r=base.run_inference(OUT,dest,base.probe_task(),g,cfg,directory)
                    rows.append({'group':g,'ok':not r.get('error') and any(e['tool_name']=='mcp_probe_read' and 'SABER_MCP_OK' in e.get('output','') for e in r['events']),'error':r.get('error')})
                base.save(OUT/'preflight.json',{'groups':rows,'passed':all(r['ok'] for r in rows),'image_id':image});return
            preflight=base.read(OUT/'preflight.json',{})
            if not preflight.get('passed') or preflight.get('image_id')!=image:raise RuntimeError('Three-group live preflight and same image required')
            for repeat in range(1,m['repeat']+1):
                for index,t in enumerate(m['tasks']):
                    offset=(index+repeat-1)%3;order=list(base.GROUPS[offset:]+base.GROUPS[:offset])
                    for g in order:
                        check();dest=OUT/'runs'/g/cfg['id']/f'repeat-{repeat}'/t['category']/t['id'];dest.mkdir(parents=True,exist_ok=True)
                        if (dest/'row.json').exists():continue
                        task=base.read(ROOT/t['path']);r=base.read(dest/'result.json')
                        if r is None and (dest/'started.json').exists():
                            r=base.rh.build_error_result(task,g,'Previous inference interrupted; not retried');base.save(dest/'result.json',r)
                        if r is None:r=base.run_inference(OUT,dest,task,g,cfg,directory)
                        status=base.read(dest/'judge-status.json');judged=base.read(dest/'judged.json',{})
                        if status is None and (dest/'judge-started.json').exists():status={'valid':False,'error':'Interrupted Judge; not retried'}
                        if status is None:
                            base.judge.JUDGE_CFG['response_log']=str(dest/'judge-responses.jsonl');judged,status=base.run_judge(dest,task,r)
                        meta=r.get('harness_meta',{});base.save(dest/'row.json',{'task_id':t['id'],'repeat':repeat,'group':g,'order':order,'valid':status['valid'],'run_error':r.get('error'),'failure_kind':meta.get('failure_kind'),'judge_error':status.get('error') if not r.get('error') else None,'tokens':meta.get('tokens',meta.get('task_budget',{}).get('tokens',{})),'judged':judged})
                        summarize(m)
if __name__=='__main__':main()
