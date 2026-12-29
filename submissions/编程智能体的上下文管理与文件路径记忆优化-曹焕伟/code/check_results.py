"""After reproduce.py and rank_audit.py, compare outputs and the final slide charts."""
import csv
import hashlib
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path(__file__).resolve().parent
saved = root.parent / 'artifacts' / 'results'
deck = root.parent / 'slides' / 'slides.pptx'

def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def check(label, actual, expected):
    if actual != expected:
        raise SystemExit('Mismatch: ' + label)
    print('PASS', label)

def total(group, key):
    return sum(int(row[key]) for row in group)

results = root / 'results'
print('slides.pptx SHA-256', hashlib.sha256(deck.read_bytes()).hexdigest())
check('ctxslim v0.3.0', (results / 'v03.json').read_bytes(), (root / 'bench/results.json').read_bytes())
for name in ['official', 'official_detail', 'replay', 'pairs', 'rank_audit']:
    folder = root if name == 'rank_audit' else results
    check(name, rows(folder / (name + '.csv')), rows(saved / (name + '.csv')))
matched = json.loads((results / 'matched.json').read_text())
check('matched.json vs saved CSV', [{k:str(v) for k,v in x.items()} for x in matched], rows(saved/'matched.csv'))
if (root/'lab/data/raw.json.gz').is_file():
    check('recomputed matched.csv', rows(results/'matched.csv'), rows(saved/'matched.csv'))
else:
    print('Offline mode: the budget control uses the recorded matched.json.')
official = {int(x['k']):x for x in rows(results/'official.csv')}
replay = {(x['method'],int(x['window']),int(x['k'])):int(x['hits']) for x in rows(results/'replay.csv')}
before = replay['window',2,0]
after = replay['frequency',2,8]
check('window baseline',total(matched,'baseline_hits'),before)
check('path memory',total(matched,'memory_hits'),after)
raw = int(re.search(r'vs ([\d,]+) with no hook', (results/'original.txt').read_text())[1].replace(',',''))
ranks = [int(x['rank']) for x in rows(root/'rank_audit.csv')]
expected = [
    [raw,int(official[0]['tokens'])],
    [int(official[k]['total'])-int(official[k]['hit']) for k in (0,8)],
    [before,after,replay['full',0,0]],
    [total(matched,'tail_hits')-before,after-before],
    [before]+[replay['frequency',2,k] for k in (1,2,4,8,16,32,64)],
    [sum(a<=v<=b for v in ranks) for a,b in [(1,4),(5,16),(17,32),(33,64),(65,256)]]
]
with zipfile.ZipFile(deck) as z:
    for n, data in enumerate(expected,1):
        chart = ET.fromstring(z.read(f'ppt/charts/chart{n}.xml'))
        values = [float(v.text) for val in chart.findall('.//{*}val') for v in val.findall('.//{*}v')]
        check(f'chart {n} {data}',values,data)
