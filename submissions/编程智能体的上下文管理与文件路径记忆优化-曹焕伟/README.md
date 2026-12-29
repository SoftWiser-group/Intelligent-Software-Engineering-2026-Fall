# 编程智能体的上下文管理与文件路径记忆优化

**选题方向**　Track 2 · Coding Agent 组件改进  
**项目**　MemSlim　　**组长**　曹焕伟　　**组员**　兰昊

## 项目简介

编程智能体读过一个文件，接着运行几次测试，等到要改代码时，文件路径可能已经离开了上下文。我们复现了 [ctxslim v0.3.0](https://github.com/AviadP/ctxslim/tree/1a66c06d9fb9bcf03ccb26cd6b2b15147b16dd7c) 的工具输出压缩基准，在此基础上增加了[任务内路径记忆](code/src/ctxslim/path_memory.py)。组件最多保存 256 条路径。默认保留最近两轮压缩输出，再补入最多 8 条当前不可见的路径。出现轮数多的优先，同频时最近出现的优先。

在 20 条公开运行记录的 94 次历史路径引用中，最近两轮输出保留了 76 次，加入路径清单后保留了 85 次，覆盖率提高 9.57 个百分点，累计估算 token 增加 7.77%。实验固定了智能体的历史操作，衡量路径是否可见，没有重新调用模型或测试代码修复率。

## 如何运行或复现实验

在本组目录打开终端。推荐 macOS 或 Linux，Windows 可使用 WSL。复现实验使用 Python 3.10 及以上版本的标准库，本次验证环境为 macOS、Python 3.12.16。无需安装项目、申请 API Key 或使用 GPU。

### 离线复现

从本目录运行以下命令，后续命令都在 `code/` 内执行。

```bash
cd code
python3 reproduce.py
python3 rank_audit.py
python3 check_results.py
```

1. 第一个脚本临时还原上游基线，逐字节比对 [原版结果](code/bench/results.json)，运行改进版并用[离线特征](code/lab/data/features.json)回放 38 组配置。输出写入 `code/results/`，并更新 [demo.html](code/demo.html)。用浏览器打开本地 HTML 即可切换窗口和路径上限。
2. 第二个脚本输出 `code/rank_audit.csv`，记录两轮窗口遗漏的 18 次引用在候选清单中的位置。
3. 第三个脚本核对重跑结果、提交的 CSV 和最终 PPT 中六张图的数值。各项应显示 `PASS`。核对时请保留同级的 `artifacts/` 和 `slides/` 目录。

离线模式直接读取[已保存的等预算对照](code/results/matched.json)。仅凭离线特征无法重建旧摘要末尾的文字。需要重新计算这一组时，请按下节操作。

### 从公开轨迹重新提取特征并计算等预算对照

```bash
python3 lab/prepare.py
python3 reproduce.py
python3 rank_audit.py
python3 check_results.py
```

[数据来源](https://github.com/SWE-bench/experiments/tree/main/evaluation/verified/20250522_sweagent_claude-4-sonnet-20250514)为 SWE-bench Verified 上 SWE-agent 与 Claude 4 Sonnet 的公开运行记录。[下载清单](code/lab/data/sources.txt)列出 Astropy 和 Django 各 10 条记录。准备脚本读取各轨迹开头，提取前 10 个完整动作及其输出，按[校验清单](code/lab/data/sha256.json)验证后生成 `lab/data/raw.json.gz`。已有下载文件时，第一条命令可换为 `python3 lab/prepare.py 轨迹所在目录`。回放只读取文本，不执行其中的命令。

脚本检测到原始数据后会自动重算等预算对照。应看到 `PASS recomputed matched.csv`。提交包只包含数据来源、校验值和派生特征，未附完整轨迹。

### 可选的单元测试

以下命令适用于 Python 3.12 环境。重跑以上实验无需安装 pytest。

```bash
python3 -m pip install pytest==9.2.0
PATH="$PWD/bin:$PATH" PYTHONPATH="$PWD/src" python3 -m pytest -q
```

本次 [135 项测试全部通过](artifacts/results/pytest.txt)。如需重绘报告插图，可在复现实验后安装 matplotlib 3.11.2 并执行 `python3 lab/charts.py`。默认使用 macOS 的冬青黑体，其他系统可通过环境变量 `CJK_FONT` 指定中文字体文件。

## 如何核对汇报结论

| PPT 页码 | 对照方法与预期结果 | 记录 |
| --- | --- | --- |
| 5、9 | 原版压缩将估算 token 从 281,622 降到 25,471。加入最多 8 条路径后，检查通过数从 419 增至 422，共 447 项 | [基准输出](artifacts/results/original.txt) · [各上限汇总](artifacts/results/official.csv) · [逐样本明细](artifacts/results/official_detail.csv) |
| 10–13、20–21 | 在 180 个决策点，最近两轮、同预算保留旧摘要、路径清单分别命中 76、79、85 次，分母均为 94 | [回放汇总](artifacts/results/replay.csv) · [逐步明细](artifacts/results/pairs.csv) · [等预算对照](artifacts/results/matched.csv) |
| 14–15、22 | 两轮窗口下，补回上限为 4、8、16 条时均命中 85 次。原先遗漏的路径中没有一条排在第 5 至 16 位 | [各组参数](artifacts/results/replay.csv) · [遗漏路径排名](artifacts/results/rank_audit.csv) |

## 材料索引

- [汇报 PPT](slides/slides.pptx) · [组内分工](CONTRIBUTIONS.md)
- [项目源码和配置](code/) · [上游许可](code/LICENSE) · [复现入口](code/reproduce.py)
- [实验报告和案例](artifacts/REPORT.md) · [开发与验证记录](artifacts/DEVELOPMENT.md) · [实验图表](artifacts/charts/)
- [原始轨迹回放日志](artifacts/results/full.log) · [六张图的核验记录](artifacts/results/check.txt) · [离线核验记录](artifacts/results/offline-check.txt)
