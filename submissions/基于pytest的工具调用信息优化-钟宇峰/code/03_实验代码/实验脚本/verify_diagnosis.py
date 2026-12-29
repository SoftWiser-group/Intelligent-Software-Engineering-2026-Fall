"""Check and pair saved trajectories. No recorded shell command is ever executed."""
import argparse
import csv
import hashlib
import json
import statistics
import tempfile
from pathlib import Path

PKG = Path(__file__).resolve().parents[2]
CONFIG = json.loads((PKG / '03_实验代码/实验参数.json').read_text(encoding='utf-8'))
ROOT = PKG / '02_实验数据'
DATA = ROOT / '测试日志'
ARMS = ('raw', 'indexed')
LABELS = {'raw': '未启用 ObsView', 'indexed': '启用 ObsView'}
DIR = {'raw': '运行轨迹/read', 'indexed': '运行轨迹/indexed'}


def require(value, detail):
    if not value:
        raise ValueError(str(detail))


def references(data_root=DATA):
    refs = {}
    for name in ('logs', 'extra', 'check'):
        folder = data_root / name
        for record in json.loads((folder/'index.json').read_text(encoding='utf-8')):
            task = record['task']
            require(task not in refs and record['label']=='long', task)
            data = (folder/(record['name']+'.txt')).read_bytes()
            require(hashlib.sha256(data).hexdigest()==record['sha256'], task)
            evidence = record['evidence']
            require(all(e['status']=='failed' for e in evidence), task)
            first = evidence[0]['id'].partition('[')[0].split('::')[-1] if evidence else 'none'
            target = {'failed': len(evidence), 'first_test': first}
            refs[task] = name, record, data.decode(), target
    require(len(refs)==35, 'Expected exactly 35 reference reports')
    return refs


def replay(arm, doc, view):
    from diagnosis import Analyst, SYSTEM, READ, TASK, MODEL, OPTIONS
    from obsview.evidence import size
    from jinja2 import Template

    ms, result = doc['messages'], doc['shell_result']
    require([ms[k]['content'] for k in [0, 1, 4]]==[SYSTEM, READ, TASK], 'Prompt mismatch')
    require(doc['options']==OPTIONS, 'Generation parameters')
    with tempfile.TemporaryDirectory() as tmp:
        model = Analyst(root=tmp, model_name=MODEL, obs_mode=arm, obs_budget=CONFIG['obs_budget'])
        output = model.format_observation_messages(ms[2], [result])[0]
        require(output['content']==view, 'Reconstructed observation differs')
        require(size(view)==doc['score']['view'], 'View tokens')
        require(size(result['output'])==doc['score']['raw'], 'Shell tokens')
        if arm=='indexed':
            require(size(view)<=CONFIG['obs_budget'], 'Budget')
            require(output['extra']['obs_routing']==ms[3]['extra']['obs_routing'], 'Routing')
        else:
            expected = Template(model.config.observation_template).render(output=result)
            require(view==expected, 'Raw template')


def retained(view, records, compact):
    if compact:
        lines = view.splitlines()
        result = [(line[7:], lines[i+1], lines[i+2].removeprefix('E '))
                  for i, line in enumerate(lines) if line.startswith('FAILED ')]
        require(result==[(e['id'],e['loc'],e['msg']) for e in records], 'Failure evidence mismatch')
        return len(result)
    return sum(all(e[k] in view for k in ('id','loc','msg')) for e in records)


def score_doc(doc, task, arm, ref, model, render, bundled):
    group, record, log, target = ref
    s, ms = doc['score'], doc['messages']
    cfg = doc['info']['config']['model']
    key = (task, arm)
    require((s['task'], s['arm'], s['group'])==(task, arm, group), key)
    require(cfg['model_name']==model and cfg['obs_mode']==arm and cfg['obs_budget']==CONFIG['obs_budget'] and doc['options']==CONFIG['options'], key)
    require(doc['sha256']==record['sha256'] and doc['staged'] and doc['read'], key)
    require([m['role'] for m in ms]==['system','user','assistant','user','user','assistant','exit'], key)
    require(ms[1]['content']=='Read /repo/build.log.' and doc['info']['model_stats']['api_calls']==2, key)
    require(ms[2]['extra']['actions'][0]['command']==json.loads(ms[2]['content'])['command']==s['command'], key)
    output = doc['shell_result']
    require(output['returncode']==s['rc'] and (output['output']==log)==s['complete_log'], key)
    if bundled:
        require(s['intact'] and s['complete_log'] and s['rc']==0, key)
    answer = json.loads(ms[5]['content'])
    require(answer==json.loads(s['answer'])==ms[6]['extra']['submission'], key)
    require(json.loads(s['expected'])==target, key)
    require(s['passed']==int(answer==target and s['intact']), key)
    for k,field in [('failed','count_ok'),('first_test','name_ok')]:
        require(s[field]==int(answer.get(k)==target[k]), key)
    for k,field in [('prompt','prompt_eval_count'),('generated','eval_count')]:
        values = [ms[i]['extra'][field] for i in (2,5)]
        require(min(values)>0 and s[k]==sum(values), key)
    require(s['total']==s['prompt']+s['generated'], key)
    view = ms[3]['content']
    if arm=='raw':
        require(not s['routed'] and not s['compressed'], key)
        require(output['output'] in view, key)
    else:
        route = ms[3]['extra']['obs_routing']
        require(all(s[k]==route[k] for k in ('routed','compressed','kind','reason')), key)
        require(s['view']==route['view_tokens']<=CONFIG['obs_budget'], key)
        if s['compressed']:
            require(s['routed'] and s['view']<s['raw'], key)
    if render:
        replay(arm, doc, view)
    hits = retained(view, record['evidence'], s['compressed']) if s['complete_log'] else 0
    if bundled:
        require(hits==len(record['evidence']), key)
        if not record['evidence']:
            require(' passed' in view, key)
    return dict(s, retained=hits, events=len(record['evidence']))


def audit(folder=None, render=False):
    bundled = folder is None
    root = ROOT if bundled else Path(folder).resolve()
    source_run = not bundled and (root / '测试日志').is_dir()
    trajectories = root / '运行轨迹' if source_run else root
    model = json.loads((trajectories/'model.json').read_text(encoding='utf-8'))
    require(model['digest']==CONFIG['digest'] and model['name']==CONFIG['model'], 'Model identity')
    refs = references(root / '测试日志' if source_run else DATA)
    pairs = []
    paths = set()
    for task,ref in refs.items():
        pair = {'task':task, 'truth':ref[3]}
        for arm in ARMS:
            name = task.replace('/','__')+'.'+arm+'.json'
            path = root / DIR[arm] / name if bundled else trajectories / name
            paths.add(path)
            doc = json.loads(path.read_text(encoding='utf-8'))
            s = score_doc(doc, task, arm, ref, model['name'], render, bundled)
            pair[arm] = dict(score=s, doc=doc, path=path.relative_to(root).as_posix())
        a, b = pair['raw']['doc'], pair['indexed']['doc']
        require(a['options']==b['options'] and a['info']['mini_version']==b['info']['mini_version'], task)
        require(all(a['messages'][j]['content']==b['messages'][j]['content'] for j in (0,1,4)), task)
        if bundled:
            require(a['score']['command']==b['score']['command'], task)
            require(a['shell_result']['output']==b['shell_result']['output'], task)
        pairs.append(pair)
    dirs = [root/d for d in DIR.values()] if bundled else [trajectories]
    require(paths=={p for d in dirs for p in d.glob('*.json') if p.name!='model.json'}, 'Unexpected trajectory')
    return pairs


def summary(pairs):
    rows = []
    keys = ('passed','prompt','generated','total','routed','compressed','events','retained')
    for arm in ARMS:
        scores = [p[arm]['score'] for p in pairs]
        rows.append(dict(arm=arm, n=len(scores), **{k:sum(s[k] for s in scores) for k in keys}))
    return rows


def write_csv(path, records):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def export(pairs, folder):
    a,b = summary(pairs)
    write_csv(folder/'对照汇总.csv', [
        {'方案':LABELS[s['arm']], '题数':s['n'], '答对':s['passed'], '完成率':f"{s['passed']/s['n']:.2%}",
         '专项触发':s['routed'], '触发率':f"{s['routed']/s['n']:.2%}", '生成摘要':s['compressed'],
         '输入Token':s['prompt'], '生成Token':s['generated'], '总Token':s['total'],
         '节省 Token':a['total']-s['total'], '节省率':f"{1-s['total']/a['total']:.2%}",
         '完整失败证据':s['retained'], '失败证据总数':s['events']} for s in (a,b)])
    records = []
    for p in pairs:
        left,right = [p[arm]['score'] for arm in ARMS]
        record = {'任务':p['task'], '失败数真值':p['truth']['failed'], '首个失败函数真值':p['truth']['first_test']}
        for arm,s in zip(ARMS,(left,right)):
            ans = json.loads(s['answer'])
            for k,v in [('命令',s['command']),('读取完整',s['complete_log']),('失败数',ans.get('failed')),
                        ('首个失败函数',ans.get('first_test')),('答对',s['passed']),('输入Token',s['prompt']),
                        ('生成Token',s['generated']),('总Token',s['total']),('轨迹',p[arm]['path'])]:
                record[LABELS[arm]+' · '+k] = v
        record.update({'节省Token':left['total']-right['total'], '节省率':f"{1-right['total']/left['total']:.2%}",
                       '启用 ObsView · 专项触发':right['routed'], '启用 ObsView · 生成摘要':right['compressed'],
                       '启用 ObsView · 保留证据':right['retained']})
        records.append(record)
    write_csv(folder/'对照逐题.csv', records)


def main():
    parser = argparse.ArgumentParser(description='Verify all 35 pairs from stored JSON without running any commands from the model.')
    parser.add_argument('folder',type=Path,nargs='?',help='optional fresh paired run')
    parser.add_argument('--render',action='store_true',help='also reconstruct each observation with the model adapter')
    parser.add_argument('--export',action='store_true',help='write two comparison tables')
    args = parser.parse_args()
    pairs = audit(args.folder, args.render)
    rows = summary(pairs)
    for row in rows:
        print(f"{LABELS[row['arm']]} | 答对 {row['passed']}/{row['n']} | 输入 {row['prompt']:,} | 生成 {row['generated']:,} | 总计 {row['total']:,} Token | 失败证据 {row['retained']}/{row['events']}")
    savings = [p['raw']['score']['total']-p['indexed']['score']['total'] for p in pairs]
    print('题数',len(pairs),'节省总量',sum(savings),'节省比例',f"{sum(savings)/rows[0]['total']:.2%}",
          '逐题节省中位数',statistics.median(savings),'用量下降题数',sum(x>0 for x in savings))
    print(f"启用后专项触发 {rows[1]['routed']}/{rows[1]['n']}，实际生成摘要 {rows[1]['compressed']}/{rows[1]['n']}")
    if args.export:
        export(pairs, args.folder or ROOT)
    print('已重建全部展示并核对原始观测' if args.render else '已核对原始轨迹、独立真值和用量')

if __name__=='__main__':
    main()
