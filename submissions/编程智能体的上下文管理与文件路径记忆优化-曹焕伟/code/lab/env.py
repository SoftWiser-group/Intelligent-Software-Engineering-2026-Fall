"""Run each method with the same slim command and clean defaults."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/'results'
RESULT.mkdir(exist_ok=True)
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'bench')]
os.environ['PATH']=str(ROOT/'bin')+os.pathsep+os.environ['PATH']
for k in list(os.environ):
    if k.startswith('CTXSLIM_') or k=='BASH_MAX_OUTPUT_LENGTH':
        del os.environ[k]
os.environ['CTXSLIM_DEBUG']='1'
import csv,json
def save(name, rows):
    with (RESULT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (RESULT/(name+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=1)+'\n')
