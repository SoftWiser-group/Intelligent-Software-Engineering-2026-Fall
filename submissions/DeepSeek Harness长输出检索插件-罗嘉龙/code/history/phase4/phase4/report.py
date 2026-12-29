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
               'report_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'scores_sha256': hashlib.sha256((args.batch/'scores.json').read_bytes()).hexdigest()}
    (args.batch/'index-comparison.json').write_text(json.dumps(derived, ensure_ascii=False, indent=2), encoding='utf-8')
    lines = ['# 可操作索引的保留集验证', '', f"批次：`{manifest['batch']}`。", '',
        '## 改进方案', '',
        '把“success 类出现在约 50%”改为实际可搜索的字面量、精确匹配数和末次命中附近的读取位置。抑制高频条目；没有稀疏条目时退回无索引。只提供固定词表与位置，不复制证据原文或物理行号。', '',
        '三个组共用 v2 检索工具和输出桥接，仅索引通知不同。新索引不是额外的 LLM 摘要或答案生成器。', '',
        '## 设计与验证', '',
        f"六类任务各两个未用于调试的新 seed，共 {len(manifest['trials'])} 个任务、{len(rows)} 次会话。T05 更换完成标记词；提示逐字段声明输出类型。与旧 Phase 3 的差异不能用于计算跨批次改进率，下面所有比较均在本批同任务配对内完成。", '',
        '完整工具内容与实际模型请求通过证据不可见性、配置一致性、配对完整性和产物路径审计。评分和审计沿用 Phase 3；通用分析器的样本数量说明改为从 manifest 对应数据计算，避免写死四个 seed，算法未改变。', '',
        '## 总体结果', '', '| 指标（均值） | 无索引 | 旧粗索引 | 新可操作索引 |', '| --- | ---: | ---: | ---: |']
    lines.append('| 严格字段及格式通过 | ' + ' | '.join(f"{groups[a]['successes']}/{groups[a]['n']}" for a in names) + ' |')
    for title, metric, precision in [('累计输入 token（含缓存）', 'context_tokens', 0), ('未缓存输入 token', 'input_tokens', 0),
            ('缓存读取 token', 'cache_read_tokens', 0), ('额外工具调用', 'extra_calls', 2), ('工具错误', 'tool_errors', 2), ('CLI 耗时（秒）', 'elapsed_seconds', 2)]:
        lines.append(f'| {title} | ' + ' | '.join(f"{groups[a][metric]['mean']:,.{precision}f}" for a in names) + ' |')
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
    failures = [r for r in rows if not r['success']]
    if failures:
        lines += ['', '严格评分失败：'] + [f"- {r['trial_id']} / {r['arm']}: {r['grading']}" for r in failures]
    lines += ['', '## 结论边界', '',
        '- 这是调试后首次保留集验证，每类仅两个 seed，仍共享模板；不能据此保证真实项目上普遍有效。',
        '- 每组只有一次运行，保留模型随机性、缓存与服务时间波动的影响；bootstrap 只描述当前矩阵。',
        '- 新索引使用末次锚点，适合“最后／最终”类问题；早期根因或多跳关联任务可能需要不同导航策略。',
        '- 高频词退回无索引能限制提示开销，但也会放弃某些有用结构；词表之外的日志格式可能得不到帮助。',
        '- 实验范围仍是长输出信息检索，不能直接等同于代码修复或真实软件质量提升。累计输入含缓存读取，不等同费用。', '',
        f"完整数据：`phase4/runs/{manifest['batch']}/`；`scores.json` 为逐次评分，`index-comparison.json` 记录配对比较和派生脚本哈希。"]
    target = Path(__file__).resolve().parent/'RESULTS.md'
    target.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(target)
    print(json.dumps(comparisons, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
