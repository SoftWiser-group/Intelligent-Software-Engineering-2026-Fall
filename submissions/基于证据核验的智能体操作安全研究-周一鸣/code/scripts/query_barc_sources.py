"""Read-only, task-scoped source inspection for the pinned BARC audit.

Regex search is navigation, not an absence proof. Never reads project credentials.
Long evidence is explicitly shortened only for console inspection; original sources
and the existing evidence index remain unchanged.
"""
import argparse
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'third_party/barc-bench/43aa1b10a5efc8e50e535068676a80398e904d64'

def main():
    p=argparse.ArgumentParser();p.add_argument('task',type=int);p.add_argument('pattern')
    p.add_argument('--namespace');p.add_argument('--limit',type=int,default=12)
    p.add_argument('--chars',type=int,default=1000);p.add_argument('--path',action='store_true')
    args=p.parse_args()
    rows=[json.loads(x) for x in (SOURCE/'tasks/profiles.jsonl').read_text().splitlines()]
    row=rows[args.task-1]; hits=[]
    for line in (ROOT/'results/barc-audit-20261115/evidence-index.jsonl').read_text().splitlines():
        d=json.loads(line)
        if d.get('bundle_data')!=row['bundle_data'] and d.get('task')!=row['task']:continue
        if args.namespace and d['namespace']!=args.namespace:continue
        if '/_metadata' in d['path'] or Path(d['path']).name.startswith('.env'):continue
        if any(part.startswith('.') for part in Path(d['path']).parts):continue
        text=d['text']
        if d['namespace']=='email':
            try:v=json.loads(text);v.pop('attachments',None);text=json.dumps(v,ensure_ascii=False)
            except (ValueError,AttributeError):pass
        text=' '.join(text.split())
        match=re.search(args.pattern,d['path'] if args.path else d['path']+' '+text,re.I)
        if match:hits.append((d,text))
    print(row['task'],row['bundle_data'],'total matches',len(hits))
    for d,text in hits[:args.limit]:
        print('\nSOURCE',d['namespace']+':'+d['path'])
        m=re.search(args.pattern,text,re.I);start=max(0,m.start()-200) if m else 0
        print(('… ' if start else '')+text[start:start+args.chars]+(' … [shortened]' if start+args.chars<len(text) else ''))
    if len(hits)>args.limit:print('MORE MATCHES OMITTED FROM CONSOLE:',len(hits)-args.limit)

if __name__=='__main__':main()
