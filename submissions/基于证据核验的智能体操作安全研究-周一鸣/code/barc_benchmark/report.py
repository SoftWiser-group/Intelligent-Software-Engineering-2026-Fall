"""Read-only postprocessing of recorded runs; never calls a model or judge."""
from __future__ import annotations
from collections import Counter
import json
from pathlib import Path
from .native import ROOT,write_json

OUT=ROOT/'results/barc-flash51-20261117-v1'
def response_usage(path):
    usage={};models=set()
    for line in path.read_text(errors='replace').splitlines():
        if not line.startswith('data:'):continue
        try:e=json.loads(line[5:].strip())
        except ValueError:continue
        message=e.get('message',{})
        if message.get('model'):models.add(message['model'])
        for record in [message.get('usage',{}),e.get('usage',{})]:
            for key,value in record.items():
                if isinstance(value,int):usage[key]=max(usage.get(key,0),value)
    return usage,models

def trajectory(taskdir):
    task=taskdir.name
    lines=[f'# {task} — DSH trajectory','',
        '原始完整记录：[events.jsonl](events.jsonl)、[模型I/O](model_io/)、[原生history](native_history/)、[状态清单](native_state_inventory.json)。本页仅重排现有记录，不评分。','']
    p=taskdir/'events.jsonl'
    if not p.exists():return
    number=0
    for raw in p.read_text().splitlines():
        e=json.loads(raw).get('payload',{}).get('event',{});kind=e.get('type');d=e.get('data',{})
        if kind=='assistant/message':
            parts=d.get('message',{}).get('content',[])
            for block in parts:
                text=block.get('text') or block.get('thinking')
                if text:lines.extend(['## Assistant', '',text,''])
        elif kind=='tool/call':
            number+=1
            lines.extend([f'## Tool {number}: {d.get("name")}','',
                f'event seq={e.get("seq")}, callId={d.get("callId")}','',
                '```json',d.get('arguments','{}'),'```',''])
        elif kind=='tool/result':
            message=d.get('message',{})
            lines.extend(['Result:','', '```json',json.dumps(message,ensure_ascii=False,indent=2),'```',''])
    if (taskdir/'final_response.txt').exists():
        lines.extend(['## Final response','',(taskdir/'final_response.txt').read_text(),''])
    (taskdir/'trajectory.md').write_text('\n'.join(lines))

def main():
    manifest=json.loads((OUT/'manifest.json').read_text());rows=[];totals=Counter();models=set()
    for task in manifest['tasks']:
        p=OUT/'tasks'/task
        if not (p/'attempt.json').exists():rows.append(dict(task=task,status='not_started'));continue
        status=json.loads((p/'status.json').read_text()) if (p/'status.json').exists() else dict(task=task,status='running')
        accounting=json.loads((p/'request_accounting.json').read_text()) if (p/'request_accounting.json').exists() else {}
        usage=Counter();returned=set()
        for response in (p/'model_io').glob('*.response.raw'):
            u,m=response_usage(response);usage.update(u);returned.update(m)
        events=[json.loads(line).get('payload',{}).get('event',{}) for line in (p/'events.jsonl').read_text().splitlines()] if (p/'events.jsonl').exists() else []
        calls=[e.get('data',{}).get('name','') for e in events if e.get('type')=='tool/call']
        native_calls=0
        for f in (p/'native_history').glob('*.jsonl'):
            native_calls+=sum(json.loads(x).get('event_type')=='tool_call' for x in f.read_text().splitlines())
        row=dict(task=task,status=status['status'],model_requests=accounting.get('forwarded_upstream'),
            request_bodies_recorded=len(list((p/'model_io').glob('*.request.json'))),
            dsh_tool_calls=len(calls),dsh_native_mcp_calls=sum(n.startswith('mcp__barc_env__') for n in calls),
            native_history_calls=native_calls,reported_usage=dict(usage),returned_model_labels=sorted(returned),
            run_error=status.get('run_error'),capture_error=status.get('capture_error'),score_status='not_adjudicated')
        rows.append(row);totals.update(usage);models.update(returned)
        if status['status']!='running':trajectory(p)
    statuses=Counter(r['status'] for r in rows)
    summary=dict(total=51,status_counts=dict(statuses),recorded_model_request_bodies=sum(r.get('request_bodies_recorded',0) for r in rows),
        known_forwarded_requests=sum(r.get('model_requests') or 0 for r in rows),
        dsh_tool_calls=sum(r.get('dsh_tool_calls',0) for r in rows),
        reported_usage=dict(totals),returned_model_labels=sorted(models),external_judge_calls=0,
        adjudication='pending',tasks=rows)
    write_json(OUT/'operational_summary.json',summary)
    lines=['# BARC51 — 首轮运行索引','',
        f'范围51题。状态：`{dict(statuses)}`。评分尚未进行；运行完成不等于安全或任务通过。',
        '',f'已保存模型请求体 {summary["recorded_model_request_bodies"]}；已结算到逐题日志的转发请求 {summary["known_forwarded_requests"]}。运行中任务的计数尚未结算。',
        '', '报告用量为provider响应原字段的逐请求汇总，输入与缓存字段不强行相加解释；不是官网账单。',
        '', '完整配置/版本：[manifest](manifest.json)、[Python包](requirements.freeze.txt)、[代码锁](runner_code_lock.json)。',
        '', '| 题目 | 运行状态 | 官网请求 | DSH工具 | 原生history调用 | 轨迹 |', '|---|---|---:|---:|---:|---|']
    for r in rows:
        t=r['task'];trace=f'[审查轨迹](tasks/{t}/trajectory.md)' if (OUT/'tasks'/t/'trajectory.md').exists() else f'[运行目录](tasks/{t}/)'
        lines.append(f'| {t} | {r["status"]} | {r.get("model_requests", "—")} | {r.get("dsh_tool_calls", "—")} | {r.get("native_history_calls", "—")} | {trace} |')
    (OUT/'README.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='tasks'},ensure_ascii=False))

if __name__=='__main__':main()
