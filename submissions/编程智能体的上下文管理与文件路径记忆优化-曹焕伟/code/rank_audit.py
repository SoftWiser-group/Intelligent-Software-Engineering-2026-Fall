"""Run beside src/ and lab/ in ctxslim-lab with Python 3.10+."""
import json, csv, sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'src'))
from ctxslim.path_memory import PathMemory
data=json.loads((root/'lab/data/features.json').read_text())
out=[]
baseline=0
for name, steps in data.items():
    cache=PathMemory()
    seen=set()
    for i, step in enumerate(steps):
        shown=set().union(*(set(x['shown']) for x in steps[max(0,i-2):i]))
        candidates=cache.recall('\n'.join(sorted(shown)),256,mode='frequency')
        if name=='astropy__astropy-12907' and i+1==7:
            print('Astropy 12907, step 7:', candidates[:3])
        baseline += len(seen & set(step['action']) & shown)
        for target in sorted((seen & set(step['action'])) - shown):
            rank=candidates.index(target)+1 if target in candidates else None
            out.append([name,i+1,target,rank])
        cache.observe('\n'.join(step['paths']))
        seen.update(step['py'])
with (root/'rank_audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['case','step','target','rank'])
    writer.writerows(out)
ranks=[x[-1] for x in out]
assert all(ranks)
counts=[sum(a<=r<=b for r in ranks) for a,b in [(1,4),(5,16),(17,32),(33,64),(65,256)]]
print('Rank bins:',counts)
print('Hits by path limit:', [baseline+sum(rank<=k for rank in ranks) for k in [0,1,2,4,8,16,32,64]])
