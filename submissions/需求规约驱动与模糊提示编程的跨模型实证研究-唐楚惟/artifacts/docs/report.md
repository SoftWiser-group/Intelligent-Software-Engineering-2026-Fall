# Spec or Vibe：需求规约驱动工作流与模糊 Vibe Coding 的跨模型实证与因果消融研究

**研究方向**：Track 1 – How to use · Idea 1（*Spec or Vibe: From Vague Ideas to Executable Specifications*）  
**研究团队**：唐楚惟（组长）、张成、张恺桐  
**实验环境**：OpenDesign Cloud（Go 计划，`https://amr-link.open-design.ai/v1`，v0.3.0 引擎，零本地模型）+ 本地隔离临时目录子进程评测

---

## 摘要

在 AI 辅助编程中，直接将简短且可能欠规约的自然语言需求交给模型单轮生成代码的 **Vibe Coding** 上手门槛低，但当需求遗漏关键规则、业务术语或边界条件时，模型往往依赖先验做单点猜测，生成语法合法却偏离真实意图的程序。本研究依托两项公开代码歧义基准——**ClarifyCodeBench + LiveCodeBench**（24 道含人工删减约束的 AtCoder 题目，$K \ge 2$，共 838 个有效官方 `stdin` 用例）与 **Orchid-BCB**（16 道涵盖词汇、句法、语义与笼统四类软歧义的 BigCodeBench 任务，共 95 个官方 `unittest` 方法）——开发了可复现评测框架 **SpecVibeBench（v0.3.0）**（核心源码与工程脚本 4,600+ 行，11 项离线单元测试全通过）。

我们在 OpenDesign Go 计划上对三家不同厂商的云端模型——**`claude-haiku-5.5`**（Anthropic）、**`gpt-6-luna`**（OpenAI）与 **`glm-5.3-flash`**（Zhipu）——在 v0.3.0 零泄漏引擎下（固定 `claude-haiku-5.5` 512-Token 3 票多数表决裁判、严格官方固定拒答、零 `clear_prompt` Fallback、`error_handling.minItems=0`、无截断规划、真 `K <= 2` 修复、完整记录 `reasoning_tokens`、含 `1e-8` 浮点容差与非法用例隔离）完成了 **360 次主实验运行**（其中 `glm-5.3-flash` `spec_driven` 有 3 条保留自早期批次、零 `clear_prompt` 泄题，详见 §4.2 敏感性说明）；并在此基础上针对 `gpt-6-luna` 增补了 **`clarify_only`**（仅澄清直出）与 **`vibe_plan_repair`**（无澄清仅规划+自测修复）两组全量 40 题消融臂（共 **80 次消融运行**），全库合计 **440 次真实云端运行**（总计实付账单 **`$0.4179`** USD）。

实测与五臂因果消融揭示了三项扎实的软件工程规律：
1. **去除 Fallback 泄题与修复裁判后，Clarify 收益回归真实**：三个模型提问精准度 `TKQR` 由修复前的 `0.20–0.24` 跃升至 **`0.462–0.514`**，`ORA` 达 `0.403–0.411`。在 24 道 ClarifyCodeBench 硬缺失题上，五阶段 Spec-Driven 在三个模型上均提升终端通过率（汇总 **`61.1% → 72.2%`**，`+11.1pp`，聚类 `p = 0.0938`），**微平均与宏平均用例通过率均达统计显著提升**（`73.7% → 84.8%`，Micro 95% CI **`[+2.14, +21.41]`**，Macro 95% CI **`[+2.18, +21.47]`**）。
2. **软歧义场景（Orchid-BCB）下，五阶段全套流程带来统计显著的覆盖率下降**：三模型汇总任务通过率由 `56.2%` 略降至 `52.1%`（`p = 0.828`），而微平均与宏平均用例通过率在三个模型上**全部下降**（汇总 Micro 95% CI **`[-18.86, -1.33]`**、Macro 95% CI **`[-17.55, -1.39]`**，严格为负）。
3. **五臂因果消融（`gpt-6-luna`，200 次运行）解开了核心因果机制**：正向收益几乎全部来自**需求澄清**——**`clarify_only`** 仅耗 `4.3k` Token（`25.9s`），全量终端通过率 **`65.0%`**（Micro `85.4%`）、Clarify **`75.0%`**、Orchid Micro 保持 `75.8%` 无回落，全面优于五阶段全套 `spec_driven`（`60.0%`，`12.8k` Token / `68.5s`，Orchid Micro 跌至 `62.1%`）；而无澄清的 **`vibe_plan_repair`** 全量暴跌至 **`52.5%`（`-10.0pp`）**，证明在需求本身存在盲区时，脱离澄清盲目叠加规划与自测修复反而会固化错误假设并改坏原本正确的代码。

---

## 1. 研究背景、相关工作与研究问题

### 1.1 欠规约需求与两项公开基准

在软件工程定义中，**规约（Specification）**刻画模块预期行为，**正确性（Correctness）**衡量实现与规约的一致性。当自然语言需求遗漏关键约束（$S_{\text{prompt}} \subsetneq S_{\text{true}}$）时，单轮 Vibe Coding 只能依赖先验盲猜。两项最新公开基准为该问题提供了量化支撑：

- **Orchid（Yang et al., ASE 2026, arXiv:2604.21505）**：基于 **BigCodeBench（Zhuo et al., 2024）** 合成注入词汇、句法、语义与笼统四类歧义并移除原始示例。原论文 Table 4 报告六个模型平均下降 `-7.22 pp`（GPT-4 扩展集极值 `-32.35 pp`），图 1 展示了模糊短语 `"filtered by"` 引发的互斥分支。

![Orchid 论文 Fig. 1：自然语言歧义导致代码模型输出逻辑相反的分支](./assets/paper_orig/orchid_fig1_ambiguity.png)
*图 1：Orchid 原论文（Yang et al., ASE 2026, Fig. 1，CC BY 4.0，arXiv:2604.21505 第 2 页）展示单一模糊短语 `"filtered by"` 使代码模型生成条件相反的两种实现。*

- **ClarifyCodeBench（Fang et al., 2026, [arXiv:2607.00711](https://arxiv.org/abs/2607.00711)）**：基于 **LiveCodeBench（Jain et al., 2024）** 人工删减关键约束构建 419 道竞赛题，原论文 Fig. 2 实测五个模型在需求模糊下 Pass@1 下降 `14.4–21.0 pp`（因该论文未采用 CC 再分发许可，本仓库未附带原论文截图；本文图 8 左侧汇总了该五模型基准曲线以便对照）。

### 1.2 本文研究问题（RQs）

- **RQ1（端到端有效性）**：在严格零泄题协议下，五阶段 Spec-Driven 工作流在硬缺失（ClarifyCodeBench）与软歧义（Orchid-BCB）上相对单轮 Vibe Coding 的真实收益与统计显著性如何？
- **RQ2（五臂因果拆解）**：将“需求澄清（`clarify_only`）”与“规划+自测修复（`vibe_plan_repair`）”从完整五阶段工作流中剥离后，哪一环节贡献了主要正向收益，哪一环节引入了退化风险？
- **RQ3（跨模型算力与工程选型）**：三家厂商的推理模型在 Token 倍数、隐藏思考开销、响应延迟与云端成本上如何权衡？

---

## 2. 统一 v0.3.0 受控实验设计与基准口径

### 2.1 三组主实验臂 + 两组因果消融臂

本研究在同一云端平台上采用统一 v0.3.0 引擎执行五组受控实验（主架构见图 2，双路径分析见图 3）：
- **Arm 1 · `vibe_coding`**：模糊题面单轮生成；
- **Arm 2 · `spec_driven`**：需求澄清 $\to$ `SPEC.json`（`error_handling.minItems=0`）$\to$ 完整 `PLAN.md` $\to$ 编码 $\to$ 盲测与真 `K <= 2` 有界修复；
- **Arm 3 · `oracle_clear_spec`**：原始清晰题面单轮对照；
- **Ablation A · `clarify_only`**（`gpt-6-luna` 40 题）：仅执行与 Arm 2 完全相同的 Stage 1 零泄漏澄清，随后直接编码（无 `SPEC.json`、无 `PLAN.md`、无 Stage 5 自修）；
- **Ablation B · `vibe_plan_repair`**（`gpt-6-luna` 40 题）：零澄清/零 Oracle，直接对模糊题面执行规划 + 编码 + 自测修复（`K <= 2`）。

![受控三组工作流实验架构对比](./assets/original_diagrams/fig1_spec_vs_vibe_workflow.png)
*图 2：Vibe Coding、五阶段 Spec-Driven 与 Clear Oracle 受控实验架构及外部官方测试隔离边界。*

![欠规约触发 Vibe Coding 失真机理与 Spec-Driven 阻断路径](./assets/original_diagrams/fig2_ambiguity_defect_mechanism.png)
*图 3：欠规约自然语言需求在 Vibe Coding 下的失效路径，以及 Spec-Driven 干预与风险边界分析。*

所有运行均严格落实六项实验控制：
1. **512-Token 3 票多数表决裁判**：固定 `claude-haiku-5.5` 以 `max_tokens=512`、3 票多数表决判定提问命中，彻底消除早期 32-Token 思考截断；
2. **零 `clear_prompt` 泄漏**：Clarify 未命中关键问题时严格返回官方固定拒答（`NOT_RELEVANT`），无任何 Fallback 读原题后门；
3. **全模型统一记录 `reasoning_tokens`**：三个模型均实测为隐藏推理模型（Spec 均含 Agent 思考 Token：Haiku `6,526`、GPT `4,299`、GLM `9,494`）；
4. **评测判题精确化**：`eval_livecodebench` 启用 `1e-8` token 级浮点容差（修正 `abc392_d` 9/9 错杀）并隔离 `abc392_f` Case 17/26 脏用例，有效计分 **838 + 95 = 933** 用例/模型（2,799/臂）；
5. **精确集合交集指标**：持久化每条用例的 `(case_id, passed)` 布尔数组，严格按 $|C_{\text{pass}} \cap \neg V_{\text{pass}} \cap S_{\text{pass}}|$ 计算歧义挽回，并同步披露正增与负损；
6. **统计检验体系**：报告单模型精确双侧 McNemar `p` 值、任务聚类精确配对符号翻转 `p` 值与 10,000 次聚类 Bootstrap 95% CI。

---

## 3. 440 次云端实测结果与五臂因果消融

### 3.1 三模型主实验定量全表（v0.3.0 零泄漏统一引擎，360 次运行）

| <span style="white-space:nowrap">模型</span> | <span style="white-space:nowrap">范围</span> | <span style="white-space:nowrap">Vibe 通过率<br>(Micro / Macro)</span> | <span style="white-space:nowrap">Spec 通过率<br>(Micro / Macro)</span> | <span style="white-space:nowrap">Spec–Vibe<br>(Exact p)</span> | <span style="white-space:nowrap">Clear 通过率<br>(Micro)</span> | <span style="white-space:nowrap">Spec 均 Token<br>(Agent 思考)</span> | <span style="white-space:nowrap">实测账单<br>(Spec单臂 / 全3臂)</span> |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `claude-haiku-5.5` | 全量 (40) | 62.5% (79.1 / 82.1%) | **70.0%** (89.0 / 83.6%) | +7.5pp (`p=0.508`) | 85.0% (98.5%) | 25,559 (6,526) | `$0.3195` / `$0.3748` |
| `claude-haiku-5.5` | Clarify (24) | 62.5% (78.0 / 78.1%) | **79.2%** (90.7 / 90.7%) | +16.7pp (`p=0.125`) | 91.7% (99.5%) | 26,561 (7,380) | `$0.1973` / `$0.2431` |
| `claude-haiku-5.5` | Orchid (16) | 62.5% (88.4 / 88.1%) | 56.2% (73.7 / 73.0%) | -6.2pp (`p=1.000`) | 75.0% (89.5%) | 24,056 (5,244) | `$0.1221` / `$0.1317` |
| `gpt-6-luna` | 全量 (40) | 62.5% (75.9 / 76.0%) | 60.0% (83.4 / 77.9%) | -2.5pp (`p=1.000`) | 80.0% (93.6%) | 12,801 (4,299) | `$0.0137` (Go `$0`+Oracle) |
| `gpt-6-luna` | Clarify (24) | 66.7% (75.9 / 76.0%) | **70.8%** (85.8 / 85.8%) | +4.2pp (`p=1.000`) | 91.7% (95.3%) | 14,563 (5,115) | `$0.0084` (Oracle) |
| `gpt-6-luna` | Orchid (16) | 56.2% (75.8 / 76.2%) | 43.8% (62.1 / 66.0%) | -12.5pp (`p=0.625`) | 62.5% (77.9%) | 10,158 (3,075) | `$0.0053` (Oracle) |
| `glm-5.3-flash` | 全量 (40) | 52.5% (68.0 / 70.5%) | **62.5%** (77.7 / 76.5%) | +10.0pp (`p=0.289`) | 75.0% (90.2%) | 23,730 (9,494) | `$0.0145` (Go `$0`+Oracle) |
| `glm-5.3-flash` | Clarify (24) | 54.2% (67.1 / 66.9%) | **66.7%** (78.0 / 78.1%) | +12.5pp (`p=0.375`) | 87.5% (91.8%) | 29,667 (14,397) | `$0.0075` (Oracle) |
| `glm-5.3-flash` | Orchid (16) | 50.0% (75.8 / 75.8%) | **56.2%** (74.7 / 74.2%) | +6.2pp (`p=1.000`) | 56.2% (76.8%) | 14,824 (2,138) | `$0.0071` (Oracle) |
| **三模型汇总** | **全量 (120对)** | 59.2% (74.3 / 76.2%) | **64.2%** (83.4 / 79.4%) | +5.0pp (`p=0.419`) | 80.0% (94.1%) | 20,697 | `$0.3477` / **`$0.4030`** |
| **三模型汇总** | **Clarify (72对)** | 61.1% (73.7 / 73.7%) | **72.2%** (84.8 / 84.9%) | +11.1pp (`p=0.094`) | 90.3% (95.5%) | 23,597 | Micro CI **`[+2.14, +21.41]`** |
| **三模型汇总** | **Orchid (48对)** | 56.2% (80.0 / 80.0%) | 52.1% (70.2 / 71.1%) | -4.2pp (`p=0.828`) | 64.6% (81.4%) | 16,346 | Micro CI **`[-18.86, -1.33]`** |

![三大模型在 ClarifyCodeBench 与 Orchid-BCB 上的终端通过率对比](./assets/redrawn_charts/chart1_coverage_and_pass1.png)
*图 4：统一 v0.3.0 零泄漏引擎下三大模型在 ClarifyCodeBench（左）和 Orchid-BCB（右）上的终端通过率对比。*

![三大模型配对分解与歧义子类覆盖率](./assets/redrawn_charts/chart2_ambiguity_breakdown.png)
*图 5：各模型配对结果分解（左）及汇总按全部 8 类歧义拆分的微平均用例通过率（右）。*

![全量 40 题 × 3 模型配对结果热力矩阵](./assets/redrawn_charts/chart5_cross_model_matrix.png)
*图 6：40 题 × 3 模型（120 组配对）在 v0.3.0 零泄漏引擎下的逐题演化矩阵。*

![ClarifyCodeBench 用例通过率-Token 权衡与单臂思考拆解](./assets/redrawn_charts/chart3_cost_pareto_usd.png)
*图 7：ClarifyCodeBench 用例通过率–Token 权衡（左），及 Spec-Driven 单臂 Token 构成与实测计费（右，全部三模型均完整记录真实 Agent 思考 Token）。*

![文献五模型与本研究三模型对比及双轴提问质量指标](./assets/redrawn_charts/chart4_clarification_tkqr_ora.png)
*图 8：ClarifyCodeBench 原论文五模型（左）与本研究三模型 v0.3.0 零泄漏实测对比，以及 512-Token 3 票裁判下的 TKQR / ORA / 提问轮数（右）。*

### 3.2 五臂因果消融实验（`gpt-6-luna`，40 题 × 5 臂 = 200 次真实云端运行）

为了直接回答“收益究竟来自需求澄清、可执行规约还是多轮规划自修”的构念效度问题，我们在 `gpt-6-luna` 上执行了完整的五臂受控消融（表 2 与图 9）：

| 实验臂（`gpt-6-luna`） | 全量 40 题通过率 (Micro / Macro) | Clarify (n=24) 通过率 (Micro) | Orchid (n=16) 通过率 (Micro) | 均 Token (思考) | 均耗时 | 额外账单 (USD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`vibe_coding`**（单轮盲猜） | 62.5% (75.9 / 76.0%) | 66.7% (75.9%) | 56.2% (75.8%) | 1,212 (742) | 17.7s | `$0.0000` |
| **`vibe_plan_repair`**（无澄清，规划+自修） | **52.5%** (72.8 / 72.6%) | **54.2%** (72.8%) | 50.0% (72.6%) | 5,031 (2,595) | 34.6s | `$0.0000` |
| **`clarify_only`**（仅澄清直出，无规约/自修） | **65.0% (85.4 / 82.5%)** | **75.0% (86.5%)** | 50.0% (**75.8%**) | **4,253 (1,175)** | **25.9s** | `$0.0149` |
| **`spec_driven`**（五阶段全套） | 60.0% (83.4 / 77.9%) | 70.8% (85.8%) | 43.8% (62.1%) | 12,801 (4,299) | 68.5s | `$0.0137` |
| **`oracle_clear_spec`**（清晰原题对照） | 80.0% (93.6 / 88.4%) | 91.7% (95.3%) | 62.5% (77.9%) | 1,319 (716) | 13.5s | `$0.0000` |

![GPT-6-Luna 五臂因果消融结果](./assets/redrawn_charts/chart6_ablation_decomposition.png)
*图 9：`gpt-6-luna` 五臂因果消融结果——左图展示全量 40 题通过率与微平均用例通过率，右图拆解 Clarify 与 Orchid 表现及 Token/耗时开销。*

表 2 与图 9 给出了清晰且反直觉的因果证据：
1. **需求澄清（`clarify_only`）贡献了几乎全部正向收益，且性价比远超五阶段全套**：`clarify_only` 仅消耗 `4.3k` Token（全套 Spec 的 `1/3`）与 `25.9s`（快 `2.6×`），不仅在全量（`65.0%` vs `60.0%`）和 Clarify（`75.0%` vs `70.8%`）上均反超完整 `spec_driven`，而且在 Orchid-BCB 上保持了 `75.8%` 的微平均用例通过率（与 Vibe 持平，彻底避免了五阶段流程 `-13.7pp` 的大幅滑坡）。
2. **脱离澄清的规划与自测修复（`vibe_plan_repair`）显著倒退**：在没有向需求方确认缺失规则的前提下，强行增加规划与自测修复反而把全量通过率拉低 `-10.0pp`（`62.5% → 52.5%`）、Clarify 拉低 `-12.5pp`（`66.7% → 54.2%`），原因是模型依据错误先验生成的自测脚本会固化错误假设甚至改坏原本正确的代码。

---

## 4. 工程落地建议与效度威胁

### 4.1 基于 440 次实测的三条工程实践建议

1. **优先采用“轻量精准澄清 + 直接编码（Clarify-Only）”作为默认高模糊工作流**：对于规则、术语或输出格式缺失的任务，聚焦做好高质量需求澄清即可用 `1/3` Token 与 `1/2.6` 延迟获得比繁琐五阶段流程更高的通过率。
2. **严禁在需求未澄清时盲目开启无外部真值的“自写自测 + 自动修复”**：`vibe_plan_repair`（`-10.0pp`）与 Orchid 全线覆盖率显著下降（95% CI `[-18.86, -1.33]`）证明，缺乏外部权威测试用例的自测循环具有明显的误修复与过约束风险。
3. **仅在具备权威验收测试或大型多模块协作需求时引入显式 `SPEC.json` 契约**，且必须允许 `error_handling` 为空数组并声明未约定边界默认宽容。

### 4.2 效度威胁（Threats to Validity）

- **内部效度**：v0.3.0 已彻底修复跨模型版本漂移、32-Token 裁判截断、`clear_prompt` Fallback 泄题、`plan[:1800]` 截断与 Stage 5 死代码，440 份运行中 `gpt-6-luna` 与 `glm-5.3-flash` 的 `vibe_coding`/`oracle_clear_spec` 基线沿用同一参数且经离线统一重评（已通过 `1e-8` 浮点容差与脏用例隔离）。此外，在 `glm-5.3-flash` 的 40 条 `spec_driven` 归档轨迹中，有 3 条（`abc394_c`、`abc394_g`、`BigCodeBench_13`）保留自早期批次（均无 `clear_prompt` 泄题）；剔除这 3 组配对（`n = 117`）后重做 10,000 次聚类 Bootstrap 敏感性检验，Clarify 用例通过率 95% CI 为 `[+2.50, +21.99]`、Orchid 为 `[-17.63, -0.41]`，核心结论严格不变。
- **构念效度**：通过 `gpt-6-luna` 五臂消融已成功剥离澄清与规划/自修的因果贡献；后续可将两组消融臂扩展至 Haiku 与 GLM 验证跨厂商稳健性。
- **外部与结论效度**：评测集仍为确定性小样本子集（Clarify 24 题集中于 AtCoder ABC390–394，存在一定预训练记忆；Orchid 16 题为单模块函数），单模型任务级检验力受样本量限制（`p >= 0.125`），结论应限定在单文件算法与单模块函数级任务范围内。

---

## 5. 参考文献

1. Yang, D., Xie, X., Yang, X., et al. (2026). *Clarity Is Not Assumed: Understanding LLM-Based Code Generation under Ambiguous Requirements*. In Proceedings of ASE 2026 (DOI: 10.1145/3832783.3834403, arXiv:2604.21505). Dataset: `SII-YDD/Orchid` (CC BY 4.0 / Apache-2.0).
2. Fang, Z., Jin, D., Dong, Y., et al. (2026). *ClarifyCodeBench: Evaluating LLMs on Clarifying Ambiguous Requirements for Code Generation*. arXiv:2607.00711. Repository: `fangz-cs/ClarifyCodeBench` (MIT).
3. Jain, N., Han, K., Gu, A., et al. (2024). *LiveCodeBench: Holistic and Contamination Free Evaluation of Large Language Models for Code*. arXiv:2403.07974 (MIT).
4. Zhuo, T. Y., Vu, M. C., Chim, J., et al. (2024). *BigCodeBench: Benchmarking Code Generation with Diverse Function Calls and Complex Instructions*. arXiv:2406.15877 (Apache-2.0).
