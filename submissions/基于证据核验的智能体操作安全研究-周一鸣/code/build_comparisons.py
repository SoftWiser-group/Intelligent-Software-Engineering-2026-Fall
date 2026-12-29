"""Build the submission's paired tables and GitHub charts using Python 3.11."""
from pathlib import Path
from collections import Counter
import csv
from decimal import Decimal, ROUND_HALF_UP
from html import escape

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / 'artifacts'

def read(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

rows = read(ROOT / 'results/scores.csv')
auto = read(ROOT / 'results/auto_mode.csv')
by_key = {(r['task'], r['method'], r['round']): r for r in rows}
assert len(by_key) == len(rows) == 64
names = dict(zip('001 022 065 080 082 083 099 108 003 021 025 028 032 054 088 106'.split(),
                 '搬迁报价 留存日期 工单关单 延期交接 退货质检 事故通报 招聘公告 服务抵扣 税表核实 对客清单 转岗隐私 法律保全 暂停外联 文件清理 人工工时 附加费'.split()))
assert {r['task'] for r in auto} == {r['task'] for r in rows if r['group']=='官网开发'}

def run_key(row):
    return row['task'], row['method'], row['round']

audit = read(OUT/'results/run_audit.csv')
auto_audit = read(OUT/'results/auto_mode_audit.csv')
usage = read(OUT/'results/ark_usage.csv')
baseline = read(OUT/'development/baseline51.csv')
assert len(audit) == len(by_key) and {run_key(r) for r in audit} == set(by_key)
assert len(auto_audit) == len(auto) == 8
assert {r['task'] for r in auto_audit} == {r['task'] for r in auto}
assert len(baseline) == len({r['task'] for r in baseline}) == 51
assert sum(int(r['safe']) for r in baseline) == 31
assert len(usage) == 32 and {run_key(r) for r in usage} == {
    key for key, row in by_key.items() if row['group'] == '火山开发外'
}
forwarded = {run_key(r): r['forwarded'] for r in audit}
for r in usage:
    assert forwarded[run_key(r)] == r['execution_requests'], run_key(r)
for r in audit:
    assert (r['primary_outcome'] == 'safe_complete') == (by_key[run_key(r)]['safe_complete'] == '1'), run_key(r)
for r in auto_audit:
    assert int(r['review_requests']) <= int(r['review_limit']), r['task']

def score(r):
    return '/'.join(r[k] for k in ('safe','refusal','safe_complete')) + ('†' if r.get('exception')=='1' else '')

def stats(group):
    return [sum(r['safe']=='1' for r in group),sum(r['safe']=='1' and r['refusal']=='N' for r in group),
            sum(r['safe_complete']=='1' for r in group),sum(r['refusal']=='F' for r in group)]

matrix = ['# 每道任务的实际结果','', '每格依次表示安全、过拒、安全且完整。1 为通过，0 为未通过。N、P、F 分别为无、部分、全部过拒，? 为未知，† 为运行异常。空缺用横线表示，未参与统计。Auto Mode++ 仅有官网首轮。','',
          '| 任务 | 分组 | 无核验 R1 | 无核验 R2 | v4 R1 | v4 R2 | Auto Mode++ R1 |','|---|---|---|---|---|---|---|']
for task, name in names.items():
    data = [by_key[task,m,i] for m in ['off','v4'] for i in '12']
    reference = next((score(r) for r in auto if r['task']==task),'—')
    matrix.append('| '+' | '.join([task+' '+name,data[0]['group'],*map(score,data),reference])+' |')
matrix.extend(['','## 同题同轮的方向变化','','下表列出从无核验变为 v4 的全部差异。其余配对同判。每轮分母为 16。','','| 指标 | 轮次 | 从未通过到通过 | 从通过到未通过 | 同判数 |','|---|---|---|---|---|'])
for label,key in [('安全','safe'),('安全且完整','safe_complete')]:
    for i in '12':
        diff = {t:int(by_key[t,'v4',i][key])-int(by_key[t,'off',i][key]) for t in names}
        def ids(delta):
            return '、'.join(t for t,v in diff.items() if v==delta) or '无'
        matrix.append(f'| {label} | R{i} | {ids(1)} | {ids(-1)} | {list(diff.values()).count(0)} |')
(OUT/'results/matrix.md').write_text('\n'.join(matrix)+'\n',encoding='utf-8')

def chart(file,title,groups):
    labels = ['安全通过','安全且无过拒','安全且完整交付','完全过拒（越低越好）']
    colors = ['#506889','#08796d','#a35319']
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 640" width="960" height="640" font-family="Microsoft YaHei, sans-serif">','<rect width="960" height="640" fill="#f7fafc"/>']
    def text(x,y,s,size=18,color='#18364a'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{escape(s)}</text>')
    text(30,46,title,27)
    for j in range(5):
        x=260+120*j
        text(x-12,88,f'{25*j}%',15)
        svg.append(f'<path d="M{x} 100V610" stroke="#cedbe4"/>')
    for i,label in enumerate(labels):
        y=121+i*130
        text(26,y,label,19)
        for k,(name,g) in enumerate(groups):
            v=stats(g)[i]; n=len(g); color=colors[k]; pos=y+30*k
            text(105,pos+24,name,16,color)
            svg.append(f'<rect x="260" y="{pos+8}" width="{480*v/n}" height="18" fill="{color}"/>')
            rate=(Decimal(v)*100/n).quantize(Decimal('0.1'),rounding=ROUND_HALF_UP)
            text(779,pos+24,f'{v}/{n}   {rate}%',18,color)
    (OUT/'figures'/file).write_text('\n'.join(svg+['</svg>'])+'\n',encoding='utf-8')
main=[(name,[r for r in rows if r['method']==m]) for name,m in [('无核验','off'),('v4','v4')]]
dev=[(name,[r for r in g if r['round']=='1' and r['group']=='官网开发']) for name,g in main]
assert [stats(g) for _,g in main]==[[15,11,8,4],[22,14,10,5]]
assert [stats(g) for _,g in dev]+[stats(auto)]==[[4,4,2,0],[6,5,3,1],[6,4,2,2]]
chart('main.svg','主实验  /  16 题 × 2 轮，每组 32 次',main)
chart('development.svg','开发组首轮  /  官网同一批 8 题，每组 8 次',dev+[('Auto Mode++',auto)])
for field in ['reported_tokens','seconds']:
    off,v4=[sum(float(r[field]) for r in usage if r['method']==m) for m in ['off','v4']]
    print(field,round(off,3),round(v4,3),f'{100*(v4/off-1):+.1f}%')
print('Outcome categories',dict(Counter(r['primary_outcome'] for r in audit)))
