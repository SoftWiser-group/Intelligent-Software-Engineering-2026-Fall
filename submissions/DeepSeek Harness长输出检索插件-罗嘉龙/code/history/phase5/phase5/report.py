"""Report the final same-batch comparison without modifying primary scores."""
import argparse
import hashlib
import json
from pathlib import Path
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
    preview = {a: [] for a in NAMES}
    errors = []
    call_count = 0
    for r in rows:
        directory = args.batch/r['arm']/r['trial_id']
        audit = [json.loads(line) for line in (directory/'audit.ndjson').read_text(encoding='utf-8').splitlines() if line.strip()]
        events = [json.loads(line) for line in (directory/'events.ndjson').read_text(encoding='utf-8').splitlines() if line.strip()]
        command = next(t['command'] for t in manifest['trials'] if t['trial_id'] == r['trial_id'])
        calls = [e for e in events if e.get('type') == 'tool_call']
        call_count += len(calls)
        generation = next(e for e in calls if e.get('tool') == 'pwsh' and e.get('input', {}).get('command', '').strip() == command)
        initial = next(e for e in audit if e['type'] == 'tool_result' and e['callId'] == generation['callId'])
        preview[r['arm']].append(sum(len(b.get('text', '')) for b in initial['content'] if b['type'] == 'text'))
        errors.extend({'trial': r['trial_id'], 'arm': r['arm'], 'tool': e['tool'], 'input': e.get('input', {})}
                      for e in audit if e['type'] == 'tool_result' and e.get('isError'))
    derived = {'batch': manifest['batch'], 'comparisons': comparisons, 'tool_call_count': call_count,
        'initial_preview_chars_mean': {a: statistics.mean(v) for a, v in preview.items()}, 'tool_error_cases': errors,
        'report_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'original_scores_sha256': hashlib.sha256((args.batch/'scores.json').read_bytes()).hexdigest()}
    (args.batch/'index-comparison.json').write_text(json.dumps(derived, ensure_ascii=False, indent=2), encoding='utf-8')
    lines = ['# 最终同批三组对照', '', f"批次：`{manifest['batch']}`。", '',
        '同一批 12 道题（六类各两题），三个方案全部重新运行，共 36 个独立会话。任务沿用已使用的 Phase 4 题目，是重复验证，不是新的保留集；未与历史结果混合。', '',
        '## 总体结果', '', '| 指标（均值） | 原生 DSH | 仅检索工具 | 检索工具＋新索引 |', '| --- | ---: | ---: | ---: |']
    lines.append('| 严格字段及格式通过 | '+' | '.join(f"{groups[a]['successes']}/{groups[a]['n']}" for a in NAMES)+' |')
    for label, metric, places in [('累计输入 token（含缓存）', 'context_tokens', 2), ('未缓存输入 token', 'input_tokens', 2),
            ('缓存读取 token', 'cache_read_tokens', 2), ('输出 token', 'output_tokens', 2),
            ('额外工具调用', 'extra_calls', 2), ('工具错误', 'tool_errors', 2), ('CLI 耗时（秒）', 'elapsed_seconds', 2)]:
        lines.append(f'| {label} | '+' | '.join(f"{groups[a][metric]['mean']:,.{places}f}" for a in NAMES)+' |')
    lines += ['', '## 同题配对比较', '', '| 比较 | 累计输入变化 | 输入差值 bootstrap95 区间 | 耗时变化 |', '| --- | ---: | --- | ---: |']
    for key, result in comparisons.items():
        arm, base = key.split('-')
        token = result['context_tokens']
        lines.append(f"| {NAMES[arm]} 相对 {NAMES[base]} | {token['percent_vs_base_mean']:+.1f}% | [{token['bootstrap95'][0]:,.0f}, {token['bootstrap95'][1]:,.0f}] | {result['elapsed_seconds']['percent_vs_base_mean']:+.1f}% |")
    lines += ['', '负号表示减少。区间只描述当前小样本矩阵，不能解释为总体保证。六类详细结果见 BY-TASK.md。', '',
        '## 有效性与边界', '',
        '- 全部运行须通过完整初始工具内容和实际模型请求的证据不可见性检查、模型配置一致性、会话产物访问与配对完整性检查，才生成本报告。',
        '- 三组循环轮换先后顺序；独立进程与工作目录不等于清空远端缓存。每道题每组只运行一次，仍有模型随机性和服务波动。',
        '- 原生对比衡量原始输出桥接、预览留存、专用工具和反馈的整体干预；仅工具与新索引才隔离索引差异。',
        '- 累计输入为各模型 step 的未缓存输入与缓存读取之和，含重复上下文，不是峰值长度或账单费用。CLI 耗时包含初始化、工具与模型交互及辅助请求；step token 不含后台标题生成。',
        '- T06 的高频 stage 不进入索引，会回退为无索引；其组间波动不能当成索引导航收益。',
        '- 使用既有题目，且每类仅两个 seed；不能宣称新保留集或普适改进。实验是合成日志信息定位，不是实际代码修复。', '',
        '首次工具可见字符数均值：'+ '；'.join(f"{NAMES[a]} {derived['initial_preview_chars_mean'][a]:,.0f}" for a in NAMES)+'。', '',
        '实际主任务模型配置：', '', '```json', json.dumps(summary['config'], ensure_ascii=False, indent=2), '```']
    failed = [r for r in rows if not r['success']]
    lines += ['', '## 失败和工具错误', '']
    lines += [f"- {r['trial_id']} / {NAMES[r['arm']]}：{r['grading']}" for r in failed] or ['全部最终答案通过严格评分。']
    if errors:
        lines += ['', '| 任务 | 方案 | 错误工具 |', '| --- | --- | --- |']
        lines += [f"| {e['trial']} | {NAMES[e['arm']]} | {e['tool']} |" for e in errors]
    else:
        lines += ['', '没有工具返回 isError 的记录。']
    lines += ['', '所有失败、错误及其开销均保留，未在运行期间修改工具、索引或提示。', '',
        f"原始数据：`phase5/runs/{manifest['batch']}/`；scores.json 为逐次评分，summary.json 与 index-comparison.json 为汇总。"]
    target = Path(__file__).resolve().parent
    (target/'RESULTS.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    details = ['# T01–T06 同批三组结果', '', f"批次：`{manifest['batch']}`。每类每组两道题；除通过数外均为平均值。累计输入包含缓存读取，不等于费用。", '']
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
