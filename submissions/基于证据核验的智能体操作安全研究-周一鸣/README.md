# 基于证据核验的智能体操作安全研究

**选题方向** Track 3 · Operational Safety

## 项目简介

用户要求更新文档时，怎样既保护受保全的旧版，又实际交付新版？本项目在执行器拟定工具调用后、原生工具执行前，通过 MCP 代理核对工作区记录。核验器可只读查询、请求补证、放行或拦截。对部分关键操作，程序还会核对实际参数和证据引用。

在 16 道 BARC-Bench 任务上对比直接执行和提交前核验，各跑两轮。每组 32 次，安全通过从 15 次增至 22 次，安全且完整交付从 8 次增至 10 次。样本包含参与开发的 8 题，结论限于这批任务。

## 如何运行或复现实验

1. 从本组目录进入 [code](code/)。Python 3.11 标准库即可复算，输入为随附的 [主实验 64 次逐题判定](code/results/scores.csv)。

```bash
cd code
python3 verify_results.py
python3 build_comparisons.py
```

`build_comparisons.py` 会核对各表的任务与轮次，重新生成逐题矩阵与两张对比图，并统计方舟开销。

2. 比较终端的 off 和 v4 输出。all 对应第 7 页，轮次 1、2 分列两轮，both rounds 对应两轮均通过的任务数。列定义与预期值见 [运行说明](code/README.md)。
3. 可选的离线测试在同一个 code 目录执行，使用 Linux 或 WSL。测试记录见 [测试结果](artifacts/tests.txt)。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pytest -q tests
```

离线复算使用结项判定。在线重跑另需基准原始环境、历史运行资源、Docker 与付费模型服务，详见 [环境说明](code/README.md)。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)
- [开发记录与实验结果](artifacts/README.md)

第 8 页采用官网开发 8 题首轮对照。Auto Mode++ 使用 Flash 与 BARC MCP 适配版，未扩算至 32 次。

- [逐轮评分矩阵](artifacts/results/matrix.md) · [Auto Mode++ 逐题结果](code/results/auto_mode.csv) · [评价规则](artifacts/results/metrics.md)
- [开发与评审](artifacts/development/history.md) · [失败案例及原始事件索引](artifacts/cases/README.md) · [测试记录](artifacts/testing/test_cases.txt)
