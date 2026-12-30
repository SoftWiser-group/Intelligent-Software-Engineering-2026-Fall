# code

本目录是项目的可复现实现，安装和实验命令见上级 [README.md](../README.md)。

## 目录

- `plugin/`：DSH 插件 `dsh-verify-cost`，Node 侧注册 `verify` 工具，Python 侧负责 diff、覆盖率查表、选测、回退和 `.verify/` 账本；插件说明见 [plugin/README.md](plugin/README.md)。
- `bench/`：`faultlib` 生成器 `make_bench.py`、覆盖率映射构建器 `covmap_runner.py`、隐藏验收 `hidden/` 和任务快照 `work/`。
- `eval/`：`selection_quality.py`（离线选测质量）、`run_experiment.py`（120 次 headless 试验）、`analyze.py`（汇总）、`make_slide_data.py` 和 `demo.py`（数据整理与演示辅助）。
- `work/flask-recall/`：Flask #4045、#5063 两个公开修复实例的离线召回检查，包含 `analyze_recall.py`、`analyze_recall_base.py` 及对应 JSON/patch。

## 依赖与数据

- 依赖：`requirements.txt`（pytest、coverage）。
- `bench/work/` 是生成后的任务快照，不含 `.git`；重跑前执行 `bench/make_bench.py`。
- 实验结果在 `../artifacts/results/`，选题过程在 `../artifacts/docs/`；目录说明见 [../artifacts/README.md](../artifacts/README.md)。
