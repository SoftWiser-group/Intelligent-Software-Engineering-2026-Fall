"""Extract action/observation pairs from public SWE-bench prefixes, never execute them."""
import hashlib,json,re,sys,gzip
from pathlib import Path
from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor
D=Path(__file__).resolve().parent/'data'
BASE='https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_sweagent_claude-4-sonnet-20250514/trajs/'
PAIR=re.compile(rb'^      "action": ("[^\n]*"),\n      "observation": ("[^\n]*"),',re.M)
def extract(url):
    assert url.startswith(BASE)
    filename=url.split('/')[-1]
    if len(sys.argv)>1:
        b=(Path(sys.argv[1])/filename).read_bytes()
    else:
        with urlopen(Request(url,headers={'Range':'bytes=0-655359'}),timeout=100) as resp:
            b=resp.read(655360)
    pairs=list(PAIR.finditer(b))[:10]
    assert len(pairs)==10 and b[:pairs[-1].end()].count(b'\n      "action": ')==10
    return filename[:-5],dict(sha256=hashlib.sha256(b[:pairs[-1].end()]).hexdigest(),
        steps=[[json.loads(v) for v in m.groups()] for m in pairs])
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        docs=dict(pool.map(extract,(D/'sources.txt').read_text().splitlines()))
    hashes={k:v['sha256'] for k,v in docs.items()}
    manifest=D/'sha256.json'
    if manifest.exists() and hashes!=json.loads(manifest.read_text()):
        raise ValueError('source hash mismatch')
    manifest.write_text(json.dumps(hashes,indent=2)+'\n')
    (D/'raw.json.gz').write_bytes(gzip.compress(json.dumps(docs).encode(),mtime=0))
