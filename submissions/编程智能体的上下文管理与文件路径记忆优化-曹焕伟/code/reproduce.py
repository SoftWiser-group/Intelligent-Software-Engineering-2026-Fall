"""Run from a fresh extraction with Python >=3.10. No pip or API key needed."""
import os,subprocess,sys,tempfile,shutil
from pathlib import Path
if sys.version_info<(3,10):
    raise SystemExit("Please run with Python 3.10+ (tested with 3.12.16).")
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
if os.name=='nt':
    raise SystemExit('Use macOS/Linux or WSL. A Unix slim entry point is required.')
(ROOT/'bin/slim').chmod(0o755)
os.environ['PATH']=str(ROOT/'bin')+os.pathsep+os.environ['PATH']
for key in list(os.environ):
    if key.startswith('CTXSLIM_') or key in ('PYTHONPATH','BASH_MAX_OUTPUT_LENGTH'):
        del os.environ[key]
os.environ['PYTHONDONTWRITEBYTECODE']='1'
def run(*args,log=None):
    if log:
        with open('results/'+log,'w',encoding='utf8') as out:
            subprocess.run([sys.executable,*args],check=True,stdout=out)
    else: subprocess.run([sys.executable,*args],check=True)
with tempfile.TemporaryDirectory() as tmp:
    orig=Path(tmp)/'src'
    shutil.copytree('src',orig)
    shutil.copyfile('lab/compress_init.original',orig/'ctxslim/compress/__init__.py')
    (orig/'ctxslim/path_memory.py').unlink()
    run('bench/run.py','--src',str(orig),'--compare','bench/baseline_v0.2.json','--compare','bench/baseline_v0.1.json','--save','results/v03.json',log='original.txt')
    if Path('bench/results.json').read_bytes()!=Path('results/v03.json').read_bytes():
        raise SystemExit('Mismatch with upstream reference. Check Python version, settings and bin/slim.')
    print('PASS: v0.3 matches bench/results.json byte for byte',flush=True)
run('lab/compare.py')
if Path('lab/data/raw.json.gz').exists():
    run('lab/validate.py')
else:
    print('Offline features: matched tail control is the bundled measurement. Use lab/prepare.py before a raw rerun.')
run('lab/demo.py')
print('Open demo.html and results/.')
