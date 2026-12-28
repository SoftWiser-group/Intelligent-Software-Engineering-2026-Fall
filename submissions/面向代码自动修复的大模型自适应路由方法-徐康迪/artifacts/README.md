# 开发过程记录与实验结果核对索引（`artifacts/`）

本目录汇总了无需重新运行代码即可直接核对汇报 PPT（[`../slides/slides.pptx`](../slides/slides.pptx)，共 11 页）全部实验结论、图表、开发计划与自动化测试记录的材料。

> **去重说明**：根据课程仓库“同一文件只交一份；如果程序还需要读取这份结果文件，请保留它在 `code/` 中的原有路径”的规范，`acr_service` 对齐测试与离线脚本直接读取的 5 份结果文件保留在 [`../code/results/`](../code/results/) 原路径下，并在下方表格中直接给出相对链接。

---

## 一、汇报 PPT 逐页数据核对表

| PPT 页码与章节 | 汇报中的核心数据与图表 | 对应核对文件 |
| --- | --- | --- |
| **第 2 页** · 研究背景与问题引出 | Hard-148 无测试全量自审净收益仅 `+1` 题（`30.4% → 31.1%`），单测反馈单轮修复 `+10.8 pp`（`30.4% → 41.2%`），多轮修复达 `60.1%`，全程强模型 >65% 调用消耗于无解死题 | [`historical_ablations/rq1_summary.csv`](historical_ablations/rq1_summary.csv)<br>[`historical_ablations/master_vs_never_review.csv`](historical_ablations/master_vs_never_review.csv)<br>[`historical_ablations/b2_rq1_overall_vs_static.csv`](historical_ablations/b2_rq1_overall_vs_static.csv)<br>[`historical_ablations/b2_rq1_pass_comparison.png`](historical_ablations/b2_rq1_pass_comparison.png) |
| **第 3 页** · 整体方案概览 | Holdout-200 第 0 轮 Qwen 初稿通过 `51.5% (103/200)`，第 1 轮试修累计解决 `61.0% (122/200)`；第 2 轮起双阈值门控（`p ≥ 0.40` 升级、`0.3167 ≤ p < 0.40` 续修、`p < 0.3167` 早停） | [`course_router/summary.csv`](course_router/summary.csv)<br>[`course_router/frozen_router_params.json`](course_router/frozen_router_params.json) |
| **第 4 页** · 路由机制详解（一） | 传统失败预测目标双失败拦截率仅 `2.5%`，预算感知边际收益目标双失败拦截率跃升约 11 倍、Holdout-200 通过率达 `78.0% (156/200)`；Hard-148 剔除 `24/76` 个晚期不可达伪正例 | [`historical_ablations/weak_start_table7_vs_legacy.csv`](historical_ablations/weak_start_table7_vs_legacy.csv)<br>[`historical_ablations/fig3_table7_regret_and_dualfail.png`](historical_ablations/fig3_table7_regret_and_dualfail.png)<br>[`../code/results/course_router/corrected_steps_hard148.csv`](../code/results/course_router/corrected_steps_hard148.csv) |
| **第 5 页** · 路由机制详解（二） | 17 维零 Token 特征（10 维单测报错 + 7 维跨轮进展）与冻结 L2 逻辑回归特征权重（`round_idx` 权重从 `+0.093` 翻转为 `-0.295`） | [`course_router/frozen_router_params.json`](course_router/frozen_router_params.json)<br>[`historical_ablations/fig4_features_arch_and_online_drift.png`](historical_ablations/fig4_features_arch_and_online_drift.png) |
| **第 6 页** · 路由机制详解（三） | Holdout-200 真实 API 跨模型交接消融：全程大模型 `151/200 (75.5%, $5.93/1k, 19.53s)` vs 直接交接无回滚 `149/200 (74.5%, $3.23/1k)` vs 无进展回滚 `152/200 (76.0%, $3.20/1k, 省 46.0%, 14.24s)` | [`historical_ablations/weak_start_clean_handoff_ablation.csv`](historical_ablations/weak_start_clean_handoff_ablation.csv)<br>[`historical_ablations/weak_start_live_vs_offline.csv`](historical_ablations/weak_start_live_vs_offline.csv)<br>[`historical_ablations/fig_e2e_3_live_vs_full_strong.png`](historical_ablations/fig_e2e_3_live_vs_full_strong.png) |
| **第 7–8 页** · 核心实验结果与逐轮/成本拆解 | Holdout-200 修正版级联通过 `156/200 (78.0%)`、总成本 `$3.51/1k`（省 `40.7%`）、超 500 种子同预算随机均值 `75.54%` 达 `+2.46 pp`、强模型调用 `155` 次 vs 全程大模型 `480` 次（`-67.7%`） | [`course_router/summary.csv`](course_router/summary.csv)<br>[`course_router/findings.md`](course_router/findings.md)<br>[`course_router/random_routing_seeds.csv`](course_router/random_routing_seeds.csv)<br>[`../code/results/course_router/decisions.csv`](../code/results/course_router/decisions.csv)<br>[`historical_ablations/fig_e2e_1_pass_curves_vs_full_strong.png`](historical_ablations/fig_e2e_1_pass_curves_vs_full_strong.png)<br>[`historical_ablations/fig_e2e_2_total_cost_pareto_vs_full_strong.png`](historical_ablations/fig_e2e_2_total_cost_pareto_vs_full_strong.png) |
| **第 9 页** · 初稿失败分层表现与预算约束作用 | 四组固定口径（初稿通过 `103`、未跑单测 `5`、轻度 `45`、重度 `47`）；轻度组首轮弱修解决 `15` 题、最终 `29/45 (64.4%)`；重度组净救回 4 题（`19/47 → 23/47`，0 倒退）；案例 `BigCodeBench/494`（R2 打分 `0.377 → 0.427` 触发升级一次通过）与 `BigCodeBench/1067` | [`course_router/by_difficulty.csv`](course_router/by_difficulty.csv)<br>[`course_router/difficulty.png`](course_router/difficulty.png)<br>[`course_router/findings.md`](course_router/findings.md)<br>[`test_and_demo_logs/demo_bcb494_output.txt`](test_and_demo_logs/demo_bcb494_output.txt) |
| **第 10 页** · 原型系统封装与档位切换 | `acr_service` 托管修复与纯路由接口、4 档预设策略（`economy` / `balanced` / `quality` / `custom`）、23 项自动化测试 100% 通过及 `< 1e-6` 回放对齐校验 | [`../code/acr_service/README.md`](../code/acr_service/README.md)<br>[`../code/acr_service/config/presets.yaml`](../code/acr_service/config/presets.yaml)<br>[`test_and_demo_logs/pytest_23_passed.txt`](test_and_demo_logs/pytest_23_passed.txt) |
| **第 11 页** · 客观局限与未来工作 | 离线独立强轨迹近似说明；LiveCodeBench-200 跨基准超时错误占比上升（`2.8% → 32.5%`）与特征尺度迁移实验 | [`course_router/lcb200_medium_hard_check.csv`](course_router/lcb200_medium_hard_check.csv)<br>[`../code/results/livecodebench/lcb200_weak_start_vs_full_strong_summary.csv`](../code/results/livecodebench/lcb200_weak_start_vs_full_strong_summary.csv)<br>[`historical_ablations/lcb200_scale_invariant_ablation.csv`](historical_ablations/lcb200_scale_invariant_ablation.csv)<br>[`historical_ablations/fig_lcb_2_pareto_vs_full_strong.png`](historical_ablations/fig_lcb_2_pareto_vs_full_strong.png) |

---

## 二、目录结构说明

- [`agent_work_plan.md`](agent_work_plan.md)：Agent 离线诊断与预算感知双头对照实验设计及验收规约文档。
- [`course_router/`](course_router/)：核心课程路由实验交付物（含中文总结报告 [`findings.md`](course_router/findings.md)、Holdout-200 主表 [`summary.csv`](course_router/summary.csv)、初稿分层表 [`by_difficulty.csv`](course_router/by_difficulty.csv)、分层对比图 [`difficulty.png`](course_router/difficulty.png)、冻结模型权重与交叉验证清单 [`frozen_router_params.json`](course_router/frozen_router_params.json)、500 种子随机路由分布 [`random_routing_seeds.csv`](course_router/random_routing_seeds.csv) 及相邻预算比例扫描 [`adjacent_random_sweep.csv`](course_router/adjacent_random_sweep.csv)）。
- [`historical_ablations/`](historical_ablations/)：前期各阶段实证消融汇总表、帕累托前沿图表与跨模型修复案例分析 [`case_studies.md`](historical_ablations/case_studies.md)。
- [`test_and_demo_logs/`](test_and_demo_logs/)：在提交包 `code/` 目录下独立实跑生成的 23 项 `pytest` 自动化验收日志与 `BigCodeBench/494` 真实沙箱回滚升级演示输出。
