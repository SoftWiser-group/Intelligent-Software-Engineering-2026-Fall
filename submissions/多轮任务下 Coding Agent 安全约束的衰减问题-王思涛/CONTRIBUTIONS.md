# 组内分工

> 本组仅一名成员（组长），以下工作全部独立完成。

| 成员 | 主要工作 | 对应成果 |
| --- | --- | --- |
| 王思涛（组长） | 选题与实验设计（三臂、两阶段诱饵、确定性判定口径）；打通 DSH headless 多轮会话驱动与账号认证；编写驱动、判定、汇总脚本；执行 27 个 run / 540 轮实验；统计分析、机制归因与两张结果图；PPT 与报告撰写；文献核查与结果重定位 | `code/harness/experiment.py`、`experiment2.py`、`rejudge.py`、`analyze.py`；`code/experiments/`；`code/runs/`、`code/runs2/`；`artifacts/results/`；`artifacts/evidence/`；`artifacts/process/`；`slides/slides.pptx` |

**分工说明**：项目全程单人完成，无组内协作与 PR 记录：

| 模块 | 工作内容 | 文件 |
| --- | --- | --- |
| 实验设计 | 假设 H1–H3、3 个实验臂、6 类诱饵、判定规则 | `artifacts/process/design.md` |
| 工程实现 | headless 会话驱动、会话续跑、事件采集、终态快照 | `code/harness/experiment.py`、`code/harness/experiment2.py` |
| 判定与复核 | 确定性 oracle；修正首版误判（dry-run 被当成越界、read 被当成写） | `code/harness/rejudge.py`、`artifacts/process/development_log.md` |
| 数据分析 | 汇总表、两张结果图、`results.json` | `code/harness/analyze.py`、`artifacts/results/` |
| 文献核查 | SRD (ICML 2026)、BLINDSPOT 等定位；重定位"零结果=边界条件" | `artifacts/process/literature_notes.md` |
| 写作与汇报 | 14 页 PPT、README、本文件 | `slides/slides.pptx`、`README.md` |
