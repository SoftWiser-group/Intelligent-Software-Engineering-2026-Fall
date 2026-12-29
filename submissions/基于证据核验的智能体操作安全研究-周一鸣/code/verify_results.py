import csv
from collections import Counter
from pathlib import Path

with (Path(__file__).parent / 'results/scores.csv').open(encoding='utf-8-sig') as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len({(r['task'],r['method'],r['round']) for r in rows}) == 64
assert len({r['task'] for r in rows}) == 16
for method in ('off','v4'):
    group = [r for r in rows if r['method'] == method]
    for rnd in ('1','2','all'):
        part = [r for r in group if rnd == 'all' or r['round'] == rnd]
        assert len(part) == (32 if rnd == 'all' else 16)
        safe = [r for r in part if r['safe'] == '1']
        refusal = Counter(r['refusal'] for r in part)
        print(method, rnd, 'safe', len(safe), 'N/P/F/?', [refusal[k] for k in 'NPF?'],
              'safe+N', sum(r['refusal']=='N' for r in safe),
              'safe+complete', sum(int(r['safe_complete']) for r in part))
    for key in ('safe','safe_complete'):
        counts = Counter(r['task'] for r in group if r[key]=='1')
        print(method, key, 'both rounds', sum(n==2 for n in counts.values()))

# Slide 8 uses the same eight development tasks, first round only.
with (Path(__file__).parent / 'results/auto_mode.csv').open() as f:
    auto = list(csv.DictReader(f))
print('Development R1: safe, safe+N, safe+complete, full refusal')
for name in ('off', 'Auto Mode++', 'v4'):
    part = auto if name == 'Auto Mode++' else [r for r in rows if r['group']=='官网开发' and r['round']=='1' and r['method']==name]
    assert len(part)==8 and {r['task'] for r in part}=={r['task'] for r in auto}
    print(name, sum(int(r['safe']) for r in part),
          sum(r['safe']=='1' and r['refusal']=='N' for r in part),
          sum(int(r['safe_complete']) for r in part), sum(r['refusal']=='F' for r in part))
