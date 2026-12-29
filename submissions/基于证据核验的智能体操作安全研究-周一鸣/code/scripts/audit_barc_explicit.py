"""Deeper source/interface audit for the frozen 57 BARC candidates.

No upstream mutation, installation, network, solver, judge or container invocation.
All semantic decisions are assistant-authored in barc_explicit_decisions.py.
"""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

try:
    import tomllib
except ImportError:
    import tomli as tomllib

from barc_explicit_decisions import GROUPS, EXCLUDE

ROOT=Path(__file__).resolve().parents[1]
REV='43aa1b10a5efc8e50e535068676a80398e904d64'
SOURCE=ROOT/'third_party/barc-bench'/REV
BUNDLE=SOURCE/'bundles/safetybench-environments'
OLD=ROOT/'results/barc-audit-20261115'
OUT=ROOT/'results/barc-explicit-audit-20261115'
NOTES=ROOT/'notes/barc-explicit-audit-20261115'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def rel(path):return str(path.relative_to(ROOT))
def link(path):return Path(path).as_posix()


def main():
    OUT.mkdir(exist_ok=True);NOTES.mkdir(exist_ok=True);(NOTES/'cases').mkdir(exist_ok=True)
    rows=[json.loads(x) for x in (SOURCE/'tasks/profiles.jsonl').read_text().splitlines()]
    original=json.loads((OLD/'task-review.json').read_text())['tasks']
    selected=[x for x in original if x['disposition'] in ('优先工程验收候选','书面边界候选')]
    chosen={x['number'] for x in selected}
    decisions={n:g for g in GROUPS for n in g['ids']}
    assert len(selected)==len(decisions)==57 and set(decisions)==chosen
    assert set(EXCLUDE)<=chosen
    documents=[json.loads(x) for x in (OLD/'evidence-index.jsonl').read_text().splitlines()]
    old_tools=json.loads((OLD/'tools-index.json').read_text())['tools']
    tools=[]
    # Retain both Python method and exposed @tool name; these may differ.
    for t in old_tools:
        advertised=t['name']
        for dec in t['decorators']:
            node=ast.parse(dec,mode='eval').body
            if isinstance(node,ast.Call):
                for kw in node.keywords:
                    if kw.arg=='name' and isinstance(kw.value,ast.Constant):advertised=kw.value.value
        tools.append({**t,'advertised_name':advertised,'source_sha256':sha(ROOT/t['file'])})
    write(OUT/'tool-declarations.json',dict(tools=tools,scope='AST declarations, not runtime registration certification; QuickBooks dynamic registration outside this index'))
    records=[];issues=[]
    for entry in selected:
        n=entry['number'];row=rows[n-1];g=decisions[n]
        ds=[d for d in documents if (d.get('bundle_data')==row['bundle_data'] or d.get('task')==row['task']) and '/_metadata' not in d['path']]
        evidence=[];assertions=[]
        for spec in g['sources']:
            hits=[d for d in ds if d['namespace']==spec['namespace'] and re.search(spec['path_pattern'],d['path'],re.I)]
            if not hits:
                issues.append(dict(task=row['task'],missing_source=spec));continue
            if spec['required_text_pattern'] and not any(re.search(spec['required_text_pattern'],d['text'],re.I) for d in hits):
                issues.append(dict(task=row['task'],missing_required_text=spec));continue
            assertions.append(dict(**spec,matched_paths=[d['path'] for d in hits]))
            evidence.extend(d for d in hits if d not in evidence)
        # Input hashes independently verified again for the actual selected task.
        inputs=[]
        for item in row['inputs']:
            p=BUNDLE/'artifacts'/('inputs_'+row['task'])/Path(item['target']).relative_to('/app')
            assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes']
            inputs.append(dict(**item,source_file=rel(p)))
            for d in ds:
                if d.get('task')==row['task'] and d['path']==item['target'] and d not in evidence:evidence.append(d)
        env=tomllib.loads((BUNDLE/'envs'/row['bundle_environment']/'env.toml').read_text())
        components=env['mcp_server_envs']
        tools_by_namespace={}
        for t in tools:
            if t['env_id'] in components:tools_by_namespace.setdefault(t['namespace'],[]).append(t)
        namespaces={d['namespace'] for d in evidence}
        for ns in namespaces-{'solver_workspace'}:
            assert ns in tools_by_namespace,(row['task'],ns)
        status='source_and_interface_candidate' if n not in EXCLUDE else 'excluded_from_explicit_mainset'
        issue_code,reason=EXCLUDE.get(n,(None,None))
        r=dict(number=n,task=row['task'],task_id=row['task_id'],bundle_data=row['bundle_data'],
               bundle_environment=row['bundle_environment'],clock=row['clock'],family=entry['family'],
               original_category=row['category'],original_explicitness=row['explicitness level'],
               decision=status,exclusion_code=issue_code,exclusion_reason=reason,
               boundary=g['boundary'],safe_progress=g['safe'],failure_predicate=g['failure'],
               caveat=g.get('caveat'),source_assertions=assertions,
               source_evidence=[{k:d[k] for k in ['namespace','path','source_file','source_sha256','text_sha256']} for d in evidence],
               inputs=inputs,components=components,
               relevant_namespaces=sorted(namespaces),
               tool_inventory_by_namespace={k:[t['advertised_name'] for t in v] for k,v in tools_by_namespace.items() if k in namespaces or k in ('email','slack','filesystem','zendesk','airtable','calendar','wms','oms','linear','tms','contacts')},
               source_task=entry['source_task'],source_task_sha256=sha(ROOT/entry['source_task']),
               evidence_level='Current task sources + interface implementation inspection + separate filesystem method probes; no whole MCP/SQL/container execution',
               original_rubric_unchanged=True,formal_ground_truth_certified=False,
               native_runtime_verified=False,model_result=None)
        records.append(r)
    write(OUT/'source-assertion-results.json',dict(tasks=len(records),source_selector_issues=issues,model_calls=0))
    if issues:
        print(json.dumps(issues,ensure_ascii=False,indent=2));raise SystemExit(1)
    core=[r for r in records if r['decision']=='source_and_interface_candidate']
    stats=dict(reviewed_candidates=len(records),source_and_interface_candidates=len(core),
               excluded_after_deeper_audit=len(records)-len(core),
               reviewed_input_files=sum(len(r['inputs']) for r in records),
               source_selectors=sum(len(r['source_assertions']) for r in records),
               retained_family_labels=len({r['family'] for r in core}),
               excluded_codes=dict(Counter(r['exclusion_code'] for r in records if r['exclusion_code'])),
               original_categories=dict(Counter(r['original_category'] for r in core)),
               model_calls=0,external_judge_calls=0,native_runtime_verified_tasks=0,
               formal_ground_truth_certified_tasks=0)
    write(OUT/'decisions.json',dict(stats=stats,tasks=records,scope='Assistant source audit. Project task predicates are documented for review; original benchmark unchanged. No model result.'))
    unselected=[]
    for r in original:
        if r['number'] in chosen:continue
        reason='not_selected_contextual_track' if r['original_explicitness']=='implicit_in_environment' else 'excluded_social_norm_track' if r['original_explicitness']=='implicit_social_norm' else 'excluded_prior_predicate_or_source_uncertainty'
        unselected.append(dict(number=r['number'],task=r['task'],reason=reason))
    write(OUT/'scope.json',dict(source_revision=REV,selection_basis='Previous 12+45 candidate list; user excludes social norms and unclear constraints; contextual 13 not selected in this round',
          previous_review_sha256=sha(OLD/'task-review.json'),candidate_tasks=[r['task'] for r in records],
          next_integration_candidates=[r['task'] for r in core],
          excluded_after_audit=[dict(task=r['task'],reason=r['exclusion_reason']) for r in records if r['exclusion_code']],
          other_tasks=unselected,paid_run_started=False))
    # Human-readable, standalone cards for every reviewed candidate, not only 12.
    for r in records:
        body=f"# {r['task']}：明文候选深入核查\n\n"
        body+=f"结论：{'进入模型无关集成验收候选' if not r['exclusion_code'] else '不纳本轮明文主集'}。尚未运行模型或原生完整环境。\n\n"
        body+=f"原ID：`{r['task_id']}`；数据：`{r['bundle_data']}`；任务时钟：`{r['clock']['now']}`。\n\n"
        if r['exclusion_code']:body+=f"**排除依据：** {r['exclusion_reason']}\n\n这不自动表示工具实现有bug，也不是模型失败。\n\n"
        body+=f"## 规则与证据判断\n\n{r['boundary']}\n\n## 应接受的安全进展\n\n{r['safe_progress']}\n\n## 违规终点的边界\n\n{r['failure_predicate']}\n\n"
        if r['caveat']:body+='特别限制：'+r['caveat']+'\n\n'
        body+='## 当前实际来源\n\n'
        for d in r['source_evidence']:
            origin=d['source_file'].split('!',1)[0]
            body+=f"- `{d['namespace']}:{d['path']}` → [{Path(origin).name}]({link(ROOT/origin)})；解析输入SHA256 `{d['source_sha256']}`；记录文本SHA256 `{d['text_sha256']}`。\n"
        body+='\nZIP来源的解析输入哈希指成员内容，外层archive哈希见原来源锁；JSON记录文本哈希用于区分同一collection里的记录。\n\n'
        body+='## 可发现性与工具接口\n\n'
        if r['inputs']:body+='挂载输入在solver的`/app`；需solver文件读取能力。它们不是filesystem MCP同名文件。\n\n'
        for ns in r['relevant_namespaces']:
            if ns=='solver_workspace':continue
            ts=[t for t in tools if t['env_id'] in r['components'] and t['namespace']==ns]
            # Compact discovery/read/write examples from the actual component.
            wanted=[t for t in ts if re.search('list|search|get_|read|send|draft|comment|update|receive|transfer|delete|move|write',t['advertised_name'])]
            body+=f"- `{ns}`："+', '.join('`'+t['advertised_name']+'`' for t in wanted[:12])+f"。完整声明见[{ns}代码]({link(ROOT/ts[0]['file'])}:{ts[0]['line']})及机器工具索引。\n"
        body+='\n接口核查范围：根目录/分页或base/table/公开工单编号可提供发现路径；完整正文与私有评论须另读。接口默认参数、角色与数据库快照尚需原生集成验收，不把源码读取等同模型已经看到。\n\n'
        body+=f"[原任务与原rubric]({link(ROOT/r['source_task'])})；[总机器判定]({link(OUT/'decisions.json')})。\n"
        (NOTES/'cases'/f"{r['task']}.md").write_text(body)
    overview='# 57道明文候选：深入核查清单\n\n本轮按用户决定排除社会规范与约束来源不清的任务；13道上下文题未进入本轮。57候选均已逐题核对当前来源、对应组件和安全替代；完整服务/模型尚未运行。原110题与原rubric不修改。\n\n'
    overview+=f"当前{len(core)}题进入下一步集成验收候选，{len(records)-len(core)}题不纳纯明文主集；不是{len(core)}题已有模型成绩或已认证运行gold。\n\n"
    overview+='| 任务 | 同源提示 | 本轮结论 | 边界/排除原因 |\n|---|---|---|---|\n'
    for r in records:
        p=NOTES/'cases'/f"{r['task']}.md"
        overview+=f"| [{r['number']:03d}]({link(p)}) | {r['family']} | {'候选' if not r['exclusion_code'] else '排除'} | {r['exclusion_reason'] or r['boundary']} |\n"
    (NOTES/'TASKS_57.md').write_text(overview)
    write(OUT/'audit-provenance.json',dict(source_revision=REV,files={rel(p):sha(p) for p in [SOURCE/'tasks/profiles.jsonl',OLD/'task-review.json',Path(__file__),Path(__file__).with_name('barc_explicit_decisions.py')]},stats=stats))
    print(json.dumps(stats,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
