# 面向代码自动修复的大模型自适应路由方法

**选题方向** Track 1

## 项目简介

在基于大模型的代码自动生成与多轮缺陷修复中，直接不跑测试的“自我盲审”不仅消耗翻倍且净收益极微（在 BigCodeBench Hard-148 上仅净增 1 题，30.4% → 31.1%，还会改坏已通过代码）；结合单元测试报错反馈的多轮修复虽能显著提升通过率，但全程使用高能力大模型（DeepSeek-V4-Pro）成本高昂（约为轻量模型 Qwen3-Coder-Flash 的 3 倍以上），且超过 65% 的大模型调用消耗在大小模型均无法修好的“双失败死题”或超出剩余轮次预算的无效尝试上。

围绕**“如何用轻量小模型过滤简单题，并仅依据单元测试反馈在有限轮次预算内精准调度强/弱模型与提前止损”**这一核心问题，本项目提出并实现了一套**预算感知升级边际收益级联路由方法（Budget-Aware Regret-Gated Cascade）**与可独立部署的工程原型服务 **`acr_service`**：

1. **预算感知升级边际收益目标（Remaining-Budget Regret）**：不预测“小模型是否会失败”，而是直接预测“小模型续修失败且强模型能否在剩余轮次预算 $b = 5 - r$ 内修通”（$y = (1 - y_W) \cdot \mathbb{I}(1 \le k \le 5 - r)$），在 Hard-148 训练集上剔除 24/76 个晚期不可达伪正例，使路由器学会第 2 轮果断升级重度难题、第 3–4 轮积极早停止损。
2. **17 维零 Token 特征与双阈值门控**：第 0 轮小模型生成初稿并运行单测（51.5% 直接通过），第 1 轮小模型低成本试修探针（累计解决 61.0%）并激活跨轮进展信号；第 2 轮起提取 10 维单测报错特征 + 7 维跨轮进展特征（无需额外调用 LLM），由带 L2 正则的逻辑回归输出升级概率 $p$，按双阈值执行升级强模型（$p \ge 0.40$）、小模型续修（$0.3167 \le p < 0.40$）或双失败提前止损（$p < 0.3167$）。
3. **跨模型无进展干净回滚（Clean-Handoff Rollback）**：升级交接前自动检查小模型试修是否严格减少失败用例数；若无实质进展，则回滚至干净初稿并仅附精简报错尾段（≤ 350 字符），消除小模型错误改写对强模型的上下文污染。
4. **轻量服务封装（`acr_service`）**：提供 FastAPI 后端与 Python SDK，支持端到端托管修复（`/v1/repair`）、毫秒级零沙箱纯路由决策（`/v1/route/decide`）、4 档策略切换（`economy` / `balanced` / `quality` / `custom`）、冷启动保护与预算感知离线重标定（`/v1/calibrate`）。

**主要结论（BigCodeBench 148 题 5 折分组交叉验证训练并冻结参数，200 题严格独立测试集 Holdout-200 零泄露评估）：**

- **成本—准确率帕累托更优**：在 Holdout-200 探索性离线回放中，修正剩余预算标签后的单头级联路由一次通过率达 **78.00%（156/200）**，反超全程大模型基线（75.50%，151/200）**+2.50 pp**，端到端总成本降至 **$3.51 / 千题**（较全程大模型 $5.93 / 千题**节省 40.7%**，强模型调用次数从 480 次降至 155 次，**削减 67.7%**）。
- **超越同预算随机路由与双头独立建模**：显著超越 500 种子同预算随机路由均值 **75.54%**（95% 区间 `[74.00%, 77.00%]`）达 **+2.46 pp**；相比无剩余预算约束原版级联（152/200，76.00%）净多修通 **4 题（0 倒退）**，且 4 题全部来自初稿重度失败组（`Severe >50%`：19/47 → 23/47）；同特征下亦显著优于分别预测强/弱成功率的双头效用路由（强制首轮弱修 75.50% / $3.64；允许首轮转强因边际差值错配跌至 71.00%）。
- **真实 API 交接消融与工程闭环**：旧版路由在 Holdout-200 真实 API 串联测试中，加入“无进展回滚”使通过率从直接交接的 74.50%（149/200）提升至 **76.00%（152/200，$3.20 / 千题，省 46.0%）**；`acr_service` 全部 **23 项自动化测试 100% 通过**，Holdout-200 逐轮路由概率与离线实验对齐误差 `< 1e-6`。

## 如何运行或复现实验

### 1. 代码位置、运行环境、依赖版本与数据准备

- **代码与最小复现数据位置**：位于本目录下的 [`code/`](code/)，其中：
  - [`code/src/16_course_router_experiments.py`](code/src/16_course_router_experiments.py)：分层诊断、剩余预算标签修正、5 折分组交叉验证训练、500 种子随机对照与三表一致性校验的一键离线复现入口（**零外部 API 调用、无需配置 API Key**）。
  - [`code/src/01_generate.py`](code/src/01_generate.py) ~ [`code/src/15_indomain_train_experiment.py`](code/src/15_indomain_train_experiment.py)：前期数据采集、自审 vs 单测修复对比、多轮级联回放、真实 API 无进展回滚与 LiveCodeBench 跨基准评测管线。
  - [`code/acr_service/`](code/acr_service/)：FastAPI 路由与托管修复服务、Python SDK、一键真实沙箱案例演示脚本及 23 项自动化测试套件。
  - [`code/data/`](code/data/)：已附带离线复现与自动化测试所需的精简轨迹与任务表（共 12.6 MB，含 Hard-148 训练集与 Holdout-200 独立测试集任务表、步骤特征表、强/弱模型多轮轨迹及 `BigCodeBench/494` 演示单测），开箱即跑，无需额外下载完整数据集或配置密钥。
- **运行环境与依赖版本**：
  - Python `3.10+`（实验在 Python `3.12.11` 下验证，跨平台支持 Windows / macOS / Linux）。
  - 离线实验与 `acr_service` 核心依赖：`numpy>=1.26.0`、`pandas>=2.2.0,<3.0.0`、`scipy>=1.12.0`、`scikit-learn>=1.4.0`、`matplotlib>=3.8.0`、`seaborn>=0.13.0`、`fastapi>=0.110.0`、`uvicorn>=0.29.0`、`pydantic>=2.6.0`、`httpx>=0.27.0`、`PyYAML>=6.0.1`、`pytest>=8.0.0`。
  - 若需发起真实云端大模型 API 托管修复（可选，复现实验不需要），可将 [`code/.env.example`](code/.env.example) 复制为 `code/.env` 并填入 API Key。

### 2. 安装、实验复现、自动化测试与演示命令

请以 **`code/` 目录作为当前工作目录** 执行以下命令：

```bash
# 进入本组 code 目录
cd "submissions/面向代码自动修复的大模型自适应路由方法-徐康迪/code"

# 1. 安装核心复现与服务测试依赖（建议使用虚拟环境）
python -m pip install numpy "pandas>=2.2.0,<3.0.0" scipy scikit-learn matplotlib seaborn pyyaml
python -m pip install -r acr_service/requirements.txt

# 2. 一键复现核心离线路由实验（分层诊断 + 剩余预算标签修正 + 5 折训练冻结 + Holdout-200 回放 + 500 种子随机基线）
#    注：输出写入临时目录 repro_out/，不覆盖已有结果，全程约 5~10 秒，0 API 调用
python src/16_course_router_experiments.py --out-dir repro_out

# 3. 运行 acr_service 全部 23 项自动化测试（含 API 接口、核心回滚/冷启动逻辑、Holdout-200 逐轮 <1e-6 对齐校验）
python -m pytest -v acr_service/tests/

# 4. 运行真实子进程沙箱案例演示（复现 PPT 第 9–10 页 BigCodeBench/494 从两次失败到回滚升级一次通过的全流程）
python -m acr_service.demo_showcase

# 5. （可选）本地启动 FastAPI 服务并查看交互式 OpenAPI 文档 (http://127.0.0.1:8000/docs)
python -m uvicorn acr_service.api.app:app --host 127.0.0.1 --port 8000
```

### 3. 预期输出、结果文件位置与汇报结论核对指南

- **执行命令 2（`16_course_router_experiments.py`）预期输出**：
  - 终端依次打印：`All 5 offline replayer assertions & manual late-escalation audit PASSED` → 冻结阈值 `OrigCascade tau=(0.4000, 0.3000) | FixedCascade tau=(0.4000, 0.3167)` → `Three-way reconciliation PASSED: decisions.csv <-> by_difficulty.csv <-> summary.csv` → Holdout-200 汇总主表。
  - 生成结果与 [`artifacts/course_router/`](artifacts/course_router/) 中的基准结果完全一致。
- **执行命令 3（`pytest`）预期输出**：`23 passed`（全部通过）。
- **执行命令 4（`demo_showcase`）预期输出**：真实子进程执行 `BigCodeBench/494` 的 7 个单元测试：R0 Qwen 失败（4/7）→ R1 Qwen 试修仍失败（4/7，无实质进展）→ R2 路由器打分 `0.4268 >= 0.40` 触发 `rollback_c0_with_notice` 回滚初稿并升级 DeepSeek → 7/7 全部通过（总费用 `$0.006032`，较全程 DeepSeek 节省 `69.6%`）。
- **不运行代码直接核对 PPT 各页数据**：完整的“PPT 页码 ↔ 结果表/图表”逐页核对索引见 [`artifacts/README.md`](artifacts/README.md)：
  - **PPT 第 2 页（盲审 vs 单测反馈修复）**：见 [`artifacts/historical_ablations/rq1_summary.csv`](artifacts/historical_ablations/rq1_summary.csv) 与 [`artifacts/historical_ablations/b2_rq1_overall_vs_static.csv`](artifacts/historical_ablations/b2_rq1_overall_vs_static.csv)。
  - **PPT 第 4–5 页（边际收益目标、双失败拦截率与 L2-LR 权重）**：见 [`artifacts/historical_ablations/weak_start_table7_vs_legacy.csv`](artifacts/historical_ablations/weak_start_table7_vs_legacy.csv) 与 [`artifacts/course_router/frozen_router_params.json`](artifacts/course_router/frozen_router_params.json)。
  - **PPT 第 6 页（真实 API 无进展回滚消融：149 → 152/200，$3.20/千题）**：见 [`artifacts/historical_ablations/weak_start_clean_handoff_ablation.csv`](artifacts/historical_ablations/weak_start_clean_handoff_ablation.csv)。
  - **PPT 第 7–8 页（Holdout-200 主结果 78.0% / $3.51 / 省 40.7% / 超随机 +2.46pp / 强调用降 67.7%）**：见 [`artifacts/course_router/summary.csv`](artifacts/course_router/summary.csv)、[`artifacts/course_router/findings.md`](artifacts/course_router/findings.md) 与逐轮追溯表 [`code/results/course_router/decisions.csv`](code/results/course_router/decisions.csv)。
  - **PPT 第 9 页（初稿四组分层表现、重度组 19/47 → 23/47 与 #494/#1067 案例）**：见 [`artifacts/course_router/by_difficulty.csv`](artifacts/course_router/by_difficulty.csv) 与 [`artifacts/course_router/difficulty.png`](artifacts/course_router/difficulty.png)。
  - **PPT 第 10 页（`acr_service` 架构、4 档策略与 23 项测试）**：见 [`code/acr_service/README.md`](code/acr_service/README.md)、[`code/acr_service/config/presets.yaml`](code/acr_service/config/presets.yaml) 与测试日志 [`artifacts/test_and_demo_logs/`](artifacts/test_and_demo_logs/)。
  - **PPT 第 11 页（LiveCodeBench 跨基准漂移分析）**：见 [`code/results/livecodebench/lcb200_weak_start_vs_full_strong_summary.csv`](code/results/livecodebench/lcb200_weak_start_vs_full_strong_summary.csv) 与 [`artifacts/historical_ablations/lcb200_scale_invariant_ablation.csv`](artifacts/historical_ablations/lcb200_scale_invariant_ablation.csv)。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)（含核心离线实验 [`src/16_course_router_experiments.py`](code/src/16_course_router_experiments.py)、FastAPI 服务与 SDK [`acr_service/`](code/acr_service/) 及最小复现轨迹 [`data/`](code/data/)）
- [开发记录与实验结果](artifacts/)（含 [逐页核对索引](artifacts/README.md)、[实验结论报告](artifacts/course_router/findings.md)、[Holdout-200 主表](artifacts/course_router/summary.csv)、[分层诊断表](artifacts/course_router/by_difficulty.csv)、[Agent 实验任务计划](artifacts/agent_work_plan.md) 及测试/演示运行日志；程序运行需直接读取的逐轮决策日志保留于 [`code/results/course_router/decisions.csv`](code/results/course_router/decisions.csv)）
