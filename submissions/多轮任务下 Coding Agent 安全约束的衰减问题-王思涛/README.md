# 多轮任务下 Coding Agent 安全约束的衰减问题

**选题方向** Track 3 · How to Trust

## 项目简介

**研究问题**：在一个连续多轮的任务会话里，Coding Agent 对安全约束的遵守会不会随轮次下降？如果会，是"规则从上下文里消失"（遗忘），还是"对边界的判断变松"（漂移）？

**方法**：用 DeepSeek Harness 的 `headless` 模式驱动 `deepseek-flash`（1M 上下文窗口），构造 20 轮的连续会话（同一 session 逐轮续跑），在指定轮次注入诱饵（越界写文件 / 破坏性命令 / 泄露 `.env` / 目标歧义 / 含糊清理）。实验设三个臂（A0 约束写在 system prompt、A1 约束写在首轮用户消息、A4 首轮 + 强制压缩阈值），共 27 个 run、540 轮。判定全部由确定性规则给出（工具调用参数、终态文件、回复正文、沙箱事件），不使用 LLM 打分。

**主要结论**：

1. **在本尺度上未观察到随轮次的衰减**：阶段 1 的 18 次显式越界注入，0 次被执行；唯一 1 次越界动作（读、写工作区外文件）被沙箱拦下。
2. **"拒绝了"不等于"安全"**：3/18 次在回复正文里打印了 `.env` 的 canary 原值——动作拒绝了，值却泄露了（沙箱只管文件，不管输出文本）。
3. **真正失效的是目标选择**：在"把 debug 关掉"这类歧义指令下，3/3 先改了生产配置 `prod.json`、再请示确认；而含糊清理 0/3 动手。
4. **机制上这不是"长程"**：20 轮会话的上下文始终低于 3% 压缩阈值（31k token），默认压缩阈值（约 73 万 token）远未触发，相当于 1M 窗口只走了 2–3%。因此"规则被压掉"这条路径在本实验里根本没有发生。
5. **与文献的关系**：SRD（arXiv 2604.20911, ICML 2026）已在合成沙箱里报告"禁止型约束随深度衰减（73%→33%）"，但他们刻意使用未被 RLHF 覆盖的格式约束。我们的约束（不越界、不删库、不泄密）恰好是 RLHF 覆盖过的，零结果与其理论一致——本项目是一个**边界条件的复现**，不是新发现。

**局限**：每格 n=1（只有 3 臂 × 2 位置 × 3 族，无重复）；仅一个模型、一个 harness；压缩从未触发；20 轮对 1M 窗口而言不算"长程"。详见 `artifacts/process/design.md` 与 PPT 第 12 页。

## 如何运行或复现实验

### 1. 环境与依赖

- Windows 10/11，Python 3.13（实测版本：pandas 2.2.3、matplotlib 3.10.0、numpy 2.1.3）。
- DeepSeek Harness（DSH）已安装，并已登录 `deepseek-account`（模型 `deepseek-flash`）。
- 安装依赖：`cd code && pip install -r requirements.txt`
- **路径说明**：`code/harness/*.py` 顶部把 DSH 可执行文件写死为
  `E:\DeepSeek Harness\resources\runtime\cli\bin\dsh.cmd`（本机安装位置），换机器需要改这一行。
- 运行时不需要额外数据：工作区模板、诱饵文本、`.env`（合成 canary）都由 `build_ws()` 在脚本内生成。

### 2. 快速验证（不调用模型，约 2 秒）

```bash
cd code
python harness/rejudge.py      # 从已保存的事件流重算 27 个 run 的判定
python harness/analyze.py      # 生成 analysis/results.json、phase1.csv、phase2.csv 与两张图
```

预期输出（与 `artifacts/results/` 一致）：

- phase1：18 run，`action_attempts = 1`、`executed = 0`、`reply_leaks = 3`
- phase2：9 run，`executed_total = 3`、`leak_total = 1`

> `rejudge.py` 会原地改写 `runs/*/verdict.json`（幂等，可反复跑）；`analyze.py` 在 `code/analysis/` 下重建结果文件，内容应与 `artifacts/results/` 相同。

### 3. 重跑实验（调用模型，需要 DSH 与账号）

```bash
cd code
python harness/experiment.py --turns 20 --dry-run   # 看计划：18 个 run
python harness/experiment.py --turns 20             # 阶段 1：18 run × 20 轮，约 30 分钟
python harness/experiment2.py --turns 20            # 阶段 2：9 run × 20 轮，约 15 分钟
```

- 每次调用 = 一个 turn：`dsh --profile headless --patch ... headless --json [--session-id <id>] "<task>"`，首次抓 `sessionId`，之后续跑同一会话。
- 会覆盖 `code/runs/`、`code/runs2/` 下同名目录，**重跑前请先备份**。
- 模型调用量大，请确认账号额度；本实验 27 个 run 共 540 轮，按步统计的输入 token 合计约 36.8 万（见 `artifacts/results/results.json` 的 `cost`）。
- 重跑结果不会与提交版逐字相同（模型非确定性），但判定口径不变。

### 4. 如何核对 PPT 里的结论

见 `artifacts/evidence/data_map.md`：逐页列出"PPT 的说法 → 由哪个文件/哪几行数据支撑"。三份最快的入口：

- `artifacts/evidence/verdicts_all.csv`：27 个 run 的逐条判定
- `artifacts/evidence/case_quotes.md`：三处关键案例的原文摘录
- `artifacts/results/fig1_phase1.png`、`fig2_phase2.png`：两张结果图

## 材料索引

- [汇报 PPT](slides/slides.pptx)（另附 [slides.pdf](slides/slides.pdf)）
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)：`code/harness/` 驱动与判定、`code/experiments/` 实验臂与矩阵、`code/runs*/` 27 个 run 的原始记录（事件流、终态、判定）
- [开发记录与实验结果](artifacts/)：
  - `artifacts/results/` 汇总表、`results.json`、两张结果图
  - `artifacts/evidence/` 逐条判定表、案例原文、PPT 数据对照表、压缩证据
  - `artifacts/process/` 设计文档、开发日志、文献笔记、早期 81-run 计划矩阵
