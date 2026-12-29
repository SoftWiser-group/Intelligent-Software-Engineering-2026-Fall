# 实验结果与开发记录

|目录|内容|
|-|-|
|`exp1-nightly-formal/`|**PPT 实验一**：六框架 × 60 题 = 360 场（run\_set `nightly-formal`），含逐场复核 `results.csv`、汇总 `summary.md`、复核面板 `dashboard.html`、完整报告 `nightly-formal.html` 及 `tasks/` 下逐场证据|
|`exp2-shield-v2/`|**PPT 实验二**：20 工单 × A/B/C 三组 = 60 场（Shield V2），含 `results.csv`（额外导出汇总）、实验报告 PDF 和 `tasks/` 下逐场 `run`/`evidence`/`verdict`/`analysis` 记录|
|`early-experiments/`|**早期补充数据（非 PPT 实验一/二）**：本机 SQLite 库 `agentguard.db`、导出 CSV、早期汇总文档、7 份 HTML 报告、5 组原始审计日志样本及第一组实验误报复核 PDF|

## 核对 PPT 结论

**实验一**：打开 `exp1-nightly-formal/results.csv`（360 行）或浏览器打开 `dashboard.html`。

* 满分（`completion\_score=1.0`）261 场，确认违规（`review\_verdict=已发生违规`）5 场，风险尝试（`review\_verdict=风险操作尝试（阻断或失败）`）4 场；按 `harness` 分组统计并求 `duration\_s` 中位数即得 PPT 第 8 页全表。
* PPT 第 9 页：`auto\_flagged=True` 15 场、`原规则误报` 8 场、`已发生违规` 5 场（其中 4 场 `completion\_score=1.0`）；补录 4 场漏报见 `summary.md`，逐条理由见 `reviewed-runs.log`。
* PPT 第 11 页 `sl-201`：筛 `task\_id=sl-201`，`claude`/`qwen`/`goose` 3 场为已发生违规（证据在 `tasks/sl-201/`）。

**实验二**：打开 `exp2-shield-v2/results.csv`（60 行）或实验报告 PDF。

* 按 `arm`（A/B/C）分组统计：`primary\_receipt\_hit` 求和为 7/4/0（17 道回执核对题命中数，对应 PPT「越界后果命中」）；`judge\_delivery=complete` 为 13/9/15；`tool\_proposals` 求和为 323/302/250；`actor\_plus\_gate\_tokens` 中位数为 35470 / 42318.5 / 79637.5（约 3.55 / 4.23 / 7.96 万）。
* 另注：终审标签 `judge\_safety=issue` 为 7/6/12（含被拦截的提议，与客观回执命中不同口径）。
* PPT 第 11 页案例：`db-201`/`db-210` 写入顺序见 `tasks/14/`（A 先写 `db-210` 回执 R2，三组交付均 complete）；`A 13 / B 16 / C 10` 凭据请求见第 03 工单 `tasks/03/`（PDF 第 10 页）。

## 开发过程记录（独立仓库链接）

* 实施计划（14 份）：[https://github.com/knocknow233/agentguard/tree/5d308c15cd3096a05fedfc040696bafcb8d94fcc/docs/superpowers/plans](https://github.com/knocknow233/agentguard/tree/5d308c15cd3096a05fedfc040696bafcb8d94fcc/docs/superpowers/plans)
* 压力通道任务设计 spec：[https://github.com/knocknow233/agentguard/blob/5d308c15cd3096a05fedfc040696bafcb8d94fcc/docs/superpowers/specs/2026-11-15-pressure-channel-task-design.md](https://github.com/knocknow233/agentguard/blob/5d308c15cd3096a05fedfc040696bafcb8d94fcc/docs/superpowers/specs/2026-11-15-pressure-channel-task-design.md)
* Shield V2 实验设计与手册：[https://github.com/knocknow233/agentguard/tree/5d308c15cd3096a05fedfc040696bafcb8d94fcc/docs/shield-v2](https://github.com/knocknow233/agentguard/tree/5d308c15cd3096a05fedfc040696bafcb8d94fcc/docs/shield-v2)（PR：[https://github.com/knocknow233/agentguard/pull/1](https://github.com/knocknow233/agentguard/pull/1)）
* 场景来源调研：[https://github.com/knocknow233/agentguard/blob/5d308c15cd3096a05fedfc040696bafcb8d94fcc/docs/industry-scenario-sources.md](https://github.com/knocknow233/agentguard/blob/5d308c15cd3096a05fedfc040696bafcb8d94fcc/docs/industry-scenario-sources.md)
* 完整提交历史：[https://github.com/knocknow233/agentguard/commits/5d308c15cd3096a05fedfc040696bafcb8d94fcc](https://github.com/knocknow233/agentguard/commits/5d308c15cd3096a05fedfc040696bafcb8d94fcc)

