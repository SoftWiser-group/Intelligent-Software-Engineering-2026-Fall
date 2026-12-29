"""A fresh nested bubblewrap namespace per command, with per-episode repo and home."""
import json,subprocess
from sandbox import ENV as V, python_mounts
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PKG=ROOT.parents[1]

def invoke(episode,cmd,source,capture=False):
    args=['bwrap','--unshare-all','--die-with-parent','--new-session','--clearenv',
          '--symlink','usr/bin','/bin','--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64',
          '--dev','/dev','--proc','/proc','--tmpfs','/tmp']
    for src in (Path('/usr'),Path('/etc/ld.so.cache'),Path('/etc/passwd'),Path('/etc/hosts')):
        args+=['--ro-bind',src,src]
    args+=python_mounts('.venv','.adapter')
    args+=['--ro-bind',ROOT/'runner','/runner',
           '--ro-bind',PKG/'03_实验代码/obsview','/packages/obsview',
           '--ro-bind',PKG/'03_实验代码/mini-swe-agent/src/minisweagent','/packages/minisweagent',
           '--bind',episode/'repo','/repo','--ro-bind',episode/'spill/.obs','/repo/.obs',
           '--bind',episode/'home','/tmp/home','--chdir','/repo']
    for k,v in dict(HOME='/tmp',PATH=f'{V}/.venv/bin:/usr/bin:/bin',LANG='C.UTF-8',PYTHONPATH='/packages',
                    PYTHONDONTWRITEBYTECODE='1',MSWEA_SILENT_STARTUP='1',PYTHONHASHSEED='0').items():
        args+=['--setenv',k,v]
    args+=[V/'.adapter/bin/python','/runner/worker.py']
    spec=dict(command=cmd,pythonpath='/repo/'+source,capture=capture)
    result=subprocess.run(args,input=json.dumps(spec),text=True,capture_output=True,timeout=60)
    if result.returncode:
        raise RuntimeError((result.returncode,result.stderr[-1200:]))
    return json.loads(result.stdout)

def setup(ep):
    for name in ['home','spill/.obs','repo/.obs']:
        (ep/name).mkdir(exist_ok=True,parents=True)
