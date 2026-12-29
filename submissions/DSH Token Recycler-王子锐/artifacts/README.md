# 开发记录与实验材料

[汇报文件](../slides/slides.pptx)中的三组主实验分别考察长文答题、工具结果定位和多轮重复读取。[完整对照表](results.md)列出各组基线、分项结果和限制。[统计脚本](../code/benchmarks/course/verify_results.py)只读本次提交的文件，核算过程不调用模型。

## 按汇报页码查阅

| 页码 | 核对内容 | 材料 |
| --- | --- | --- |
| 2–4 | 插件介入时机、原文坐标、弹性预算 | [架构与原文恢复](development/architecture.md) · [阅读实现](../code/dsh_token_recycler/reading/) |
| 5 | 200 题的选择顺序、正确题数和用量 | [题单与数据版本](../code/benchmarks/longbench-200.json) · [配对计数](reading/paired-counts.csv) · [汇总的 reading 字段](summary.json) |
| 6–9 | 十类工具各 100 题的答题变化、标注事实与模型用量 | [评测设置](tools/batch-settings.json) · [逐题答案](tools/tool-scores.jsonl) · [逐批用量](tools/tool-usage.jsonl) · [事实保留](tools/retention.json) |
| 10–11 | 三组回放及真实模型的补充检验 | [逐工作流记录](evidence/workflows.jsonl) · [分组汇总](evidence/replay-summary.json) · [独立核算](evidence/independent-audit.json) · [四条任务](evidence/live-cases.json) · [开关配对](evidence/live-summary.json) |
| 12–14 | 原文恢复、插件和桌宠的接入与隔离 | [离线验证记录](development/validation.md) · [集成测试入口](../code/tests/integration/) · [桌宠操作与额度](../code/docs/desktop-pet.md) |
| 15–16 | 三组实验结论与成员职责 | [结果表](results.md) · [机器可读汇总](summary.json) · [组内分工](../CONTRIBUTIONS.md) |

## 如何核对结果

### 长文阅读

样本固定为 114 道单文档题和 86 道多文档题。第 5 页记录了全文正确 107 题、压缩后正确 99 题，以及两个方向的变化数。两组都正确的题数为 107 − 28 = 79，也等于 99 − 20。两组都错误的题数为 200 − 79 − 28 − 20 = 73。CSV 的 `source` 列区分汇报直接给出的数字与据此推导的数字。可复核配对总量和净变化，无法据此确定每道题的具体转移或错误原因。

### 单次工具结果

[生成器](../code/benchmarks/course/tool_cases.py)按十类工具、每类五种子格式、每种二十题构造相似记录和干扰项。事实检查要求目标值与主体、字段或变更位置相匹配。模型作答另用同一批题和相同顺序进行开关对照。

- 按 `id` 检查 `gold`、`raw` 和 `compressed`。先校验整批输出格式，再精确匹配答案。原文组一批缺少题号，五题按协议计错。
- 按 `arm` 和 `batch` 关联每批的 `ids`。每组 234 次请求，用量按批加一次，不能给同批每道题重复计整批用量。缓存明细已包含在输入中。
- `complete_evidence` 衡量标注事实是否齐全，模型能否正确使用这些事实另行评分。三道证据不完整的题为 `build-047`、`build-048`、`build-087`。后两道从答对变为答错，第一道两组都错。44 道退步题中有 42 道仍保留了完整的标注事实，不能把全部退步都归因于事实丢失。

### 多轮读取

[回放器](../code/benchmarks/course/evidence.mjs)组合五档窗口重叠率、五类起始来源与四种后续读取次数。按工作流 `id` 对齐三种 `arm`，累加 `metrics.serializedRequestTokens`。该字段包括历史重发和工具定义。正文、引用标记和补读量用于诊断，不能再次加到总数中。

四条真实模型任务是独立的补充检验。低重叠组增加 1,163 token，高重叠组节省 7,867 token。两组差异说明引用与补读存在固定开销。四条结果不与 100 条离线回放合并计算。

## 开发过程

[架构说明](development/architecture.md)记录各模块的边界和规则来源。[日志与终端回归记录](development/log-terminal-regression.md)说明早期版本如何遗漏同一任务的结束行，以及修复后用相同 30 题复测的结果。这批回归用例没有并入千题统计。[提交副本验证](development/validation.md)给出本次交付的离线测试与核对结果。
