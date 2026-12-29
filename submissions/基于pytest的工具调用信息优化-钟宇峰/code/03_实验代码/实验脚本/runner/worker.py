"""Runs inside the innermost namespaces with just the disposable checkout."""
import json,os,resource,sys
from pathlib import Path
from minisweagent.environments.local import LocalEnvironment
from minisweagent.exceptions import Submitted
from obsview.environment import ObsViewLocalEnvironment

spec=json.load(sys.stdin)
resource.setrlimit(resource.RLIMIT_FSIZE,(96*1024**2,96*1024**2))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_AS,(2500*1024**2,2500*1024**2))
env=dict(PYTHONPATH=spec['pythonpath']+':/runner',PYTEST_PLUGINS='events',
         PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONDONTWRITEBYTECODE='1',
         PYTHONHASHSEED='0',COLUMNS='100',LANG='C.UTF-8',HOME='/tmp/home')
impl=ObsViewLocalEnvironment if spec['capture'] else LocalEnvironment
try:
    res=impl(cwd='/repo',env=env,timeout=40).execute({'command':spec['command']})
except Submitted as exc:
    res={'finish':True,'output':exc.messages[-1].get('content',''),'returncode':0}
log=Path('/tmp/pytest-events.jsonl')
events=[]
if log.is_file() and log.stat().st_size<1000000:
    for line in log.read_text(errors='replace').splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            continue
res.setdefault('extra',{})['pytest_sessions']=events
print(json.dumps(res))
