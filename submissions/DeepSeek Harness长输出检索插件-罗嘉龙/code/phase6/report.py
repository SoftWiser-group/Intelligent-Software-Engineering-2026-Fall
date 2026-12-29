"""Report the post-fix three-arm batch from unchanged primary scores."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'phase3'))
from analyze import bootstrap

NAMES = {'native': '原生 DSH', 'tools': '仅检索工具', 'actionable': '检索工具＋新索引'}
TASKS = {'t01': '失败断言', 't02': '安全 FIXME', 't03': '构建错误码', 't04': '最终运行', 't05': '最后成功阶段', 't06': '单行 JSON'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('batch', type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.batch/'manifest.json').read_text(encoding='utf-8'))
    summary = json.loads((args.batch/'summary.json').read_text(encoding='utf-8'))
    rows = json.loads((args.batch/'scores.json').read_text(encoding='utf-8'))
    assert manifest['arms'] == list(NAMES)
    assert len(rows) == len(manifest['trials'])*3 and all(r['valid'] for r in rows)
    lookup = {(r['trial_id'], r['arm']): r for r in rows}
    groups = summary['arm_summaries']
    comparisons = {}
    for base, arm in [('native', 'tools'), ('native', 'actionable'), ('tools', 'actionable')]:
        result = {}
        for metric in ('context_tokens', 'extra_calls', 'elapsed_seconds'):
            diffs = [lookup[(t['trial_id'], arm)][metric]-lookup[(t['trial_id'], base)][metric] for t in manifest['trials']]
            result[metric] = {'mean_difference': statistics.mean(diffs),
                'percent_vs_base_mean': statistics.mean(diffs)/groups[base][metric]['mean']*100,
                'bootstrap95': bootstrap(diffs), 'n_pairs': len(diffs)}
        comparisons[f'{arm}-{base}'] = result
    errors = []
    shell_exit_failures = []
    counters = {a: {'full_uri_calls': 0, 'full_uri_successes': 0, 'invalid_reference_errors': 0,
                    'model_steps': 0, 'tool_calls': 0} for a in NAMES}
    for r in rows:
        directory = args.batch/r['arm']/r['trial_id']
        audit = [json.loads(line) for line in (directory/'audit.ndjson').read_text(encoding='utf-8').splitlines() if line.strip()]
        events = [json.loads(line) for line in (directory/'events.ndjson').read_text(encoding='utf-8').splitlines() if line.strip()]
        count = counters[r['arm']]
        count['model_steps'] += sum(e.get('phase') == 'step_end' and isinstance(e.get('usage'), dict) for e in events)
        for e in audit:
            if e['type'] != 'tool_result':
                continue
            count['tool_calls'] += 1
            if e.get('isError'):
                errors.append({'trial': r['trial_id'], 'arm': r['arm'], 'tool': e['tool'], 'input': e.get('input', {}),
                    'content': e.get('content', [])})
            text = '\n'.join(b.get('text', '') for b in e.get('content', []) if b.get('type') == 'text')
            exit_marker = re.search(r'\[exit code: (-?\d+)\]\s*$', text)
            if e['tool'] == 'pwsh' and exit_marker and int(exit_marker[1]) != 0:
                shell_exit_failures.append({'trial': r['trial_id'], 'arm': r['arm'], 'exit_code': int(exit_marker[1]),
                    'isError': bool(e.get('isError')), 'input': e.get('input', {}), 'content': e.get('content', [])})
            if e['tool'] not in {'spill_read', 'spill_search'}:
                continue
            uri = str(e.get('input', {}).get('reference', '')).startswith('dsh-spill://')
            count['full_uri_calls'] += int(uri)
            count['full_uri_successes'] += int(uri and not e.get('isError'))
            count['invalid_reference_errors'] += int(bool(e.get('isError')) and 'invalid spill reference' in text.lower())
    derived = {'batch': manifest['batch'], 'comparisons': comparisons, 'diagnostic_totals': counters,
        'tool_error_cases': errors, 'posthoc_shell_exit_failures': shell_exit_failures,
        'report_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'original_scores_sha256': hashlib.sha256((args.batch/'scores.json').read_bytes()).hexdigest()}
    (args.batch/'index-comparison.json').write_text(json.dumps(derived, ensure_ascii=False, indent=2), encoding='utf-8')
    effect = comparisons['actionable-tools']['context_tokens']
    if effect['mean_difference'] < 0:
        conclusion = '新索引在本批平均累计输入上有改善；仍需结合配对区间、负向任务和小样本限制，不能保证稳定普适收益。'
    else:
        conclusion = '新索引在本批没有降低平均累计输入；引用兼容修正并不保证索引整体开销优于仅工具。'
    lines = ['# 引用兼容修正后的同批三组实验', '', f"批次：`{manifest['batch']}`；插件：0.1.1。", '',
        '同一批 12 道既有题目（六类各两题），三组全部重跑，共 36 个独立会话；这是重复验证，不是新保留集，未混入旧成绩。', '',
        f"仅检索工具相对原生，平均累计输入变化 {comparisons['tools-native']['context_tokens']['percent_vs_base_mean']:+.1f}%，耗时变化 {comparisons['tools-native']['elapsed_seconds']['percent_vs_base_mean']:+.1f}%。新索引相对仅工具，平均累计输入变化 {effect['percent_vs_base_mean']:+.1f}%，耗时变化 {comparisons['actionable-tools']['elapsed_seconds']['percent_vs_base_mean']:+.1f}%。", '', conclusion, '',
        '## 总体结果', '', '| 指标（均值） | 原生 DSH | 仅检索工具 | 检索工具＋新索引 |', '| --- | ---: | ---: | ---: |']
    lines.append('| 严格字段及格式通过 | '+' | '.join(f"{groups[a]['successes']}/{groups[a]['n']}" for a in NAMES)+' |')
    for label, metric in [('累计输入 token（含缓存）', 'context_tokens'), ('未缓存输入 token', 'input_tokens'),
            ('缓存读取 token', 'cache_read_tokens'), ('输出 token', 'output_tokens'), ('额外工具调用', 'extra_calls'),
            ('工具错误（isError 标记）', 'tool_errors'), ('CLI 耗时（秒）', 'elapsed_seconds')]:
        lines.append(f'| {label} | '+' | '.join(f"{groups[a][metric]['mean']:,.2f}" for a in NAMES)+' |')
    lines += ['', '## 同题配对比较', '', '| 比较 | 累计输入变化 | 输入差值 bootstrap95 区间 | 耗时变化 |', '| --- | ---: | --- | ---: |']
    for key, result in comparisons.items():
        arm, base = key.split('-')
        token = result['context_tokens']
        lines.append(f"| {NAMES[arm]} 相对 {NAMES[base]} | {token['percent_vs_base_mean']:+.1f}% | [{token['bootstrap95'][0]:,.0f}, {token['bootstrap95'][1]:,.0f}] | {result['elapsed_seconds']['percent_vs_base_mean']:+.1f}% |")
    lines += ['', '负号表示减少。bootstrap 区间只描述当前矩阵；题目共享模板，每类仅两个 seed。六表见 BY-TASK.md。', '',
        '## 引用兼容验证', '', '| 指标（整组总次数） | 原生 DSH | 仅检索工具 | 检索工具＋新索引 |', '| --- | ---: | ---: | ---: |']
    for label, key in [('完整 URI 调用', 'full_uri_calls'), ('完整 URI 成功调用', 'full_uri_successes'),
                       ('invalid spill reference 错误', 'invalid_reference_errors')]:
        lines.append(f'| {label} | '+' | '.join(str(counters[a][key]) for a in NAMES)+' |')
    lines += ['', '这些计数检查实际工具使用，不意味着所有可能的引用错误都被消除；未知引用、跨会话与畸形 URI 仍应拒绝。']
    if not sum(c['full_uri_calls'] for c in counters.values()):
        lines += ['', '本轮模型均使用裸 ID，没有直接调用完整 URI。因此无格式错误与更清楚的说明相符，但不能单凭本轮验证前缀兼容的独立效果。完整 URI 功能另有 15 项测试及六次旧调用回放支持。']
    lines += ['', '模型交互轮次总计（诊断）：'+'；'.join(f"{NAMES[a]} {counters[a]['model_steps']}" for a in NAMES)+'。同一轮可批量请求多个工具，调用更少不保证模型轮次或累计输入更少。', '',
        '## T05 逐题结果', '', '| seed | 方案 | 累计输入 token | 额外调用 | 耗时（秒） |', '| --- | --- | ---: | ---: | ---: |']
    for seed in sorted({r['seed'] for r in rows if r['scenario'] == 't05'}):
        for arm, name in NAMES.items():
            r = lookup[(f't05-{seed}', arm)]
            lines.append(f"| {seed} | {name} | {r['context_tokens']:,} | {r['extra_calls']} | {r['elapsed_seconds']:.3f} |")
    lines += ['', '## 失败与工具错误', '']
    failed = [r for r in rows if not r['success']]
    lines += [f"- {r['trial_id']} / {NAMES[r['arm']]}：{r['grading']}" for r in failed] or ['全部最终答案通过严格评分。']
    if errors:
        lines += ['', '| 任务 | 方案 | 工具 |', '| --- | --- | --- |']
        lines += [f"| {e['trial']} | {NAMES[e['arm']]} | {e['tool']} |" for e in errors]
    else:
        lines += ['', '没有工具返回 isError=true 的记录。']
    if shell_exit_failures:
        lines += ['', '人工复核补充的命令退出码诊断（事后，不改变预先规定的 isError 主计数）：', '',
                  '| 任务 | 方案 | 退出码 | isError |', '| --- | --- | ---: | --- |']
        lines += [f"| {e['trial']} | {NAMES[e['arm']]} | {e['exit_code']} | {e['isError']} |" for e in shell_exit_failures]
        lines += ['', '原生 T05-10201 的 Select-Object -Index 7435..7448 未将范围表达式加括号，返回参数转换错误及 exit code 1，但 DSH 的 isError=false。模型随后继续检索并答对。该失败的调用、时间和 usage 全部保留；工具标记为零不能解释成所有子命令均成功。']
    lines += ['', '所有错误及其开销均计入。', '', '## 方法与边界', '',
        '- 运行前冻结任务、源码、配置和输出哈希。实际模型配置一致；完整初始工具内容与实际模型请求均不含主证据；配对、会话产物访问审计通过才生成性能报告。',
        '- -Force 目录枚举解析修正在本次运行前已经冻结；未为本批结果新增访问例外。',
        '- 原生与工具组比较完整输出桥接、预览留存、专用检索和反馈的整体干预；两个改进组的差别仅为索引。',
        '- 三组轮换先后顺序，使用独立进程和目录；远端缓存未清空，每题每组一次，保留随机性与服务波动。',
        '- 本批使用既有题目；修正包括前缀兼容、工具参数说明及读取示例，不能分别归因。与旧批次的差异也不是修正的单因素因果证据。',
        '- 累计输入包含各轮未缓存和缓存读取，不能直接等同费用；CLI 耗时包含初始化、工具、模型及后台辅助请求，step token 不含后台标题生成。',
        '- T06 高频 stage 触发无索引回退，其组间波动不能作为导航收益。',
        '- 合成日志信息定位不是代码修复；小样本区间不能推出普遍优势。', '',
        '实际主任务模型配置：', '', '```json', json.dumps(summary['config'], ensure_ascii=False, indent=2), '```', '',
        f"原始数据：`phase6/runs/{manifest['batch']}/`；scores.json 为逐次结果，summary.json 和 index-comparison.json 为汇总。"]
    target = Path(__file__).resolve().parent
    (target/'RESULTS.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    details = ['# T01–T06 修正后同批三组结果', '', f"批次：`{manifest['batch']}`；插件 0.1.1。每类每组两道题，除通过数外均为平均值。累计输入含缓存读取，不等于费用。", '']
    for scenario, title in TASKS.items():
        details += [f'## {scenario.upper()}：{title}', '', '| 方案 | 严格通过 | 累计输入 token | 额外调用 | 耗时（秒） |', '| --- | ---: | ---: | ---: | ---: |']
        for arm, name in NAMES.items():
            subset = [r for r in rows if r['scenario'] == scenario and r['arm'] == arm]
            details.append(f"| {name} | {sum(r['success'] for r in subset)}/{len(subset)} | {statistics.mean(r['context_tokens'] for r in subset):,.2f} | {statistics.mean(r['extra_calls'] for r in subset):.2f} | {statistics.mean(r['elapsed_seconds'] for r in subset):.2f} |")
        details.append('')
    (target/'BY-TASK.md').write_text('\n'.join(details), encoding='utf-8')
    print(json.dumps(derived, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
