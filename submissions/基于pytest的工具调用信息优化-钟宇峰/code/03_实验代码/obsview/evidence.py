"""Text-only pytest reducer. It never receives task metadata or reference events."""
import re
import tiktoken
from functools import lru_cache

@lru_cache(maxsize=1)
def encoder():
    return tiktoken.get_encoding("cl100k_base")

def ids(s): return encoder().encode_ordinary(s)
def size(s): return len(ids(s))
def cut(s,b,head=.6):
    if b<1: raise ValueError("budget must be positive")
    seq=ids(s)
    if len(seq)<=b: return s
    for n in range(b-1,0,-1):
        h=int(n*head)
        t=n-h
        text=encoder().decode(seq[:h])+"\n...\n"+(encoder().decode(seq[-t:]) if t else "")
        if size(text)<=b: return text
    return "…"

def parse(s,extended=False):
    lines=s.splitlines()
    if extended:
        # For the agent adapter, require a standalone test log.
        if not lines or not re.search(r"\d+ failed\b",lines[-1]): return None
    sums=[i for i,x in enumerate(lines) if re.match(r"^=+ short test summary info =+",x)]
    counts=[x.strip("= ") for x in lines if re.match(r'^=*\s*\d+ failed\b',x)]
    if len(sums)!=1 or len(counts)!=1: return None
    summary=re.sub(r" in [0-9.]+s.*$","",counts[0])
    if re.search(r'\d+ errors?\b',summary): return None
    fail=[x[7:].split(" - ",1)[0] for x in lines[sums[0]+1:] if x.startswith("FAILED ")]
    if not fail or len(fail)!=int(summary.split()[0]) or len(set(fail))!=len(fail): return None
    chunks={}
    for x in lines[:sums[0]]:
        m=re.fullmatch(r"_+ (?!_ )(.+?) _+",x)
        if m:
            name=m[1]
            if name in chunks: return None
            chunks[name]=[]
        elif chunks: chunks[name].append(x)
    if len(chunks)!=len(fail): return None
    pairs=[]
    for node in fail:
        key=node.partition("::")[2].replace("::",".")
        if key not in chunks: return None
        block=chunks.pop(key)
        loc=[m[1] for x in block if (m:=re.match(r'^(.+?\.py:\d+):',x))]
        msg=[m[1] for x in block if (m:=re.match(r'^E\s+([\w.]+:.*)',x))]
        if extended:
            msg=[m[1] for x in block if (m:=re.match(r'^E\s+((?:[\w.]+:|assert\s+).*)',x))]
        if not loc or not msg: return None
        pairs.append((node,loc[-1],msg[0]))
    return summary,pairs

def render(s,budget=512,rc=1,full_log="",*,passthrough=False,extended=False):
    """Use compact per-case evidence, keeping an exact spill hint when supplied."""
    header=f"[rc={rc}]"
    raw=header+"\n"+s
    if passthrough and size(raw)<=budget: return raw
    hint=f"\n[full log: {full_log}]" if full_log else ""
    parsed=parse(s,extended)
    if not parsed:
        if size(raw)<=budget: return raw
        prefix=header+" [unparsed; clipped]\n"
        remaining=budget-size(prefix+hint)-2
        if remaining<=0: return cut(raw,budget)
        return cut(prefix+cut(s,remaining)+hint,budget)
    summary,records=parsed
    def build(kinds):
        n=sum(x==3 for x in kinds)
        lead=f"{header} {summary}"
        if n<len(records): lead+=f" [partial: {n}/{len(records)} detailed]"
        lines=[lead]
        for (node,loc,msg),level in zip(records,kinds):
            if level: lines.append("FAILED "+node)
            if level>=2: lines.append(loc)
            if level>=3: lines.append("E "+msg)
        return "\n".join(lines)+hint
    levels=[3]*len(records)
    out=build(levels)
    if size(out)<=budget: return out
    levels=[0]*len(records)
    for stage in (1,2,3):
        for i in range(len(records)):
            if levels[i]!=stage-1: continue
            levels[i]=stage
            if size(build(levels))>budget: levels[i]-=1
    return cut(build(levels),budget)

def flexible(s,rc=1,limit=1200,soft=512,path=""):
    """Short logs pass through. Charge for the link and expand only on incomplete results."""
    soft=min(soft,limit)
    raw=f"[rc={rc}]\n"+s
    if size(raw)<=soft: return raw,"raw"
    if parse(s,True) is None:
        out=render(s,limit,rc,path,extended=True)
        return out,"unparsed" if size(raw)<=limit else "clipped"
    out=render(s,soft,rc,path,extended=True)
    if "[partial:" not in out: return out,"compact"
    out=render(s,limit,rc,path,extended=True)
    return out,"partial" if "[partial:" in out else "expanded"

def with_context(s,rc=1,limit=1200,path=""):
    """Preserve exact '>' excerpts with 1-based case links, only after primary evidence fits."""
    brief,mode=flexible(s,rc,limit,path=path)
    if mode not in ('compact','expanded'): return brief,mode
    _,records=parse(s,True)
    by_name={node.partition('::')[2].replace('::','.'):i+1 for i,(node,_,_) in enumerate(records)}
    current=None
    snippets={}
    for line in s.splitlines():
        if re.match(r'^=+ short test summary info =+',line): break
        match=re.fullmatch(r'_+ (?!_ )(.+?) _+',line)
        if match: current=by_name.get(match[1])
        if current and re.match(r'^>\s+\S',line):
            snippets.setdefault(line.strip(),set()).add(current)
    if not snippets: return brief,mode
    body,sep,hint=brief.partition('\n[full log: ')
    start=body+'\nSource (failure numbers):'
    suffix=sep+hint
    kept=[]
    for snippet,numbers in snippets.items():
        line=','.join(map(str,sorted(numbers)))+' '+snippet
        if size(start+'\n'+'\n'.join(kept+[line])+suffix)<=limit: kept.append(line)
    if not kept: return brief,mode
    enriched=start+'\n'+'\n'.join(kept)+suffix
    full=f'[rc={rc}]\n'+s
    if size(full)<=size(enriched): return full,'raw'
    return enriched,'context' if len(kept)==len(snippets) else 'context_partial'
