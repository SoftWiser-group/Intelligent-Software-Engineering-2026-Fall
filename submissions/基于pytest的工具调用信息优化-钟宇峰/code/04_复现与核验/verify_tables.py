"""Independent accounting against raw pytest events, stored model responses, and CSV tables."""
import json, sys, csv, collections, hashlib
from pathlib import Path
if not __debug__:
    raise SystemExit("请使用普通 Python 模式运行核对，不能禁用断言")
if sys.argv[1:] not in ([], ["--write"]):
    raise SystemExit("usage: python3 -B 04_复现与核验/verify_tables.py [--write]")
p = Path(__file__).resolve().parents[1]
o = p/'06_源码复现记录'
def data(path):
    return json.loads(path.read_text(encoding='utf-8'))
def csvdata(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
groups=('logs','extra','check')
audit=[]
totals={key:collections.Counter() for key in ('raw','indexed')}
reference=data(p/'03_实验代码/实验脚本/faults.json')
tasks=[t['id'] for t in reference['cases']]
commands=collections.Counter()
differences=[]
cnt=collections.Counter()
paired=csvdata(o/'对照逐题.csv')
seen=set()
for g in groups:
    er=data(o/'控制日志'/g/'events.json')
    original=data(p/'02_实验数据/测试日志'/g/'index.json')
    batch=data(o/'测试日志'/g/'index.json')
    assert [r['task'] for r in batch]==[r['task'] for r in original]
    for row,hist in zip(batch,original):
        task=row['task']
        assert task not in seen and task==tasks[len(audit)]
        seen.add(task)
        alias=task.replace('/','__')
        record={'任务':task,'原始通过':0,'原始失败':0,'原始跳过':0,'注入通过':0,'注入失败':0,'注入跳过':0,'恢复通过':0,'恢复失败':0,'恢复跳过':0}
        for phase,title in zip(['clean','long','restored'],['原始','注入','恢复']):
            reports=er[alias+'.'+phase]
            for e in reports:
                record[title+{'passed':'通过','failed':'失败','skipped':'跳过'}[e['status']]]+=1
                cnt[(phase,e['status'])]+=1
        es=[e for e in er[alias+'.long'] if e['status']=='failed']
        assert row['evidence']==es
        record['报告数据失败数']=len(hist['evidence'])
        record['本次新增失败用例']=' | '.join(e['id'] for e in es if e['id'] not in {v['id'] for v in hist['evidence']})
        record['本次减少失败用例']=' | '.join(e['id'] for e in hist['evidence'] if e['id'] not in {v['id'] for v in es})
        if record['本次新增失败用例'] or record['本次减少失败用例']:differences.append(task)
        raw=(o/'测试日志'/g/(alias+'.long.txt')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==row['sha256']
        truth={'failed':len(es),'first_test': es[0]['id'].split('[')[0].split('::')[-1] if es else 'none'}
        pair=paired[len(audit)]
        assert pair['任务']==task and int(pair['失败数真值'])==truth['failed'] and pair['首个失败函数真值']==truth['first_test']
        for arm,lbl in [('raw','未启用 ObsView'),('indexed','启用 ObsView')]:
            path=o/'运行轨迹'/(alias+'.'+arm+'.json')
            assert (o/pair[lbl+' · 轨迹'])==path
            doc=data(path)
            assert doc['info']['config']['agent']['output_path']==path.name
            assert doc['sha256']==row['sha256'] and doc['shell_result']['output'].encode()==raw
            assert not doc['shell_result']['returncode'] and doc['score']['intact']==1
            ms=doc['messages']
            commands[json.loads(ms[2]['content'])['command']]+=1
            agent=[m for m in ms if m['role']=='assistant']
            assert len(agent)==2
            correct=int(json.loads(agent[-1]['content'])==truth)
            prompts=sum(m['extra']['prompt_eval_count'] for m in agent)
            generated=sum(m['extra']['eval_count'] for m in agent)
            view=ms[3]['content']
            hits=sum(all(e[k] in view for k in ('id','loc','msg')) for e in es)
            route=ms[3].get('extra',{}).get('obs_routing',{})
            metrics=dict(passed=correct,prompt=prompts,generated=generated,total=prompts+generated,routed=int(route.get('routed',False)),compressed=int(route.get('compressed',False)))
            assert all(doc['score'][k]==v for k,v in metrics.items())
            assert int(pair[lbl+' · 答对'])==correct and int(pair[lbl+' · 总Token'])==prompts+generated
            totals[arm].update(dict(metrics,events=len(es),retained=hits))
            if arm=='indexed':
                record['专项触发']=metrics['routed']
                record['生成摘要']=metrics['compressed']
                record['完整失败证据']=hits
                record['未完整展示的失败证据']=len(es)-hits
        audit.append(record)
assert len(audit)==len(paired)==len(tasks)==35
summary=csvdata(o/'对照汇总.csv')
for i,arm in enumerate(('raw','indexed')):
    s=summary[i]
    for k,title in [('total','总Token'),('passed','答对'),('prompt','输入Token'),('generated','生成Token'),('routed','专项触发'),('compressed','生成摘要'),('events','失败证据总数'),('retained','完整失败证据')]:
        assert int(s[title])==totals[arm][k],(s,totals[arm])
print('按阶段统计',dict(cnt),'\n失败用例集合发生差异的场景',differences)
print('模型选择的命令',dict(commands))
for arm in totals:
    print(arm,dict(totals[arm]))
print('总用量节省比例',format(1-totals['indexed']['total']/totals['raw']['total'],'.2%'))
print('部分证据未完整展示的场景和条数',[(r['任务'],r['未完整展示的失败证据']) for r in audit if r['未完整展示的失败证据']])
dest=p/'04_复现与核验/三阶段测试核对.csv'
if '--write' in sys.argv:
    with dest.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(audit[0]))
        w.writeheader()
        w.writerows(audit)
assert csvdata(dest)==[{k:str(v) for k,v in r.items()} for r in audit]
