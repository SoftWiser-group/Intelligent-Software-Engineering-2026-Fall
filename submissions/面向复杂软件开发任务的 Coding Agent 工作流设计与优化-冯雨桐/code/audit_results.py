"""核对归档评分，并列出各统计范围的配对记录。"""
import argparse
import collections
import csv
import hashlib
import json
import statistics
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = {'retrying', 'markdownify', 'schedule-master', 'box', 'dbutils', 'more-Itertools'}
MODELS = {'gpt-6.2-sol', 'gpt-6.2-astra', 'deepseek-v4.1-flash'}


def audit(out):
    source = ROOT / 'artifacts/batch/scores.csv'
    rows = list(csv.DictReader(source.open()))
    assert len(rows) == 2 * len(TASKS) * len({r["model"] for r in rows})
    lookup = {(r['model'], r['task'], r['arm']): r for r in rows}
    assert len(lookup) == len(rows)
    ids, scored = {}, 0
    for row in rows:
        if not row['passed']:
            continue
        s = json.loads((ROOT / 'artifacts/batch/frozen' / row['model'] / row['task'] / row['arm'] / 'score.json').read_text())
        assert (s['passed'], s['total']) == (int(row['passed']), int(row['total']))
        assert len(s['cases']) == s['total']
        assert sum(v == 'passed' for v in s['cases'].values()) == s['passed']
        assert abs(float(row['rate']) - s['passed'] / s['total']) < 1e-12
        if row['task'] in ids:
            assert ids[row['task']] == set(s['cases'])
        ids[row['task']] = set(s['cases'])
        scored += 1
    for t in json.loads((ROOT / 'code/batch/tasks.json').read_text()):
        assert len(ids[t['task']]) == t['official']
        b = (ROOT / 'code/.batch-inputs/experiment/tasks' / t['task'] / 'start.md').read_bytes()
        assert hashlib.sha256(b).hexdigest() == t['spec_sha256']
    pairs = []
    for model, task, arm in lookup:
        if arm != 'A':
            continue
        a, b = lookup[(model, task, 'A')], lookup[(model, task, 'B')]
        if a['passed'] and b['passed']:
            pairs.append((a, b))
    cohorts = [
        ('all_7_models_6_tasks', pairs),
        ('ppt_3_models_6_tasks', [q for q in pairs if q[0]['model'] in MODELS and q[0]['task'] in TASKS]),
    ]
    summary, membership = [], []
    for name, selected in cohorts:
        for complete in (False, True):
            chosen = [q for q in selected if not complete or all(r['status'] == '完成' for r in q)]
            ar = [Fraction(int(a['passed']), int(a['total'])) for a, b in chosen]
            br = [Fraction(int(b['passed']), int(b['total'])) for a, b in chosen]
            a, b = sum(ar) / len(ar) * 100, sum(br) / len(br) * 100
            summary.append(dict(cohort=name, completed_pairs_only=complete, pairs=len(chosen),
                A_percent=float(a), B_percent=float(b), delta_pp=float(b-a),
                B_wins=sum(y>x for x,y in zip(ar,br)), ties=sum(x==y for x,y in zip(ar,br)),
                A_wins=sum(x>y for x,y in zip(ar,br))))
            for x,y in chosen:
                membership.append(dict(cohort=name, completed_pairs_only=complete, model=x['model'], task=x['task'],
                                       A_status=x['status'], B_status=y['status']))
    selected = [q for q in cohorts[-1][1] if all(r['status']=='完成' for r in q)]
    costs = {}
    for field in ['requests','wall_seconds']:
        a,b = [statistics.median(float(q[i][field]) for q in selected) for i in (0,1)]
        costs[field] = dict(pairs=len(selected), A_median=a, B_median=b, relative_increase_percent=(b/a-1)*100)
    noncomplete = [r for r in rows if r['model'] in MODELS and r['task'] in TASKS and r['status']!='完成']
    out.mkdir(parents=True, exist_ok=True)
    for filename, data in [('cohorts.csv', summary), ('pair-inclusion.csv', membership)]:
        with (out/filename).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
    report=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),planned=len(rows),scored=scored,
                missing=len(rows)-scored,case_ids_consistent=True,task_spec_hashes_verified=len(TASKS),
                task_case_counts={t:len(v) for t,v in ids.items()},ppt_noncomplete=noncomplete,
                ppt_costs_completed_pairs=costs,status_counts=dict(collections.Counter(r['status'] for r in rows)))
    (out/'data-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'scored':scored,'cohorts':summary,'costs':costs},ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'artifacts/recomputed/audit')
    audit(parser.parse_args().out)
