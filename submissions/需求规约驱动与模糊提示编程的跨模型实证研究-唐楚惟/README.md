# 需求规约驱动与模糊提示编程的跨模型实证研究

**选题方向** Track 1

## 项目简介

本项目围绕 **Spec or Vibe?** 主题，聚焦三个核心研究问题：当自然语言编程需求存在规则缺失或措辞含糊时，引入五阶段需求规约工作流 Spec-Driven 是否总优于单轮直接写代码的 Vibe Coding？它的失效边界在哪里，会带来怎样的隐性算力开销？五个阶段中究竟是哪一步真正贡献收益，哪一步反而引入退化？

为回答上述问题，我们构建了可复现评测框架 `SpecVibeBench`，在两类公开代码歧义基准上跨三家云端模型完成 440 次受控对比与五臂消融实验。主要结论如下：

- **失效边界取决于需求模糊类型**：在缺少明确规则的 ClarifyCodeBench 上，五阶段 Spec-Driven 将用例通过率显著提升 `11.2pp`；而在仅措辞含糊的 Orchid-BCB 上，它反而将用例通过率显著拉低 `9.8pp`。
- **模型明显分化且隐性算力开销高昂**：同一套五阶段流程在三家模型上表现迥异，平均每题调用 `6.4` 次，将后台隐藏思考放大约 `6.1×`，总 Token 达 Vibe 的 `12.3×`、平均耗时达 `4.3×`。
- **收益主要来自前置澄清，而非无约束自修**：五臂因果消融表明仅保留澄清直出的 `clarify_only` 综合最优，全量任务通过率达 `65.0%`、Token 仅约五阶段的 `1/3`；跳过澄清直接规划自修反而倒退 `-10.0pp`，根因是缺少外部权威测试引发的自测回音室与过度约束。

### 评测框架与实验设计

我们构建了可复现评测框架 `SpecVibeBench` v0.3.0，内置 11 项离线单元测试，并从两个公开代码歧义基准抽取 40 道确定性评测题、共 933 个官方隐藏测试点：ClarifyCodeBench + LiveCodeBench 包含 24 道缺少关键规则的算法题和 838 个 `stdin` 测试，Orchid-BCB 包含 16 道保留函数签名、移除示例且措辞含糊的函数题和 95 个 `unittest` 测试。实验在 `claude-haiku-5.5`、`gpt-6-luna` 与 `glm-5.3-flash` 三家云端模型上开展，使用固定 `claude-haiku-5.5` 512-Token 三票表决裁判作为零泄漏模拟需求方，三模型提问命中率 TKQR 达 `0.462–0.514`、回答覆盖率 ORA 达 `0.403–0.411`。主实验对比 Vibe Coding、五阶段 Spec-Driven 与清晰原题 Clear Oracle 共 360 次运行；消融实验在 `gpt-6-luna` 上增补 `clarify_only` 与 `vibe_plan_repair` 两组 40 题实验臂共 80 次运行，全量 440 次云端运行总账单为 `$0.4179` USD。

### 跨模型受控主实验

汇总三家模型 120 组配对结果可见，五阶段 Spec-Driven 在全量统计上略有提升，但一旦按需求模糊类型拆开，两条赛道呈现截然相反的方向：

| 评测范围 | 配对数 | 任务通过率 · Vibe → Spec | 任务变化 | 用例通过率 · Vibe → Spec | 用例变化 | 用例 95% 聚类 CI | 结论 |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | --- |
| 全量汇总 | 120 | 59.2% → 64.2% | +5.0pp | 74.3% → 83.4% | +9.0pp | `[+0.80, +18.35]` | 整体提升，但掩盖赛道分化 |
| ClarifyCodeBench | 72 | 61.1% → 72.2% | +11.1pp | 73.7% → 84.8% | +11.2pp | `[+2.14, +21.41]` | 缺少规则时显著提分 |
| Orchid-BCB | 48 | 56.2% → 52.1% | -4.2pp | 80.0% → 70.2% | -9.8pp | `[-18.86, -1.33]` | 措辞含糊时显著下滑 |

任务级聚类精确符号翻转 `p` 值分别为全量 `0.419`、Clarify `0.0938`、Orchid `0.828`；作为对照上限的清晰原题 Clear Oracle 全量任务通过率为 `80.0%`，用例通过率为 `94.1%`。

进一步按模型拆解可见，三家模型对同一套五阶段流程的敏感度与后台推理开销存在显著差异：

| 模型 | 全量任务 · Vibe → Spec | Clarify 任务变化 | Orchid 用例变化 | Spec 平均耗时 | 模型特点 |
| --- | :---: | :---: | :---: | :---: | --- |
| `claude-haiku-5.5` | 62.5% → 70.0% | +16.7pp | -14.7pp | 78.1s | 两侧反差最大，缺规则涨最多、软歧义跌最深 |
| `gpt-6-luna` | 62.5% → 60.0% | +4.2pp | -13.7pp | 68.5s | 最轻快，但退化 4 题，是唯一总体任务下降的模型 |
| `glm-5.3-flash` | 52.5% → 62.5% | +12.5pp | -1.1pp | 162.4s | 对软歧义最稳健，但后台思考最重、耗时最长 |

运行日志表明三家云端模型均消耗大量后台隐藏思考 Token；五阶段流程平均每题调用 `6.4` 次，将隐藏思考放大约 `6.1×`，叠加累积上下文后总 Token 升至 Vibe 的 `12.3×`、`20,697` 对比 `1,686`，平均耗时升至 `4.3×`、`103.0s` 对比 `24.2s`。

### 五臂因果消融与轨迹归因

为拆解五个步骤中哪一步贡献收益、哪一步引入风险，我们在受拖累最明显的 `gpt-6-luna` 上对比了五种工作流：

| 实验臂 | 全量任务 | 全量用例 | Clarify / Orchid 任务 | 平均 Token | 平均耗时 | 结论 |
| --- | :---: | :---: | :---: | :---: | :---: | --- |
| `vibe_coding` | 62.5% | 75.9% | 66.7% / 56.2% | 1,212 | 17.7s | 单轮直出基线 |
| `clarify_only` | **65.0%** | **85.4%** | **75.0%** / 50.0% | 4,253 | 25.9s | 综合最优，仅约 1/3 Token、快 2.6×，Orchid 用例维持 75.8% |
| `spec_driven` | 60.0% | 83.4% | 70.8% / 43.8% | 12,801 | 68.5s | 开销最高，Orchid 用例跌至 62.1% |
| `vibe_plan_repair` | 52.5% | 72.8% | 54.2% / 50.0% | 5,031 | 34.6s | 无澄清自修倒退 -10.0pp，0 题修好、4 题改错 |
| `oracle_clear_spec` | 80.0% | 93.6% | 91.7% / 62.5% | 1,319 | 13.5s | 清晰原题对照上限 |

逐题轨迹分析揭示了缺少外部权威测试时的两类失败机理：一是**自测回音室**，例如 `abc390_b` 中模型按错误的等差数列假设自写测试并全部通过，未能察觉前提偏差；二是**过度约束**，例如 `BigCodeBench_2`、`BigCodeBench_8` 与 `BigCodeBench_10` 中模型凭空收紧输入类型检查而触发 `TypeError`。

> **数据完整性说明**：`glm-5.3-flash` 的 40 条 `spec_driven` 归档中有 3 条保留自早期批次，分别为 `abc394_c`、`abc394_g` 与 `BigCodeBench_13`，均无原题泄漏。剔除这 3 组配对重做 10,000 次聚类 Bootstrap 后，Clarify 用例 95% CI 为 `[+2.50, +21.99]`，Orchid 为 `[-17.63, -0.41]`，全部显著结论不变。

## 如何运行或复现实验

实验代码位于 [`code/`](code/)，需 Python 3.10+ 环境，以下所有命令均在 `code/` 目录执行。运行 `python -m pip install -r requirements.txt` 即可安装依赖；核心评测与离线回放仅依赖 `jsonschema>=4.20`，绘图与幻灯片脚本额外使用 `matplotlib`、`pandas`、`numpy`、`python-pptx` 与 `websockets`。因仓库体积限制，约 694 MB 的原始公开基准与 11.97 MB 的抽样文件 `selected_tasks.json` 未直接入库；需离线重评或云端重跑时，可执行下方 `download` 命令自动拉取并按 [`code/data/MANIFEST.json`](code/data/MANIFEST.json) 的 SHA-256 校验重建。

以下命令以 bash 写法展示；在 Windows PowerShell 中将 `PYTHONPATH=src ` 替换为 `$env:PYTHONPATH="src"; ` 即可。

| 任务 | 执行命令 | 前置条件与说明 |
| --- | --- | --- |
| 离线单元测试 | `PYTHONPATH=src python -m unittest discover -s tests -v` | 零费用，约 1 秒跑完 11 项测试 |
| 离线指标回放 | `PYTHONPATH=src python -m spec_vibe_bench.cli --root ../artifacts replay` | 零费用，直接读取 `../artifacts/experiments/` |
| 重建评测集 | `PYTHONPATH=src python -m spec_vibe_bench.cli download` | 联网下载公开基准并生成 `code/data/selected_tasks.json` |
| 离线沙箱重评 | `PYTHONPATH=src python -m spec_vibe_bench.cli eval` | 零 API 费用；需先执行 `download` 并将 `../artifacts/experiments/` 复制至 `code/experiments/` |
| 云端重跑主实验 | `PYTHONPATH=src python -m spec_vibe_bench.cli run --model <MODEL> --oracle-model claude-haiku-5.5 --workers 6` | 可选；需配置 `OPENDESIGN_API_KEY`，`<MODEL>` 取三家实测模型名，并发上限 10 |
| 云端重跑消融 | `PYTHONPATH=src python -m spec_vibe_bench.cli run --model gpt-6-luna --oracle-model claude-haiku-5.5 --workers 6 --arms clarify_only vibe_plan_repair` | 可选；重跑 `gpt-6-luna` 80 次消融运行 |
| 重绘报告图表 | `python scripts/generate_charts.py` | 需先完成 `download` 并复制 `code/experiments/` |
| 重绘 PPT 图表 | `python scripts/generate_slide_assets_v3.py` | 需先复制 `code/experiments/`，输出 7 张图至 `code/presentation/v3/assets/` |
| 重建 v3 演示稿 | `python scripts/build_presentation_v3.py` | 需先运行 `generate_slide_assets_v3.py`；导出 PDF 需本机 Chrome 或 Edge；提交版 `slides/slides.pptx` 另含手工动画微调 |

运行预期与核对方式如下：

- **单元测试**：11 项测试全部输出 `OK`，覆盖 Schema 校验、Oracle 零泄漏拒答、`1e-8` 浮点容差、非法用例隔离、精确集合交集与统计检验。
- **主实验核对**：`replay` 输出分模型在 Clarify、Orchid 与全量上的指标和配对统计、三模型全量汇总，以及聚类精确符号翻转 `p` 与 95% 聚类 Bootstrap CI；单模型精确 McNemar `p` 保存在 [`artifacts/experiments/metrics_summary.json`](artifacts/experiments/metrics_summary.json) 的 `statistical_tests.by_model` 字段中，可与 [`slides/slides.pptx`](slides/slides.pptx) 第 4–7 页逐项对照。
- **消融与案例溯源**：440 次运行完整汇总与明细见 [`artifacts/experiments/metrics_summary.json`](artifacts/experiments/metrics_summary.json) 与 [`artifacts/experiments/metrics_summary.csv`](artifacts/experiments/metrics_summary.csv)；原始对话、生成代码与官方测试判定见 [`artifacts/experiments/traces/`](artifacts/experiments/traces/)。

## 材料索引

- [汇报 PPT](slides/slides.pptx) — 最终课堂汇报版，共 11 页
- [组内分工](CONTRIBUTIONS.md) — 成员职责与对应成果
- [项目代码与运行配置](code/) — `SpecVibeBench` 核心源码、单元测试与绘图脚本
- [开发记录与实验结果](artifacts/)
  - [实验汇总统计 JSON](artifacts/experiments/metrics_summary.json) · [440 次运行明细 CSV](artifacts/experiments/metrics_summary.csv)
  - [440 份云端实验轨迹归档](artifacts/experiments/traces/)
  - [完整研究报告](artifacts/docs/report.md) · [独立审查整改说明](artifacts/docs/REVISION_REPORT.md) · [参考文献与许可说明](artifacts/docs/references/README.md)
