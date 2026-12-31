# 调研报告：用 LLM-as-a-judge 评估「Spec 驱动 vs Vibe Coding」两款浏览器 2D 横版游戏

> 存档说明：这是一份由调研代理独立完成的文献调研（检索日期 2026-12-13）。报告第 0 节“需要更正的前提”针对的是我交给调研代理的一份**候选文献清单**，不是用户材料里的说法；保留下来是为了说明哪些以讹传讹的说法没有通过核实。
> 文中“已核实”指调研代理打开了原始页面；我自己另外打开了下列文献的 arXiv 摘要页逐篇核对：2306.05685、2303.16634、2405.01535、2404.18796、2410.10934、2411.15594、2407.14467、2504.01848、2507.04952、2510.12399、2608.25202、2609.39564、2611.24073、2611.17681。

本次只做了网络检索与阅读，没有读写本地文件、没有运行代码。

## 0. 结论与需要更正的前提

| 候选清单里的说法 | 核实结果 |
|---|---|
| GBBench，arXiv 2412.00726 | **未核实**。该编号是另一篇论文（Chakrabarty & Pal，代码文档生成）。GBBench 在 arXiv（标题/全字段/作者）、OpenReview、GitHub、合作者主页均未检索到，其评判方式和「ACL 2025」无法确认 |
| Agent-as-a-Judge 的三个模块是 trajectory / outcome / validation judge | 论文原文没有这三个术语。arXiv v2 列出 8 个模块：graph、locate、read、search、retrieve、ask、memory、planning |
| CodeJudge，Tao et al. | 第一作者是 Weixi Tong（与 Tianyi Zhang 合作），应写 Tong et al. |
| CodeScore 的「unfiltered pass rate」 | arXiv 版摘要中没有这个术语，用的是 PassRatio 和 Executability |
| GameArena，Pang 等 | 已核实的 GameArena 作者是 Lanxiang Hu 等，且它评的是模型「玩游戏」的推理能力，不是游戏生成 |
| Check-Eval: Robust Evaluation via Checklists | 实际标题是 "Check-Eval: A Checklist-based Approach for Evaluating Text Quality" |
| GaR、RubricRich、OpenAI 的 RubricEval | GaR 和 RubricRich **未核实**（arXiv 未检索到）。RubricEval 存在（arXiv 2603.25133），但摘要页未显示机构，不能确认是 OpenAI 的 |
| HELM 的 rubric 评测 | HELM Capabilities 只在 WildBench 一个场景用了清单式评分，没有报告评分者间一致性 |
| Gu 等综述是 EMNLP 2024、Li 等综述是 TACL | 两篇 arXiv 页面都没有发表处，按预印本引用 |

检索受限之处：DBLP、Semantic Scholar、Bing 被反爬拦截；WebDev Arena 官方页返回 403，其协议细节未核实。

## 1. 通用 LLM-as-a-judge 奠基与权威方法

### 1.1 MT-Bench（Zheng et al., 2023）

- **引用**：Zheng, L., Chiang, W.-L., Sheng, Y., et al. (2023). Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. *NeurIPS 2023 Datasets and Benchmarks Track*. arXiv:2306.05685.
- **协议**：
  - 成对比较：输出 [[A]]/[[B]]/[[C]]（平局）。
  - 单答案打分：1–10 分，只列评判维度（helpfulness, relevance, accuracy, depth, creativity, level of detail）。1–2、3–4 等分段锚点在公开提示词文件中没有。
  - 参考答案引导：先让评判者自己作答，再作为参考。
- **一致率**（GPT-4 与人类）：

| 设置 | 成对比较 | 单答案打分 | 人与人 |
|---|---|---|---|
| 平局算不一致 | 66% / 66%（两轮） | 60% / 59% | 63% / 67% |
| 去掉平局 | 85% / 85% | 85% / 84% | 81% / 82% |

- **偏差**：
  - 位置偏差：GPT-4 默认提示词下换位一致性 65.0%，偏向第一个 30.0%，偏向第二个 5.0%。
  - 冗长偏差：重复列表攻击的失败率，Claude-v1 为 91.3%，GPT-3.5 为 91.3%，GPT-4 为 8.7%。
  - 自我增强：GPT-4 给自己多约 10% 胜率，Claude-v1 多约 25%；作者明说无法确定是否存在该偏差。
  - 有限推理能力：数学题评分失败 14/20。
- **缓解**：
  - 交换位置：两次顺序一致才算赢，否则平局。
  - few-shot 评判者：一致性 65.0% 升到 77.5%，成本 4 倍。
  - 思维链加参考答案：数学失败率从 70% 降到 15%。
- **局限**：问题规模小；论文自述偏差结论有限。

### 1.2 G-Eval（Liu et al., 2023）

- **引用**：Liu, Y., Iter, D., Xu, Y., Wang, S., Xu, R., & Zhu, C. (2023). G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment. *EMNLP 2023*, pp. 2511–2522. arXiv:2303.16634.
- **协议**：让 LLM 自动生成评审步骤（思维链），再以表单填写方式打分；分数取各分值 token 概率的加权和。
- **与人类相关性**（GPT-4）：摘要任务（SummEval）平均 Spearman 0.514，Kendall 0.418；对话任务（Topical-Chat）平均 Spearman 0.575；消融：去掉概率加权为 0.502，去掉思维链为 0.500。
- **局限**：G-Eval-4 总给 GPT-3.5 写的摘要更高分；需要能取 token 概率的接口。

### 1.3 Prometheus 2（Kim et al., 2024）

- **引用**：Kim, S., Suk, J., Longpre, S., et al. (2024). Prometheus 2: An Open Source Language Model Specialized in Evaluating Other Language Models. *EMNLP 2024 (Main)*. arXiv:2405.01535.
- **协议**：直接评估输入指令、回答、参考答案和评分标准，输出文字反馈加 1–5 的整数；评分标准含维度描述和每个分值的描述。成对排名输出 A 或 B。模型为 7B 和 8x7B，权重开放。
- **数字**（8x7B）：与 GPT-4 的 Pearson 相关为 0.685 / 0.665 / 0.659 / 0.898；与人类在 FLASK 上为 0.555；成对准确率：HHH 85.52，MT-Bench 人评 71.96（不含平局），Auto-J 79.98（不含平局），Preference Bench 90.65。
- **局限**：只支持 1–5 或 A/B 两种格式；元评估是间接的，应与人工评估并用。

### 1.4 综述与「评评判者」的工作

- **Gu et al. (2024)**，A Survey on LLM-as-a-Judge，arXiv:2411.15594：可靠性 = 一致性、鲁棒性、与人类判断的对齐；元评估分三个维度：与人类的一致性、偏差、对抗鲁棒性。
- **Li et al. (2024)**，LLMs-as-Judges: A Comprehensive Survey，arXiv:2412.05579。
- **Li et al. (2025)**，From Generation to Judgment，*EMNLP 2025*，arXiv:2411.16594。
- **Thakur et al. (2025)**，Judging the Judges，*GEM Workshop 2025*，arXiv:2406.12624：13 个评判模型、9 个被评模型；即使最好的评判者也明显低于人与人的一致性，且偏宽松。
- **Shi et al. (2025)**，Judging the Judges: A Systematic Study of Position Bias，*AACL-IJCNLP 2025*，arXiv:2406.07791：提出重复稳定性、位置一致性、偏好公平性三个指标。
- **Wang et al. (2023)**，Large Language Models are not Fair Evaluators，arXiv:2305.17926：仅调整出现顺序，ChatGPT 做评判时 Vicuna-13B 在 80 题中赢了 66 题；提出多重证据校准、平衡位置校准、人在回路校准。
- **Panickssery et al. (2024)**，LLM Evaluators Recognize and Favor Their Own Generations，arXiv:2404.13076。

### 1.5 Chatbot Arena 与 Bradley–Terry（Chiang et al., 2024）

- **引用**：Chiang, W.-L., Zheng, L., Sheng, Y., et al. (2024). Chatbot Arena: An Open Platform for Evaluating LLMs by Human Preference. *ICML 2024*, PMLR 235:8359–8388. arXiv:2403.04132.
- **协议**：匿名随机对战，投票后揭晓身份；用 Bradley–Terry 模型做极大似然估计。
- **局限**：只有两个成品、没有大量真人投票时，不能直接套用 BT 排名。

### 1.6 多评判者集成的证据（2026 年有反例）

- **支持**：Verga et al. (2024)，Replacing Judges with Juries，arXiv:2404.18796。
- **反例**：
  - Wang et al. (2026)，When Majority Vote Hurts，arXiv:2612.11523：多数投票比一个交叉验证选出的单评判者低 0.084 平衡准确率。
  - Liu et al. (2026)，Judging the Judges: Confidence and Disagreement in Rubrics as Rewards，arXiv:2610.21179：评判者身份本身就会造成明显的分数离散。
  - Peng et al. (2026)，RuVerBench，*EMNLP 2026*，arXiv:2606.29920：多数投票有效但收益递减。

## 2. 面向代码 / Agent 产物的评判

### 2.1 Agent-as-a-Judge（Zhuge et al., 2024）

- **引用**：Zhuge, M., Zhao, C., Ashley, D., et al. (2024). Agent-as-a-Judge: Evaluate Agents with Agents. arXiv:2410.10934。
- **定位**：评判者会主动收集证据，再逐条判断需求是否满足。分黑盒（不给轨迹）和灰盒（给轨迹）两种设置。
- **DevAI**：55 个任务，365 条层级化需求，另有 125 条偏好。
- **与人类共识的一致率**：Agent-as-a-Judge 黑盒/灰盒为 83.88%–90.44% / 86.61%–92.07%；LLM-as-a-Judge 为 60.38%–84.15% / 68.86%–71.85%；人类多数票 93.98%–95.08%。
- **成本**：三位人类专家 86.5 小时；Agent-as-a-Judge 118.43 分钟。
- **局限**：memory 模块会连锁出错；类别不平衡会让一致率失真；作者称只是概念验证。

### 2.2 CodeJudge（Tong & Zhang, 2024）

- **引用**：Tong, W., & Zhang, T. (2024). CodeJudge: Evaluating Code Generation with Large Language Models. *EMNLP 2024*. arXiv:2410.02184.
- **协议**：不需要测试用例，判断语义正确性。
- **数字**（GPT-3.5-Turbo-1106）：Kendall τ：HumanEval-X 0.612，CoNaLa 0.457，APPS 0.354，BigCodeBench 0.392。
- **局限**：难题上会判错；给参考代码有时反而降低表现；面向函数级代码。

### 2.3 CodeScore（Dong et al., 2023）

- **引用**：Dong, Y., et al. (2023). CodeScore: Evaluating Code Generation by Learning "Code Execution". arXiv:2301.09043。

### 2.4 把「规格符合度」作为评判维度

没有找到名为「requirements traceability with LLM judges」的公认方法。最接近的证据：A2Z GameSpec-Bench 以「规格保真度」为核心指标；SDD 实证（Agarwal et al., 2026，arXiv:2608.25202）访谈 21 名从业者；Ge et al. (2025) 的 Vibe Coding 综述（arXiv:2510.12399）把开发模式分为五类，其中 Planning-Driven 和 Iterative Conversational Collaboration 对应本作业的两种做法。

## 3. 面向游戏生成 / Vibe Coding 产物的评测基准

### 3.1 名称相近但不是「生成评测」的基准

GameArena（Hu et al., 2024，arXiv:2412.06394，测模型玩游戏）、VideoGameBench（arXiv:2505.18134）、VideoGameQA-Bench（arXiv:2505.15952）等。

### 3.2 游戏生成评测

除 GameDevBench 外均为预印本。

- **A2Z GameSpec-Bench**（Lee et al., arXiv:2609.39564）：100 份长篇游戏设计文档；保真度是源码轴、回放轴、自适应试玩轴的等权平均；契约在比较任何成品之前冻结。
- **3D GameDev Arena**（Bai et al., arXiv:2611.24073）：108 个任务；三层评估（功能验收、Agent 试玩、真人盲测）。关键发现：两个模型功能分几乎持平，真人偏好分却相差一倍以上。
- **GameCraft-Bench**（Luo et al., arXiv:2606.17861）：140 个 Godot 任务；评判者只看抽帧和评分条目，逐条打 0.0 / 0.5 / 1.0。
- **OCTAVE**（Li et al., arXiv:2611.17681）：180 个 HTML5 游戏任务，1,800 条评估需求，8 个能力维度；评判者只读源码；人工抽查一致率偏低，但保留了系统间排序。
- **SWE-Game**（Chen et al., arXiv:2609.33678）、**PlaytestArena**（arXiv:2605.28258）、**OpenGame-Bench**（arXiv:2604.18394）、**GameDevBench**（Chi et al., arXiv:2602.11103）、**GameLogicBench**（arXiv:2609.21562）等。

### 3.3 Web / Vibe Coding 产物评测

- **ArtifactsBench**（Zhang et al., 2025，arXiv:2507.04952）：1,825 个任务；与 WebDev Arena 排名一致性 94.4%；与人类专家成对一致率 90.95%（不给图为 79.06%）。
- **Vibe Code Bench**（Tran et al., 2026，arXiv:2603.04601）、**Cookie-Bench**（arXiv:2605.30000）、**Vibe Coding on Trial**（arXiv:2602.18492）等。
- **WebDev Arena**（LMArena）：存在性由 ArtifactsBench 等摘要间接确认，官方协议细节未核实。

### 3.4 可玩性 / 游戏手感的专门评判

没有找到专门针对 2D 动作游戏手感的 LLM 评判基准。OCTAVE 把「反馈与游戏手感」列为能力维度，但只凭读代码判；3D GameDev Arena 让 Agent 实际游玩，按情境给「控制」和「流畅」打 1–5 分。

## 4. 基于 Rubric / Checklist 的评判

- **Rubrics as Rewards**（Gunjal et al., 2025，Scale AI，arXiv:2507.17746）：每题 7–20 条加权的二值条目。
- **Check-Eval**（Pereira, Assumpcao & Lotufo, 2024，arXiv:2407.14467）：先生成一系列是非问题，再逐条核对；可带参考，也可不带。
- **HealthBench**（Arora et al., 2025，OpenAI，arXiv:2505.08775）：48,562 条对话专属评分条目。
- **PaperBench**（Starace et al., 2025，OpenAI，arXiv:2504.01848）：需求树共 8,316 个可单独评分的叶子节点。
- **RubricEval**（Pan et al., 2026，arXiv:2603.25133）：显式推理提升准确率。
- 2026 年的警示：Bagaria et al.（arXiv:2609.02942）只凭评分标准的文字就能预测评判结果；Han & Kim（arXiv:2610.13303）写清楚评分标准提高了评判者之间的共识，但没有提高与人类的一致性。

## 5. 对比表

| 方法 | 适合两个游戏成品对比 | 认可度 | 成本 | 可复现性 |
|---|---|---|---|---|
| MT-Bench 成对比较 | 高（须换位加重复） | NeurIPS 2023 D&B | 低 | 高 |
| MT-Bench 单答案 1–10 | 中，粒度粗 | 同上 | 低 | 高 |
| G-Eval | 中高，维度级评分 | EMNLP 2023 | 低到中 | 中 |
| Prometheus 2 | 高，可离线 | EMNLP 2024 | 低 | 最高 |
| Chatbot Arena / BT | 低，需要大量真人票 | ICML 2024 | 高 | 不适用 |
| Agent-as-a-Judge | 中高，逐条需求加证据定位 | arXiv 2024 | 中 | 中 |
| ArtifactsBench | 很高，清单加阶段截图 | arXiv 2025 | 中 | 高 |
| A2Z GameSpec-Bench | 很高，规格保真度三轴 | arXiv 2026 | 中高 | 中 |

## 6. 调研代理推荐的组合协议（摘要）

1. 评判前预注册并冻结需求契约、评分标准、评判模型、提示词、重复次数、聚合规则。
2. 建层级评分标准，每个维度写明每个分值的描述，权重先声明。
3. 三路证据并用：源码静态评审、运行时证据、视觉证据。
4. 两种打分并用：基于评分标准的单答案打分 + 交换位置的成对比较（两次一致才算赢）。
5. 评判模型与构建游戏的 Agent 不同家族；对评判者匿名；评画面时不给代码量。
6. 小规模人工审计，报告评判者与人类的百分比一致率和 Cohen's κ。
7. 报告时写明局限：成品数 n=2，不做成品层面的显著性检验。

实际采用的协议见 `evaluation\01_评分方法与协议.md`，与这份建议的对应关系：第 1–4 条已执行；第 5 条只做到了“评判者与 spec 成品的开发 Agent 不同家族”和“匿名”，评判者本身只有一族模型；第 6 条没有做（留给用户）。
