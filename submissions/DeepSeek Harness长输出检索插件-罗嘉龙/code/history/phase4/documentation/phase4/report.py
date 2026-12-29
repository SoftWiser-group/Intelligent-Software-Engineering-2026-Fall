"""Describe held-out index comparisons without changing the primary scorer."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'phase3'))
from analyze import bootstrap


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('batch', type=Path)
    args = parser.parse_args()
    summary = json.loads((args.batch/'summary.json').read_text(encoding='utf-8'))
    rows = json.loads((args.batch/'scores.json').read_text(encoding='utf-8'))
    manifest = json.loads((args.batch/'manifest.json').read_text(encoding='utf-8'))
    assert len(rows) == len(manifest['trials'])*3 and all(r['valid'] for r in rows)
    names = {'tools': '无索引', 'coarse': '旧粗索引', 'actionable': '新可操作索引'}
    groups = summary['arm_summaries']
    lookup = {(r['trial_id'], r['arm']): r for r in rows}
    diagnostics = {}
    uri_errors = []
    for row in rows:
        directory = args.batch/row['arm']/row['trial_id']
        events = [json.loads(line) for line in (directory/'events.ndjson').read_text(encoding='utf-8').splitlines()]
        audit = [json.loads(line) for line in (directory/'audit.ndjson').read_text(encoding='utf-8').splitlines()]
        uri_errors.extend({'trial': row['trial_id'], 'arm': row['arm'], 'tool': e['tool']}
            for e in audit if e['type'] == 'tool_result' and e.get('isError') and str(e.get('input', {}).get('reference', '')).startswith('dsh-spill://'))
        diagnostics[(row['trial_id'], row['arm'])] = {
            'model_steps': sum(e.get('phase') == 'step_end' and isinstance(e.get('usage'), dict) for e in events),
            'zero_match_searches': sum(e['type'] == 'tool_result' and e.get('tool') == 'spill_search' and ': 0 total matches;' in ''.join(b.get('text', '') for b in e.get('content', [])) for e in audit),
        }
    comparisons = {}
    for base, treatment in [('tools', 'actionable'), ('coarse', 'actionable')]:
        result = {}
        for metric in ('context_tokens', 'extra_calls', 'elapsed_seconds'):
            differences = [lookup[(t['trial_id'], treatment)][metric]-lookup[(t['trial_id'], base)][metric] for t in manifest['trials']]
            result[metric] = {'mean_difference': statistics.mean(differences),
                             'percent_vs_base_mean': statistics.mean(differences)/groups[base][metric]['mean']*100,
                             'bootstrap95': bootstrap(differences), 'n_pairs': len(differences)}
        comparisons[f'{treatment}-{base}'] = result
    derived = {'batch': manifest['batch'], 'comparisons': comparisons,
               'posthoc_trajectory_diagnostics': {arm: {key: statistics.mean(diagnostics[(r['trial_id'], arm)][key] for r in rows if r['arm'] == arm) for key in ('model_steps', 'zero_match_searches')} for arm in names},
               'report_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'original_scores_sha256': hashlib.sha256((args.batch/'scores.json').read_bytes()).hexdigest()}
    (args.batch/'index-comparison.json').write_text(json.dumps(derived, ensure_ascii=False, indent=2), encoding='utf-8')
    lines = ['# 可操作索引的保留集验证', '', f"批次：`{manifest['batch']}`。", '',
        '**本轮结论：** 新索引有较好的平均收益趋势，T04、T05 的点估计改善较大；整体区间仍跨零，且 T02、T03 出现退化，因此暂不能证明稳定的整体优势。默认无索引仍是保守选择，新索引保留为实验选项。', '',
        '## 改进方案', '',
        '把“success 类出现在约 50%”改为实际可搜索的字面量、精确匹配数和末次命中附近的读取位置。抑制高频条目；没有稀疏条目时退回无索引。只提供固定词表与位置，不复制证据原文或物理行号。', '',
        '三个组共用 v2 检索工具和输出桥接，仅索引通知不同。新索引不是额外的 LLM 摘要或答案生成器。', '',
        '## 设计与验证', '',
        f"六类任务各两个在索引设计冻结后选定的 seed，共 {len(manifest['trials'])} 个任务、{len(rows)} 次会话。T05 更换完成标记词；提示逐字段声明输出类型。此前因余额不足只完成两个 T01 的三组运行；充值后完整重跑，索引、工具、任务和提示哈希均与原计划一致，未依据先前六次结果调参，也不混合两批数据。与旧 Phase 3 的差异不能用于计算跨批次改进率，下面所有比较均在本批同任务配对内完成。", '',
        '完整工具内容与实际模型请求通过证据不可见性、配置一致性、配对完整性和产物路径审计。评分和审计沿用 Phase 3；通用分析器的样本数量说明改为从 manifest 对应数据计算，避免写死四个 seed，算法未改变。', '',
        '## 总体结果', '', '| 指标（均值） | 无索引 | 旧粗索引 | 新可操作索引 |', '| --- | ---: | ---: | ---: |']
    lines.append('| 严格字段及格式通过 | ' + ' | '.join(f"{groups[a]['successes']}/{groups[a]['n']}" for a in names) + ' |')
    for title, metric, precision in [('累计输入 token（含缓存）', 'context_tokens', 0), ('未缓存输入 token', 'input_tokens', 0),
            ('缓存读取 token', 'cache_read_tokens', 0), ('额外工具调用', 'extra_calls', 2), ('工具错误', 'tool_errors', 2), ('CLI 耗时（秒）', 'elapsed_seconds', 2)]:
        lines.append(f'| {title} | ' + ' | '.join(f"{groups[a][metric]['mean']:,.{precision}f}" for a in names) + ' |')
    for title, key in [('模型交互轮次（事后诊断）', 'model_steps'), ('无匹配搜索次数（事后诊断）', 'zero_match_searches')]:
        lines.append(f'| {title} | ' + ' | '.join(f"{derived['posthoc_trajectory_diagnostics'][a][key]:.2f}" for a in names) + ' |')
    lines += ['', '交互轮次与无匹配搜索是为解释轨迹而补充的事后诊断，不替代预先约定的成功、累计输入、调用次数与耗时指标。同一步可以请求多次工具调用，因此工具调用数相同也可能有不同的模型轮次与累计输入。']
    lines += ['', '## 新索引的配对比较', '', '| 参照组 | 累计输入变化 | 当前矩阵 bootstrap95 区间 | 耗时变化 |', '| --- | ---: | --- | ---: |']
    for key, metrics in comparisons.items():
        base = key.split('-')[1]
        token = metrics['context_tokens']
        lines.append(f"| {names[base]} | {token['percent_vs_base_mean']:+.1f}% | [{token['bootstrap95'][0]:,.0f}, {token['bootstrap95'][1]:,.0f}] token | {metrics['elapsed_seconds']['percent_vs_base_mean']:+.1f}% |")
    lines += ['', '## 各任务族', '', '| 任务 | 无索引输入均值 | 旧粗索引输入均值 | 新索引输入均值 |', '| --- | ---: | ---: | ---: |']
    for scenario, families in summary['task_family_means'].items():
        lines.append(f'| {scenario.upper()} | ' + ' | '.join(f"{families[a]['context_tokens']:,.0f}" for a in names) + ' |')
    lines += ['', 'T05 的逐次额外调用：', '', '| seed | 无索引 | 旧粗索引 | 新索引 |', '| --- | ---: | ---: | ---: |']
    for seed in sorted({r['seed'] for r in rows if r['scenario'] == 't05'}):
        lines.append(f'| {seed} | ' + ' | '.join(str(lookup[(f't05-{seed}', a)]['extra_calls']) for a in names) + ' |')
    lines += ['', 'T05 的模型交互轮次（事后诊断）：', '', '| seed | 无索引 | 旧粗索引 | 新索引 |', '| --- | ---: | ---: | ---: |']
    for seed in sorted({r['seed'] for r in rows if r['scenario'] == 't05'}):
        lines.append(f'| {seed} | ' + ' | '.join(str(diagnostics[(f't05-{seed}', a)]['model_steps']) for a in names) + ' |')
    if uri_errors:
        lines += ['', '负向案例：以下运行把完整 `dsh-spill://…` URI 填进只接受裸 ID 的 reference，被拒绝后才改正。这些额外纠错轮次及成本全部保留；T02、T03 新索引组的开销上升受到该参数使用问题影响，不能全部归为检索导航本身无效。此次没有在看过结果后修改工具或提示；是否通过 URI 容错／更清楚的提示解决，需要另行验证。', '', '| 任务 | 组 | 工具 |', '| --- | --- | --- |']
        lines += [f"| {e['trial']} | {names[e['arm']]} | {e['tool']} |" for e in uri_errors]
    failures = [r for r in rows if not r['success']]
    if failures:
        lines += ['', '严格评分失败：'] + [f"- {r['trial_id']} / {r['arm']}: {r['grading']}" for r in failures]
    lines += ['', '## 结论边界', '',
        '- 这是索引设计冻结后的首次完整保留集验证，每类仅两个 seed，仍共享模板；不能据此保证真实项目上普遍有效。',
        '- 每组只有一次运行，保留模型随机性、缓存与服务时间波动的影响；bootstrap 只描述当前矩阵。',
        '- 新索引使用末次锚点，适合“最后／最终”类问题；早期根因或多跳关联任务可能需要不同导航策略。',
        '- 高频词退回无索引能限制提示开销，但也会放弃某些有用结构；词表之外的日志格式可能得不到帮助。',
        '- T06 的密集 stage 词触发无索引回退；该类组间差异不能当成新索引导航收益。',
        '- 新设计同时改变词表、精确数量、锚点、筛选和行动指引；此次比较不能分别归因于某个字段，也没有验证其他检索窗口默认值下的收益。',
        '- 实验范围仍是长输出信息检索，不能直接等同于代码修复或真实软件质量提升。累计输入含缓存读取，不等同费用。', '',
        f"完整数据：`phase4/runs/{manifest['batch']}/`；`scores.json` 为逐次评分，`index-comparison.json` 记录配对比较和派生脚本哈希。"]
    target = Path(__file__).resolve().parent/'RESULTS.md'
    target.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    details = ['# T01–T06 分任务结果', '', f"批次：`{manifest['batch']}`。每类每组两次运行；除严格通过数外均为平均值。累计输入含缓存读取，不等同费用。", '']
    task_names = {'t01': '失败断言', 't02': '安全 FIXME', 't03': '构建错误码', 't04': '最终运行', 't05': '最后成功阶段', 't06': '单行 JSON'}
    for scenario in sorted({r['scenario'] for r in rows}):
        details += [f"## {scenario.upper()}：{task_names[scenario]}", '', '| 方案 | 严格通过 | 累计输入 token | 额外调用 | 耗时（秒） |', '| --- | ---: | ---: | ---: | ---: |']
        for arm in names:
            subset = [r for r in rows if r['scenario'] == scenario and r['arm'] == arm]
            details.append(f"| {names[arm]} | {sum(r['success'] for r in subset)}/{len(subset)} | {statistics.mean(r['context_tokens'] for r in subset):,.2f} | {statistics.mean(r['extra_calls'] for r in subset):.2f} | {statistics.mean(r['elapsed_seconds'] for r in subset):.2f} |")
        details.append('')
    (target.parent/'BY-TASK.md').write_text('\n'.join(details), encoding='utf-8')
    print(target)
    print(json.dumps(comparisons, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
