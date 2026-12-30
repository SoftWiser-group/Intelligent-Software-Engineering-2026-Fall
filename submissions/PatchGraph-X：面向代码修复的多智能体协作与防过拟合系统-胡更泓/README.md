# PatchGraph-X：面向代码修复的多智能体协作与防过拟合系统

**选题方向** Track 2

**第五组** 胡更泓（组长）、池训涛、王彦君、单子嘉

## 项目简介

如果公开测试只检查八位密码，直接返回 `True` 和正确检查长度都能通过。PatchGraph-X 研究如何在多文件程序中定位出错函数，如何保留局部修复，以及如何区分通过同一批测试的候选补丁。

系统由五个程序化角色协作完成复现、定位、修复、验证和选择。定位阶段结合 BM25、测试覆盖和仓库内调用深度。验证阶段保留减少失败且未引入公开测试回归的改动。多个候选通过公开测试时，v4 通过边界输入比较改动前后的输出。项目分别评估离线规则生成器和通过 MiniMax 接口调用的 DeepSeek-Flash。

在自建的 40 道 Python 任务上，离线规则版 v4 的 40 个补丁均通过公开测试，其中 39 个也通过预设留出测试。**97.5% 是离线规则版的留出通过率。** 对两道二分查找题追加枚举后，两份补丁都出现了反例。任务模板和修复规则有较强关联，这个结果不能外推到真实仓库或 SWE-bench。

**真实模型实验** 在同一批 40 题上，DeepSeek-Flash 直接生成通过留出测试 38 题，接入 PatchGraph-X 后通过 36 题。工作流消耗约两倍的 Token，另有两道题因方法片段与完整文件格式不符而失败。两组各运行一次，未触发多候选重排。[模型实测报告](artifacts/llm/README.md)给出逐题结果、用量和复核办法。

## 如何运行或复现实验

在本 README 所在目录打开终端，进入 `code/`。建议使用 CPython 3.9 或更高版本，本次实测为 macOS 上的 CPython 3.9.6。全部代码使用标准库，无需安装第三方包。基准由 [hardswe_bench40.py](code/benchmark/hardswe_bench40.py) 在内存中构造。

```bash
cd code
python3 -B -m unittest discover -s tests -v
python3 -B -m experiments.verify ../artifacts
```

第一条 Python 命令运行 13 项回归测试。第二条直接校验随附的 280 条主实验、160 条对照实验记录，并核对两次 v4 的 40 份补丁。快速演示可以只运行密码边界、关键词误判和双缺陷三题。

```bash
python3 -B -m experiments.run --tasks HSB-13 HSB-22 HSB-31 --output runs/demo
```

以下命令在同一个 `code/` 目录运行完整实验，默认写入 `runs/`，不会覆盖随附的 `artifacts/`。

```bash
python3 -B -m experiments.run --jobs 5
python3 -B -m experiments.run --jobs 5 --controls
python3 -B -m experiments.verify
python3 -B -m experiments.audit_search
```

- 主实验输出在 `runs/main/`，四轮对照在 `runs/controls/`。每组都有 `summary.json` 汇总表、`per_task.csv` 逐题记录、`traces.json` 定位及补丁轨迹。
- 主实验按配置顺序应有 5、6、6、14、26、35、39 题通过留出测试。四轮对照依次为 37、39、39、31 题。耗时受机器负载影响，核对时看题号、补丁和通过标记。
- 追加验证读取主实验中两份补丁，重放并运行原测试，然后各检查 224 个输入。预期各有 27 个反例，详见 `runs/search_audit.json`。
- 部分错误候选会导致循环不终止。公开测试和探针的单次子进程超时为 2 秒。较慢的机器可用 `--jobs 1` 降低并发。临时目录与子进程仅用于隔离测试状态，请只运行可信的项目与补丁。

## 无需密钥重放模型实验

在同一 `code/` 目录执行以下命令。它们会用 93 次实际调用的已保存响应重新运行测试，核对 80 条题目与配置组合，并执行额外诊断。只有显式启用 `--live` 才会产生新请求。在线采样还需要 curl，详见[实测报告](artifacts/llm/README.md)。

```bash
python3 -B -m experiments.llm --root ../artifacts/llm --jobs 3
python3 -B -m experiments.llm_audit ../artifacts/llm
```

## 材料索引

| 材料 | 主要内容 |
| --- | --- |
| [汇报 PPT](slides/slides.pptx) 和 [PDF 预览](slides/slides.pdf) | 17 页，PPT 备注含逐页讲稿和来源 |
| [组内分工](CONTRIBUTIONS.md) | 每位成员的负责内容与对应成果 |
| [项目代码](code/) 和 [实验入口](code/experiments/run.py) | 任务、修复器、实验配置、统计与验证 |
| [开发记录与实验结果](artifacts/README.md) | 指标定义、方法边界、逐题复核和反例 |
| [主实验汇总](artifacts/main/summary.json) 与 [四轮对照](artifacts/controls/summary.json) | 对应 PPT 第 9–12 页 |
| [原始运行轨迹](artifacts/main/traces.json) 与 [追加测试](artifacts/search_audit.json) | 对应 PPT 第 5–7、13–14 页 |
| [模型实验](artifacts/llm/README.md)与[逐题表](artifacts/llm/per_task.csv) | 对应 PPT 第 15–16 页 |
