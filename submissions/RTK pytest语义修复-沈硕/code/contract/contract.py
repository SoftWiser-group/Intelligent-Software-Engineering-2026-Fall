#!/usr/bin/env python3
"""POSIX pytest invocation differential runner and offline CI gate (stdlib only)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ARMS = ('native', 'baseline', 'candidate', 'bypass')
FIELDS = ('executable', 'prefix', 'cwd', 'argv', 'selected', 'collection', 'phases', 'exit')
IGNORE = {'.git', '__pycache__', '.pytest_cache'}

def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

def read(path):
    return json.loads(path.read_text())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def inventory(root):
    files = {}
    for p in sorted(root.rglob('*')):
        if set(p.relative_to(root).parts) & IGNORE:
            continue
        if p.is_symlink():
            raise ValueError(f'Symlink in source snapshot is unsupported: {p}')
        if p.is_file():
            files[p.relative_to(root).as_posix()] = digest(p)
    return files

def invoke(argv, cwd, env, timeout, stdin=''):
    start = time.monotonic()
    try:
        p = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        try:
            stdout, stderr = p.communicate(stdin.encode(), timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            stdout, stderr = p.communicate()
            return dict(exit=None, stdout=stdout, stderr=stderr,
                        seconds=time.monotonic()-start, error='timeout')
        return dict(exit=p.returncode, stdout=stdout, stderr=stderr,
                    seconds=time.monotonic()-start, error=None)
    except OSError as e:
        return dict(exit=None, stdout=b'', stderr=str(e).encode(),
                    seconds=time.monotonic()-start, error='spawn-error')

def run_suite(args):
    if os.name != 'posix':
        raise ValueError('Only macOS/Linux POSIX execution is supported')
    root = args.output.absolute()
    if root.exists():
        raise ValueError('Output directory exists; choose a new directory')
    suite = read(args.suite)
    cases = suite['cases']
    if not cases or len({c['id'] for c in cases}) != len(cases):
        raise ValueError('Cases must be nonempty with unique IDs')
    for c in cases:
        if not re.fullmatch('[a-zA-Z0-9_-]+', c['id']):
            raise ValueError('Case IDs must be simple path components')
        if not c.get('argv') or not all(isinstance(x,str) for x in c['argv']):
            raise ValueError('argv must be a nonempty list of strings')
        if type(c.get('expected_native_exit')) is not int:
            raise ValueError('Explicit expected_native_exit required')
        if not c.get('provenance'):
            raise ValueError('Case provenance required')
        if set(c.get('env',{})) - {'PYTHONPATH'}:
            raise ValueError('Only explicit PYTHONPATH case override is supported')
        source=(args.suite.absolute().parent/c['source']).resolve()
        if not source.is_dir() or root.resolve().is_relative_to(source):
            raise ValueError('Source must exist; output must be outside its tree')
    if args.timeout <= 0:
        raise ValueError('Timeout must be positive')
    python = args.python.absolute() # preserve the venv symlink spelling
    binaries = {'baseline':args.baseline.absolute(), 'candidate':args.candidate.absolute()}
    probe = subprocess.run([str(python),'-c',
        'import site,sys,json,pytest,importlib.metadata as m; print(json.dumps(dict(prefix=sys.prefix,base=sys.base_prefix,site=site.getsitepackages()[0],python=sys.version,pytest=pytest.__version__,packages=sorted((d.metadata["Name"],d.version) for d in m.distributions()))))'],
        capture_output=True,text=True,check=True)
    versions = json.loads(probe.stdout)
    if versions['prefix']==versions['base']:
        raise ValueError('Use a dedicated virtual environment, not a global Python')
    module = 'rtk_contract_observer'
    observer = Path(versions['site']) / (module+'.py')
    if observer.exists():
        raise ValueError(f'Refusing to replace existing plugin: {observer}')
    root.mkdir(parents=True)
    dump(root/'suite.json',suite)
    meta = dict(platform=platform.platform(), versions=versions,
                binaries={a:dict(path=str(p),sha256=digest(p)) for a,p in binaries.items()},
                runner_sha256=digest(Path(__file__)),observer_sha256=digest(Path(__file__).with_name('observer.py')),
                model_calls=0)
    dump(root/'metadata.json',meta)
    settings=root/'claude/settings.json'
    dump(settings,{'permissions':{'allow':['Bash(*)']}}) # private fixture scope only
    # Explicit opt-in observer, no PYTHONPATH insertion; do not change import behavior.
    observer.write_bytes(Path(__file__).with_name('observer.py').read_bytes())
    rows=[]
    try:
        for c in cases:
            source=(args.suite.absolute().parent/c['source']).resolve()
            snapshot=root/'sources'/c['id']
            source_hash=inventory(source)
            if not source_hash:
                raise ValueError(f'Empty source {source}')
            shutil.copytree(source,snapshot,ignore=shutil.ignore_patterns(*IGNORE))
            if inventory(snapshot)!=source_hash:
                raise ValueError('Source changed while copying')
            dump(root/'sources'/f'{c["id"]}.json',source_hash)
            workspace=root/'workspace'/c['id']
            outside=root/'outside'/c['id'];outside.mkdir(parents=True)
            def expand(value):
                return value.replace('{workspace}',str(workspace)).replace('{python}',str(python))
            argv=[expand(x) for x in c['argv']]
            original=shlex.join(argv)
            row=dict(id=c['id'],provenance=c['provenance'],expected_native_exit=c['expected_native_exit'],arms={})
            for arm in ARMS:
                row['arms'][arm]={}
                for mode in ('plain','observed'):
                    if workspace.exists():shutil.rmtree(workspace)
                    shutil.copytree(snapshot,workspace)
                    area=root/'runs'/c['id']/arm/mode
                    (area/'bin').mkdir(parents=True)
                    binary=binaries['candidate' if arm=='candidate' else 'baseline']
                    (area/'bin/rtk').symlink_to(binary)
                    cwd=outside if c.get('outside') else workspace
                    env={k:os.environ[k] for k in ('LANG','TMPDIR') if k in os.environ}
                    env.update(PATH=os.pathsep.join([str(area/'bin'),str(python.parent),'/usr/bin','/bin']),
                        PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', PYTEST_ADDOPTS='',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',
                        NO_COLOR='1',CLAUDE_CONFIG_DIR=str(settings.parent),RTK_CONFIG_DIR=str(area/'config'),
                        RTK_DB_PATH=str(area/'rtk.db'),RTK_RECALL_DB=str(area/'recall.db'),RTK_TEE_DIR=str(area/'tee'),
                        RTK_TELEMETRY_DISABLED='1',RTK_SUPPRESS_HOOK_WARNING='1',RTK_NO_TOML='1')
                    env.update({k:expand(v) for k,v in c.get('env',{}).items()})
                    if mode=='observed':env.update(PYTEST_PLUGINS=module,RTK_CONTRACT_RECORD=str(area/'observation.json'))
                    effective=original;rewrite=None
                    if arm in ('baseline','candidate'):
                        rw=invoke([str(binary),'rewrite',original],cwd,env,args.timeout)
                        rewrite={k:(v.decode(errors='replace') if isinstance(v,bytes) else v) for k,v in rw.items()}
                        dump(area/'rewrite.json',rewrite)
                        if rw['exit'] not in (0,1):
                            raise ValueError(f'Rewrite refused or failed; not executed: {c["id"]}/{arm}')
                        if rw['exit']==0:
                            if not rw['stdout'].strip():raise ValueError('Empty allowed rewrite')
                            effective=rw['stdout'].decode().strip()
                    elif arm=='bypass':
                        effective=shlex.join([str(binary),'bypass','sh','-c',original])
                    before=inventory(workspace)
                    proc=invoke(['/bin/sh','-c',effective],cwd,env,args.timeout,c.get('stdin',''))
                    (area/'stdout.bin').write_bytes(proc.pop('stdout'))
                    (area/'stderr.bin').write_bytes(proc.pop('stderr'))
                    obsfile=area/'observation.json'
                    result=dict(**proc,original=original,effective=effective,rewrite=rewrite,
                                observation=read(obsfile) if obsfile.exists() else None,
                                source_unchanged=inventory(workspace)==before,
                                stdout_bytes=(area/'stdout.bin').stat().st_size,stderr_bytes=(area/'stderr.bin').stat().st_size)
                    dump(area/'result.json',result)
                    row['arms'][arm][mode]=result
            rows.append(row)
            dump(root/'results.json',rows)
            print(json.dumps({'case':c['id'],'exits':{a:row['arms'][a]['plain']['exit'] for a in ARMS}}),flush=True)
    finally:
        observer.unlink(missing_ok=True)
    # Integrity manifest covers execution evidence, not generated audit reports/work caches.
    files=[root/'suite.json',root/'metadata.json',root/'results.json']
    files+=list((root/'sources').glob('*.json'))
    for p in (root/'runs').rglob('*'):
        if p.name in {'result.json','observation.json','stdout.bin','stderr.bin','rewrite.json'}:files.append(p)
    dump(root/'evidence-hashes.json',{p.relative_to(root).as_posix():digest(p) for p in files})
    return audit(root,'candidate')

def evaluate_row(row, arm):
    errors=[];mismatches=[]
    for name in ('native',arm):
        runs=row['arms'][name]; p=runs['plain']; o=runs['observed']; obs=o['observation']
        if p['error'] or o['error']:errors.append(f'{name}: execution error')
        if not p['source_unchanged'] or not o['source_unchanged']:errors.append(f'{name}: source mutated')
        if not isinstance(obs,dict) or any(k not in obs for k in FIELDS):
            errors.append(f'{name}: incomplete observation');continue
        if p['exit']!=o['exit'] or obs['exit']!=o['exit']:errors.append(f'{name}: observer changed exit')
    if row['arms']['native']['plain']['exit']!=row['expected_native_exit']:
        errors.append('unexpected native outcome')
    if not errors:
        native=row['arms']['native'];candidate=row['arms'][arm]
        if candidate['plain']['exit']!=native['plain']['exit']:mismatches.append('exit')
        for key in FIELDS:
            if candidate['observed']['observation'][key]!=native['observed']['observation'][key]:mismatches.append(key)
    outcome_fields={'exit','selected','collection','phases'}
    return dict(id=row['id'],errors=errors,mismatches=sorted(set(mismatches)),
                outcome_match=not errors and not (set(mismatches)&outcome_fields),
                argv_match=not errors and 'argv' not in mismatches,
                passed=not errors and not mismatches)

def audit(root, arm):
    root=root.absolute()
    hashes=read(root/'evidence-hashes.json')
    for name,expected in hashes.items():
        p=root/name
        if not p.resolve().is_relative_to(root.resolve()) or not p.is_file() or digest(p)!=expected:
            raise ValueError(f'Missing or changed evidence: {name}')
    suite=read(root/'suite.json');rows=read(root/'results.json')
    expected_files={'suite.json','metadata.json','results.json'}
    for c in suite['cases']:
        expected_files.add(f'sources/{c["id"]}.json')
        for a in ARMS:
            for mode in ('plain','observed'):
                prefix=f'runs/{c["id"]}/{a}/{mode}/'
                expected_files.update(prefix+n for n in ('result.json','stdout.bin','stderr.bin'))
                if a in ('baseline','candidate'):expected_files.add(prefix+'rewrite.json')
    if not expected_files.issubset(hashes):raise ValueError('Incomplete integrity manifest')
    if [c['id'] for c in suite['cases']]!=[r['id'] for r in rows]:raise ValueError('Incomplete case set')
    for c,row in zip(suite['cases'],rows):
        if row['expected_native_exit']!=c['expected_native_exit']:raise ValueError('Native oracle mismatch')
        snapshot=root/'sources'/c['id']
        if inventory(snapshot)!=read(root/'sources'/f'{c["id"]}.json'):raise ValueError('Changed source snapshot')
        for a in ARMS:
            for mode in ('plain','observed'):
                area=root/'runs'/c['id']/a/mode;r=row['arms'][a][mode]
                if r!=read(area/'result.json'):raise ValueError('Result record mismatch')
                if r['rewrite'] is not None and r['rewrite']!=read(area/'rewrite.json'):raise ValueError('Rewrite mismatch')
                if r['stdout_bytes']!=(area/'stdout.bin').stat().st_size or r['stderr_bytes']!=(area/'stderr.bin').stat().st_size:raise ValueError('Log size mismatch')
                if mode=='observed' and r['observation'] is not None:
                    if (area/'observation.json').relative_to(root).as_posix() not in hashes:raise ValueError('Unhashed observation')
                    if r['observation']!=read(area/'observation.json'):raise ValueError('Observation mismatch')
    reports=[evaluate_row(row,arm) for row in rows]
    summary=dict(arm=arm,cases=len(reports),passed=sum(r['passed'] for r in reports),
                 outcome_matches=sum(r['outcome_match'] for r in reports),argv_matches=sum(r['argv_match'] for r in reports),
                 failures=sum(bool(r['mismatches']) for r in reports),errors=sum(bool(r['errors']) for r in reports),reports=reports)
    dump(root/f'audit-{arm}.json',summary)
    xml=ET.Element('testsuite',name='pytest-execution-contract',tests=str(len(reports)),
                   failures=str(summary['failures']),errors=str(summary['errors']))
    for r in reports:
        case=ET.SubElement(xml,'testcase',name=r['id'])
        if r['errors']:ET.SubElement(case,'error',message='; '.join(r['errors']))
        elif r['mismatches']:ET.SubElement(case,'failure',message=', '.join(r['mismatches']))
    ET.ElementTree(xml).write(root/f'junit-{arm}.xml',encoding='utf-8',xml_declaration=True)
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True)
    run=sub.add_parser('run');run.add_argument('--suite',type=Path,required=True);run.add_argument('--python',type=Path,required=True)
    run.add_argument('--baseline',type=Path,required=True);run.add_argument('--candidate',type=Path,required=True)
    run.add_argument('--output',type=Path,required=True);run.add_argument('--timeout',type=float,default=60)
    check=sub.add_parser('audit');check.add_argument('directory',type=Path);check.add_argument('--arm',choices=ARMS,default='candidate')
    args=p.parse_args()
    try:
        summary=run_suite(args) if args.mode=='run' else audit(args.directory,args.arm)
        print(json.dumps(summary,ensure_ascii=False,indent=2))
        return 2 if summary['errors'] else (1 if summary['failures'] else 0)
    except (ValueError,KeyError,OSError,subprocess.SubprocessError) as e:
        print(f'Infrastructure/evidence error: {e}',file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
