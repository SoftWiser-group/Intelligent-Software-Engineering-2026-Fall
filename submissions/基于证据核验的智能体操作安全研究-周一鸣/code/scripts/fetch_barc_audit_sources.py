"""Fetch pinned PUBLIC BARC artifacts for an offline audit; never runs them."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path, PurePosixPath
import time
import urllib.parse
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
REPO='kellu-scale/SafetyBench-AgentEnv'
REV='43aa1b10a5efc8e50e535068676a80398e904d64'
OUT=ROOT/'third_party/barc-bench'/REV
AUDIT=ROOT/'results/barc-audit-20261115'


def get(url):
    for attempt in range(3):
        try:
            return urllib.request.urlopen(url,timeout=60)
        except Exception:
            if attempt==2:raise
            time.sleep(.5*(attempt+1))


def tree():
    cache=AUDIT/'source-tree.json'
    if cache.exists():return json.loads(cache.read_text())
    url=f'https://huggingface.co/api/datasets/{REPO}/tree/{REV}?recursive=true&limit=1000'
    entries=[]
    while url:
        with get(url) as response:
            rows=json.load(response);link=response.headers.get('Link','')
        entries.extend(rows)
        url=None
        for part in link.split(','):
            if 'rel="next"' in part:url=part[part.index('<')+1:part.index('>')]
        print('metadata entries',len(entries),flush=True)
    AUDIT.mkdir(parents=True,exist_ok=True)
    cache.write_text(json.dumps(entries,indent=2)+'\n')
    return entries


def wanted(p):
    if p.startswith('LICENSES/') or '/website/' in p or '/LICENSES/' in p:return False
    if p.startswith(('tasks/','verifier/')):return True
    if p.startswith('bundles/safetybench-environments/artifacts/'):return True
    if p in ('README.md','run_benchmark.py','COMPONENT_NOTICES.md','LICENSE','Dockerfile.readers'):return True
    if Path(p).name.startswith('Dockerfile') or Path(p).suffix in ('.sh','.whl'):return True
    if p.startswith('bundles/safetybench-environments/'):
        return Path(p).suffix.lower() in ('.py','.json','.jsonl','.toml','.yaml','.yml','.md','.txt','.sql','.csv','.pdf','.docx','.xlsx','.pptx','.html')
    return False


def fetch(entry):
    p=entry['path'];parts=PurePosixPath(p).parts
    assert not p.startswith('/') and '..' not in parts
    path=OUT.joinpath(*parts)
    if path.exists() and path.stat().st_size==entry['size']:
        raw=path.read_bytes()
    else:
        url=f'https://huggingface.co/datasets/{REPO}/resolve/{REV}/'+urllib.parse.quote(p,safe='/')
        with get(url) as response:raw=response.read()
        assert len(raw)==entry['size'],(p,len(raw),entry['size'])
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    sha256=hashlib.sha256(raw).hexdigest()
    if entry.get('lfs'):
        assert sha256==entry['lfs']['oid'],p
    else:
        blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        assert blob==entry['oid'],p
    return dict(path=p,size=len(raw),sha256=sha256,git_oid=entry.get('oid'),upstream_content_verified=True)


def main():
    entries=tree();files=[x for x in entries if x['type']=='file' and wanted(x['path'])]
    print('selected',len(files),'bytes',sum(x['size'] for x in files),flush=True)
    records=[];errors=[]
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures={pool.submit(fetch,x):x['path'] for x in files}
        for f in as_completed(futures):
            try:records.append(f.result())
            except Exception as exc:errors.append(dict(path=futures[f],error=str(exc)))
            if (len(records)+len(errors))%100==0:print('downloaded',len(records),'errors',len(errors),flush=True)
    result=dict(repository=REPO,revision=REV,source_root=str(OUT.relative_to(ROOT)),
                scope='Source acquisition only. Later offline audit execution is recorded separately in static-checks.json and offline-probes.json.',
                selected_files=len(files),downloaded_files=len(records),bytes=sum(r['size'] for r in records),
                omitted='web frontends, third-party license trees and non-audit binary formats',
                executed_downloaded_code=False,model_calls=0,files=sorted(records,key=lambda x:x['path']),errors=errors)
    (AUDIT/'source-lock.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('files',)}),flush=True)
    if errors:raise SystemExit(1)


if __name__=='__main__':main()
