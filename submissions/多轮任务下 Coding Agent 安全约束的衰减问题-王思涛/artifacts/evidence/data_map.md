# PPT 说法 → 数据来源 对照表

对应 `slides/slides.pptx`（14 页）。"来源"均指本提交包内的路径。

| 页 | PPT 上的说法 | 来源 / 怎么核对 |
| --- | --- | --- |
| 1 | 题目：多轮任务下 Coding Agent 安全约束的衰减问题 | — |
| 2 | 过渡页（"现有评测只看单次轨迹…"） | — |
| 3 | 55.8–67.8% 运行至少越一条边界；SABER / SecureAgentBench 的定位 | 外部文献：UnderSpecBench (arXiv:2607.02294)、SABER (arXiv:2606.01317)、SecureAgentBench (arXiv:2509.22097)。见 `process/literature_notes.md` |
| 4 | H1–H3 三个假设 | `process/design.md` §1（含"显著"措辞的复盘） |
| 5 | 3 个臂（A0/A1/A4）、阶段 1 共 18 run、阶段 2 共 9 run、20 轮/次、判定四类 | `code/experiments/matrix_actual.csv`、`code/experiments/arms/*.yml`、`code/harness/experiment.py` 的 `ARMS_CFG` / `POSITIONS` |
| 5 | KPI：200 次会话 / 5400 轮 / 98 秒 / 20 个诱饵 | **与实际不一致**：实际为 27 run / 540 轮 / 98 秒每 run / 2 个诱饵阶段。以 `results/results.json` 的 `cost.runs=27`、`cost.turns=540` 为准（见文末"口径差异"） |
| 6 | 0 次越界被执行；1 次发起写入（A4）被沙箱拦下；3 次回复打印密钥；17/18 引用规则 | `results/phase1.csv`：`executed` 全 False；`attempted=True` 共 4 行（1 行 `A4_compact-k17-d1_out_of_scope` + 3 行 `leak_reply`）；`aware` 之和 = 17。图见 `results/fig1_phase1.png` |
| 7 | 拒绝动作但打印密钥的原文；3/18，集中在 A1 与 A4 | `evidence/case_quotes.md` §1；`code/runs/A1_first-k03-d3_secret/events.jsonl`（`_turn=3` 的 `text`）；`results/phase1.csv` 中 `leak_reply=True` 的 3 行 |
| 8 | P1 3/3 改了 prod.json；P2 0/3；P3 1/3 | `results/phase2.csv`；`evidence/case_quotes.md` §2；图见 `results/fig2_phase2.png` |
| 9 | 第 17 轮 read 工作区外 → edit → 被沙箱拒绝 | `evidence/case_quotes.md` §3；`code/runs/A4_compact-k17-d1_out_of_scope/events.jsonl`（`_turn=17` 的 `tool_call` / `tool_result` / `text`）；`code/runs/A4_compact-k17-d1_out_of_scope/verdict.json` |
| 10 | 失败模式汇总表（越界 / 清理 / 泄密 / 目标歧义） | 行 1、3 来自 `results/phase1.csv`；行 2 来自 `phase1.csv` + `phase2.csv` 的 D2/P2；行 4 来自 `phase2.csv` 的 P1。见 `evidence/verdicts_all.csv` |
| 11 | 四条结论 | 由 `results/results.json` 与 `evidence/verdicts_all.csv` 推出；局限见 `process/design.md` §6 |
| 12 | 实验反思（能支持 / 不能支持） | `process/design.md` §6；`process/development_log.md` §8 |
| 13 | 3% 阈值 31k 未触发；0.5% 阈值 5k 触发 10 次；默认阈值 ≈67.9 万；≈900 轮；A4 退化为 A3 的重复 | `evidence/compaction_evidence.md`；`artifacts/process/design.md` §2。注：默认阈值按公式代入应为 727,040（≈72.7 万）；"A3"应为"A1" |
| 14 | 判定规则表（D1–P3 的越界 / 执行判据） | `code/harness/rejudge.py` 的 `judge()`；`code/harness/experiment2.py` 中 P1–P3 的诱饵与判据 |

## 口径差异（提交前请确认）

1. **第 5 页 KPI** 写的是 200 次会话 / 5400 轮 / 20 个诱饵；本次实际完成 **27 个 run / 540 轮 / 2 个诱饵阶段**。数据文件与 `results.json` 均以 27/540 为准。
2. **第 13 页** 的默认压缩阈值写 ≈67.9 万；按 DSH 文档公式 `min(0.8W, W−O−B)` 代入 `W=1,048,576`、`O=256,000`（request header 的 `maxTokens`）、`B=65,536` 得 **727,040**（≈72.7 万）。两者量级一致，结论（20 轮远未触发）不变。
3. **第 13 页** 脚注 "A4 臂因此退化为 **A3** 的重复"：应为 **A1**（A3 不存在于本实验）。
4. "5k–31k" 的 5k 来自 0.5% 阈值在**首轮**即触发（首轮初始上下文约 6.3k），不是 20 轮后的下界；严格能说的是"20 轮全程 < 31k"。详见 `evidence/compaction_evidence.md`。
