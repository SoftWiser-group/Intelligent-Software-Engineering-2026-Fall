"""Generate a readable report only from a validated, complete summary."""
import argparse
import json
from pathlib import Path
import statistics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('batch', type=Path)
    parser.add_argument('--output', type=Path, default=Path('phase3/RESULTS.md'))
    args = parser.parse_args()
    summary = json.loads((args.batch/'summary.json').read_text(encoding='utf-8'))
    rows = json.loads((args.batch/'scores.json').read_text(encoding='utf-8'))
    manifest = json.loads((args.batch/'manifest.json').read_text(encoding='utf-8'))
    assert len(rows) == len(manifest['trials'])*len(manifest['arms']) and all(r['valid'] for r in rows)
    arms = summary['arm_summaries']
    names = {'native': '原生', 'tools': '仅检索工具', 'indexed': '检索工具＋索引'}
    lines = ['# 长工具输出检索：修订后的三组实验', '',
        f"批次：`{summary['batch']}`；协议：`{summary['version']}`。", '',
        '**本批选择：推荐 `course-v2-tools`（仅检索工具），将 `course-v2-indexed` 保留为实验选项。** 这是一项根据本批成本与耗时作出的工程选择，不是对索引普遍无效的证明。', '',
        '## 问题与方法', '',
        'DSH 会保留长输出并给模型一个受限视图。Windows pwsh 路径中可能同时存在“原始 stdout 的 spill”与“格式化后受限视图的 spill”；检索后者可能找不到已被收集器截去的证据。此项目将会话内 opaque reference 直接绑定原始 stdout/stderr，提供字面量检索和受限窗口读取；可选索引只报告通用标记的数量与位置区间，不复制命中原文。', '',
        'v2 在检索结果中提供物理行号、全量扫描说明、匹配总数、末尾匹配选项和参数限幅，以减少无效重试，并明确证据充分时应停止检索。工具不能强制模型停止思考，因此仍需实测。', '',
        '## 实验与有效性', '',
        f"六类合成任务，每类四个 seed，共 {len(manifest['trials'])} 个配对任务、{len(rows)} 次独立会话。三组使用相同输出与提示，按循环顺序运行；仅工具组和索引组唯一的配置差别是是否返回索引。", '',
        '旧 Phase 2 曾发生预览证据可见问题，新数据单独生成、单独统计。每个新任务均通过完整工具内容与实际模型请求两次校验；最终答案按 JSON 字段、类型和值评分，T05 行号容差 ±2。所有配对与审计材料齐全才允许生成本报告。', '',
        '**干预边界：** 原生 DSH 会对收集器视图做二次留存；插件接管 spill 后通常保留更长的收集器预览。因此 native 对比衡量桥接、留存交互、检索工具与反馈构成的整体 Harness 干预，不能全部归因于工具或索引。tools 与 indexed 的差别才是索引消融。', '',
        '主任务实际配置：', '', '```json', json.dumps(summary['config'], ensure_ascii=False, indent=2), '```', '',
        'temperature 为 null 表示调用未显式覆盖 provider 默认值；远端默认值与实现仍可能变化。辅助标题请求独立保留，不作为主任务模型漂移。', '',
        '## 总体结果', '',
        '| 指标 | 原生 | 仅检索工具 | 检索工具＋索引 |',
        '| --- | ---: | ---: | ---: |']
    lines.append('| 严格字段及格式成功 | ' + ' | '.join(f"{arms[a]['successes']}/{arms[a]['n']}" for a in names) + ' |')
    previews = {a: [] for a in names}
    audits = {}
    for trial in manifest['trials']:
        for arm in names:
            path = args.batch/arm/trial['trial_id']/'audit.ndjson'
            audit = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
            audits[(trial['trial_id'], arm)] = audit
            initial = next(r for r in audit if r['type'] == 'tool_result' and r['input'].get('command', '').strip() == trial['command'])
            previews[arm].append(sum(len(b.get('text', '')) for b in initial['content']))
    lines.append('| 首次工具可见字符数均值 | ' + ' | '.join(f'{statistics.mean(previews[a]):,.0f}' for a in names) + ' |')
    for label, metric, places in [('累计上下文输入均值', 'context_tokens', 0), ('未缓存输入均值', 'input_tokens', 0),
            ('缓存读取输入均值', 'cache_read_tokens', 0), ('模型输出 token 均值', 'output_tokens', 0),
            ('额外工具调用均值', 'extra_calls', 2), ('工具错误均值', 'tool_errors', 2), ('完整 CLI 耗时均值（秒）', 'elapsed_seconds', 2)]:
        lines.append(f'| {label} | ' + ' | '.join(f"{arms[a][metric]['mean']:,.{places}f}" for a in names) + ' |')
    lines += ['', '累计输入为各 step 的未缓存输入＋缓存读取之和，包含重复上下文；它不是峰值上下文，也不是账单金额。收益主要来自减少重复缓存上下文读取，未缓存输入均值反而略增，不能将累计 token 降幅直接解释为费用降幅。耗时包含 CLI 初始化、工具执行、模型请求与后台标题生成；CLI step token 统计不含标题生成。', '',
        '## 配对差异', '', '| 比较 | 累计输入差异 | 当前矩阵 bootstrap 95% 区间 | 耗时差异（秒） |', '| --- | ---: | --- | ---: |']
    for comparison, metrics in summary['paired'].items():
        arm, base = comparison.split('-')
        value = metrics['context_tokens']
        low, high = value['bootstrap95']
        percent = value['mean_difference']/arms[base]['context_tokens']['mean']*100
        lines.append(f"| {names[arm]} − {names[base]} | {value['mean_difference']:,.0f}（{percent:+.1f}%） | [{low:,.0f}, {high:,.0f}] | {metrics['elapsed_seconds']['mean_difference']:+.2f} |")
    lines += ['', '区间是固定矩阵内逐任务重采样的描述，任务共享模板、样本不完全独立；不作为总体显著性或非劣效保证。成功率相同只表示本批未观察到差异。', '',
        '## 任务族分解', '', '| 任务 | 原生输入均值 | 仅工具输入均值 | 工具＋索引输入均值 |', '| --- | ---: | ---: | ---: |']
    task_names = {'t01': '失败断言', 't02': '安全标记', 't03': '错误码', 't04': '最终运行', 't05': '最后成功阶段', 't06': '单行 JSON'}
    for task, groups in summary['task_family_means'].items():
        lines.append(f'| {task.upper()} {task_names[task]} | ' + ' | '.join(f"{groups[a]['context_tokens']:,.0f}" for a in names) + ' |')
    lines += ['', '## 轨迹案例与负向结果', '']
    native_case = json.dumps([r.get('input') for r in audits.get(('t03-9101', 'native'), []) if r['type'] == 'tool_result'])
    if 'dsh-spill-' in native_case and 'dsh-subprocess-' in native_case:
        lines += ['T03-9101 原生轨迹检索过格式化视图的 spill，也读取了真实 stdout spill；这是两个留存层次造成额外探索的实例。改进组可直接以 reference 检索原始 stdout。这个案例支持桥接路径的作用，但不能单独证明所有节省来自该机制。', '']
    uri_errors = [(key, r) for key, audit in audits.items() for r in audit if r['type'] == 'tool_result' and r.get('isError') and str(r.get('input', {}).get('reference', '')).startswith('dsh-spill://')]
    if uri_errors:
        lines += ['本批出现把完整 URI 作为裸 reference 参数提交而被拒绝的情况；错误与额外调用均保留。这说明工具提示仍有可用性改进空间，不能宣称 v2 消除了所有参数错误。', '']
    t05 = [r for r in rows if r['scenario'] == 't05']
    lines += ['T05（最后成功阶段）的调用情况：', '', '| seed | 原生额外调用 | 仅工具额外调用 | 工具＋索引额外调用 |', '| --- | ---: | ---: | ---: |']
    for seed in sorted({r['seed'] for r in t05}):
        lines.append(f'| {seed} | ' + ' | '.join(str(next(r['extra_calls'] for r in t05 if r['seed'] == seed and r['arm'] == a)) for a in names) + ' |')
    lines += ['', '以上是在新任务和新配置下的观察，不能直接与旧 T05 的 18.75 次调用对比并宣称单个改动消除了退化。', '']
    failures = [r for r in rows if not r['success']]
    if failures:
        lines += ['严格评分失败：', '', '| 任务 | 组 | 判定原因 |', '| --- | --- | --- |']
        for row in failures:
            lines.append(f"| {row['trial_id']} | {names[row['arm']]} | {row['grading']} |")
        if summary['batch'] == 'formal-v2-20261104':
            lines += ['', '已人工核对 T05-9103 原生组：阶段与行号正确，时长数值为 20.99，但返回 JSON number `20.99`，没有按题目要求返回带单位的字符串 `"20.99s"`。该例按既定严格规则失败，属于格式／类型偏差，不能据此宣称插件提高了证据定位正确率。提示中的通用“数值字段使用 JSON number”与时长带单位要求也可能增加理解负担，属于实验局限。', '']
    lines += ['', '## 解释与局限', '',
        '- 此处验证的是输出信息定位，不能直接推出真实代码修复、软件质量或真实仓库开发速度提高。',
        '- 三组消融能比较当前工具包与当前索引的增益，不能把 v2 与旧 Phase 2 的数值差异归因于单个改动。',
        '- 当前六类任务、四个 seed 和一次运行仍较小；模型随机性、缓存状态与服务波动可能影响结果。',
        '- 自动路径审计只认可当前运行发出的 spill 路径与 reference，但不等同于系统级沙箱或任意 shell 行为的安全证明。',
        '- 数据检查期间修正了两个审计误判：已发出 ID 的完整 URI 形式，以及已发出 spill 的精确父目录枚举。未修改工具错误、回答或成本；原分析器留在快照，实际分析代码哈希和理由另行保留。审计细则并非完全事前冻结。',
        '- 不应根据总体平均值隐去单类任务退化；保留全部失败、工具错误和逐任务指标。', '',
        '## 复现与提交', '',
        f"原始轨迹保留在 `phase3/runs/{summary['batch']}/`；`manifest.json` 包含冻结任务、提示、源码快照哈希、配置与顺序。`scores.json` 为逐任务结果，`summary.json` 为汇总与区间。", '',
        '使用 `phase3/export.py` 导出脱敏 ZIP（含源码快照、提示、逐次记录、完整工具／模型请求、评分、摘要与校验哈希）；`.env`、密钥与本机 DSH home 不进入导出。', '',
        '汇报可按“瓶颈观察 → 插件设计 → 有效性漏洞与修正 → 三组对照 → 负向案例 → 局限”展开，演示一条完整的生成、定向检索和结构化回答轨迹。']
    args.output.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(args.output)


if __name__ == '__main__':
    main()
