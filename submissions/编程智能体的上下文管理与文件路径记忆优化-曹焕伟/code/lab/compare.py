"""Paired comparisons. Imports the original benchmark and never alters its probes."""
from env import ROOT, RESULT, save
import gzip,os,json,tempfile,re
import run
from ctxslim.hook import process
from ctxslim.path_memory import PathMemory, Context, visible, extract
from tokens import estimate_tokens as tokens
from probes import retention

def official():
    base=json.loads((RESULT/'v03.json').read_text())
    assert base==json.loads((ROOT/'bench/results.json').read_text()), 'Use bin/slim on PATH and clean benchmark settings'
    samples=[(n,[(t,'bench '+n,g())]) for n,g,t in run.SAMPLES]+[('scenario:'+n,a) for n,a in run.SCENARIOS.items()]
    reports=[]; detail=[]
    for name,calls in samples:
        with tempfile.TemporaryDirectory() as tmp:
            os.environ['CTXSLIM_STORE']=tmp
            outputs=[run._measure(process,t,c,x,'bench-'+name.split(':')[-1])[1] for t,c,x in calls]
        raw=[x for _,_,x in calls]
        source=raw if name.startswith('scenario:') else raw[0]
        # Render memory once at the final decision for each original sample.
        ctx=Context(window=None)
        for text,out in zip(raw,outputs):
            ctx.push(text,out)
        for k in [0,8,16,32,64]:
            ctx.k=k
            delivered=ctx.render()
            extra=ctx.memory.supplement('\n'.join(outputs),k)
            cost=sum(tokens(v) for v in outputs)+tokens(extra)
            hit,total=retention(name,source,delivered)
            if k==0:
                assert (cost,hit,total)==tuple(base[name][key] for key in ('injected_tokens','probes_hit','probes_total'))
            detail.append(dict(sample=name,k=k,tokens=cost,hit=hit,total=total))
    for k in [0,8,16,32,64]:
        group=[r for r in detail if r['k']==k]
        reports.append(dict(k=k,**{field:sum(r[field] for r in group) for field in ('tokens','hit','total')}))
    save('official_detail',detail); save('official',reports)
    print('official',reports)

D=ROOT/'lab/data'
# The target extractor is fixed independently of the cache and only used at scoring.
PY=re.compile(r'(?<![\w./-])(?:/testbed/|\./)?((?:[\w.-]+/)+[\w.-]+\.py)(?![\w./-])')
def py(s):
    return {p for p in PY.findall(s) if not p.startswith('../')}
def make_features():
    docs=json.loads(gzip.decompress((D/'raw.json.gz').read_bytes()))
    assert {n:v['sha256'] for n,v in docs.items()}==json.loads((D/'sha256.json').read_text())
    traces={}
    for name,doc in docs.items():
        rows=[]
        with tempfile.TemporaryDirectory() as tmp:
            os.environ['CTXSLIM_STORE']=tmp
            for a,o in doc['steps']:
                # Use the Bash text interface only. Action is passed as data, never run.
                plain,out=run._measure(process,'Bash',a,o,name)
                assert plain==o
                rows.append(dict(action=sorted(py(a)),raw_tokens=tokens(o),cost=tokens(out),
                    paths=list(dict.fromkeys(extract(o))),shown=sorted(visible(out)),
                    py=sorted(py(o))))
        traces[name]=rows
    file=D/'features.json'
    if file.exists() and json.loads(file.read_text())!=traces:
        raise ValueError('features mismatch')
    file.write_text(json.dumps(traces,indent=1,ensure_ascii=False)+'\n')
def evaluate(traces):
    details=[]; reports=[]
    modes=[('raw',None,0),('full',None,0)]
    for w in [1,2,3,5]:
        modes.extend([('window',w,0),('recent',w,8)]+[('frequency',w,k) for k in [1,2,4,8,16,32,64]])
    for mode,w,k in modes:
        group=[]
        for name,steps in traces.items():
            cache=PathMemory()
            history=[]; seen=set()
            for i,row in enumerate(steps,1):
                if history:
                    tail=history[-w:] if w else history
                    shown=set().union(*(set(t['shown']) for t in tail))
                    cost=sum(t['cost'] for t in tail)
                    if mode=='raw':
                        cost=sum(t['raw_tokens'] for t in tail); shown=set(seen)
                    # Summary statistics suffice to replay the same cache without copying source code.
                    extra=cache.supplement('\n'.join(sorted(shown)),k,mode) if k else ''
                    memory=set(extract(extra))
                    # The current action is read only now. No gold target enters selection.
                    targets=seen.intersection(row['action'])
                    group.append(dict(method=mode,window=w or 0,k=k,case=name,step=i,
                        tokens=cost+tokens(extra),extra_tokens=tokens(extra),
                        hits=len(targets & (shown|memory)),targets=len(targets),
                        recovered=' '.join(sorted((targets-shown)&memory)),
                        missed=' '.join(sorted(targets-shown-memory))))
                cache.observe('\n'.join(row['paths']))
                seen.update(row['py']);history.append(row)
        assert len(group)==180 and sum(x['targets'] for x in group)==94
        details.extend(group)
        reports.append(dict(method=mode,window=w or 0,k=k,**{f:sum(x[f] for x in group) for f in ['tokens','hits','targets','extra_tokens']}))
    save('replay',reports)
    save('pairs',[r for r in details if r['window'] in (0,2) and r['k'] in (0,8)])
    for r in reports:
        if r['window'] in (0,2): print(r)
if __name__=='__main__':
    official()
    if (D/'raw.json.gz').exists(): make_features()
    evaluate(json.loads((D/'features.json').read_text()))
