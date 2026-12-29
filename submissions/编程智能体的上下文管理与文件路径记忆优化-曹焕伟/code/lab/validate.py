"""Directly run the online API on raw observations. Compare with offline metrics.
Compute a matched allowance control using the tail of older digests, no path selection."""
from env import ROOT,RESULT,save
from ctxslim.path_memory import Context,visible,extract
from compare import D,py,run,tokens,process
import gzip,json,tempfile,os

def suffix(text,limit):
    if not limit or not text: return ''
    # Evaluate the suffix as a separate text block, just like the cache supplement.
    n=min(len(text),limit*4)
    while n and tokens(text[-n:])>limit: n-=1
    if not n:return ''
    while n<len(text) and tokens(text[-(n+1):])<=limit: n+=1
    return text[-n:]

def validate():
    docs=json.loads(gzip.decompress((D/'raw.json.gz').read_bytes()))
    check={(r['case'],r['step']):r for r in json.loads((RESULT/'pairs.json').read_text()) if r['method']=='frequency'}
    rows=[]
    for name,doc in docs.items():
        hist=[];seen=set()
        ctx=Context(2,8)
        with tempfile.TemporaryDirectory() as tmp:
            os.environ['CTXSLIM_STORE']=tmp
            for i,(a,o) in enumerate(doc['steps'],1):
                if hist:
                    rendered=ctx.render()
                    window='\n'.join(hist[-2:])
                    extra=ctx.memory.supplement(window,8)
                    allowance=tokens(extra)
                    tail=suffix('\n'.join(hist[:-2]),allowance)
                    assert tokens(tail)<=allowance
                    target=seen & py(a)
                    h=len(target & visible(rendered))
                    cost=sum(tokens(v) for v in hist[-2:])
                    expected=check[name,i]
                    assert (h,cost+allowance)==(expected['hits'],expected['tokens'])
                    rows.append(dict(case=name,step=i,base=cost,allowance=allowance,tail_spent=tokens(tail),
                       targets=len(target),baseline_hits=len(target & visible(window)),
                       tail_hits=len(target & (visible(window)|visible(tail))),memory_hits=h,
                       recovered=' '.join(sorted((target-visible(window)) & visible(extra)))))
                _,out=run._measure(process,'Bash',a,o,name)
                ctx.push(o,out);hist.append(out);seen.update(py(o))
    save('matched',rows)
    print('Matched control, verified 180 direct comparisons:',{k:sum(r[k] for r in rows) for k in list(rows[0])[2:-1]})
if __name__=='__main__':validate()
