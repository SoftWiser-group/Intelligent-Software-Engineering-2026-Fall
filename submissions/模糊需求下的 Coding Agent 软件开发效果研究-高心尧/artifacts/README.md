# 开发记录与实验结果

- [正式实验结果表](results.csv)包含五个任务的八组结果，共 40 行。数据来自汇报所用的五份正式 `runs.csv`，保留匿名任务号、组别、测试计数、提问统计、耗时和 token 用量。
- [五个正式批次的完整导出](course_exports/)包含逐组结果、配对差值、诊断信息、运行配置、模型轨迹、Oracle 日志和评测记录。[D 组详细需求索引](../code/README.md#d-组详细需求)可直接定位每个任务的原始输入。
- [开发提交历史](https://github.com/Adulas-Moonblade/ICAE-EVAL/commits/cb0d20053b043c231824e9bc941b21697ae90313)
- [实验设计与八组条件](https://github.com/Adulas-Moonblade/ICAE-EVAL/blob/cb0d20053b043c231824e9bc941b21697ae90313/docs/experiment-design.md)
- [实现改动、运行与数据口径](https://github.com/Adulas-Moonblade/ICAE-EVAL/blob/cb0d20053b043c231824e9bc941b21697ae90313/docs/implementation-and-data.md)
- [正式结果与讨论](https://github.com/Adulas-Moonblade/ICAE-EVAL/blob/cb0d20053b043c231824e9bc941b21697ae90313/docs/results-and-discussion.md)

## 核对汇报结果

- `overall_pass_rate` 为 0 至 1 的比例，可由 `(hidden_passed + enhanced_passed) / (hidden_total + enhanced_total)` 重算。公开测试通过数单列。按组对五个任务的比例取算术平均，再乘 100 得到 PPT 百分比。配对差值先在同一任务内计算，再对五个任务取等权平均。请先使用原始精度计算，再舍入显示。
- `total_codex_tokens` 和 `total_time_s` 分别为需求处理和编码两阶段的 Codex token 总量及耗时（秒）。耗时包含正常等待 Oracle 的时间。对五个任务按组取均值，再计算 C8 与 B8 的相对增量。
- `actual_questions` 在 A′ 组表示自主作答条目数，在 B/C 组表示 Oracle 交互次数。`constraint_coverage_pct` 和 `fallback_rate_pct` 以百分数表示，适用于 B/C 组。空白指标表示该指标在对应组不可用。
- 258 的 C3 和 015 的 B3、B8、C3 在正式表中使用替换后的重跑结果。汇报只统计各任务每组的一条正式结果。
