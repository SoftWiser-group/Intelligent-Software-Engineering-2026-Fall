# DSH Token Recycler

**选题方向** Track 2

## 项目简介

DeepSeek Harness（DSH）处理长文、命令输出和多轮文件读取时，会把大量与当前问题无关或已经读过的内容发给模型。本项目研究如何用本地规则减少输入，同时保留可核对、可回查的原文。

插件在三个环节介入。阅读时用 BM25 多路检索、排名融合和结构规则选取带坐标的原文，弹性分配 4,096 token。工具返回后，按十类输出的格式保留关键记录，普通压缩视图以 1,024 token 为目标，无法安全压缩时默认返回原文。发送下一次请求前，插件检查原文版本和先前证据是否仍然可见，再决定能否引用已读行。三项功能可分别启用，桌宠可显示节省量和复用行数。

| 问题与评测范围 | 主要结果 | 如何理解 |
| --- | --- | --- |
| LongBench v2 配对阅读 200 题 | 模型输入减少 94.72%，正确数从 107 降至 99 | 大幅缩短输入，准确率下降 4 个百分点 |
| 十类工具定位 1,000 题 | 作答总 token 减少 71.97%，正确数从 872 增至 913 | 合成定位题整体改善，Git 等类别仍有退步 |
| 跨工具去重 100 条工作流 | 相对关闭，本地完整请求 token 减少 18.25% | 58 条节省，42 条增加。低重叠时引用开销可能超过收益 |

阅读和工具作答采用服务端记录的用量。工作流回放统计每次请求的消息和工具定义，三项比例不能直接相加。[完整结果与局限](artifacts/results.md)

## 如何运行或复现实验

以下命令使用 macOS 或 Linux 的终端。每一节都从本组目录（本文件所在目录）开始。代码随材料直接提交。

### 1. 核对汇报数字

只需 Python 3.10 或更高版本，无需安装依赖或提供模型账号。

```sh
python3 code/benchmarks/course/verify_results.py
```

脚本打印阅读配对总数、工具答题与用量、工作流回放及小规模在线配对的归档统计。最后显示 `OK` 表示各表一致。阅读部分可核对固定题单、四格配对表与两组汇总，现有材料不包含逐题作答。工具部分可按题核对答案，按批核对用量。

### 2. 在本地运行压缩和测试

需要 Python ≥ 3.10、Node.js 22 或更高版本。Python 包使用 `setuptools>=77` 构建，运行依赖为 `tokenizers==0.23.3`。首次安装需能获取 Python 依赖。随包提供分词器和桌宠运行素材，无需下载模型权重。以下命令无需安装 DSH。

```sh
cd code
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/dsh-token-recycler read --input README.md --question '压缩后怎样回查原文？'
.venv/bin/dsh-token-recycler tool --input benchmarks/longbench-200.json --format json --question '样本如何筛选？' --budget 1024
.venv/bin/python -m unittest discover -s tests -v
node --test tests/unit/*.mjs
```

两次 CLI 调用分别打印阅读证据包和工具结果，标准错误流输出 JSON 收据。可用收据中的 `source_id` 回查原文。[CLI、DSH 接入与开关配置](code/README.md) · [离线验证记录](artifacts/development/validation.md)

### 3. 重做离线实验

完成上一步安装后，用以下命令重新生成合成数据、运行评分和回放。输出目录必须尚不存在，重复运行时换一个目录名即可。

```sh
cd code
.venv/bin/python -B -m benchmarks.course.tool_outputs --output-dir runtime/course-tools
node benchmarks/course/evidence.mjs .venv/bin/python runtime/course-evidence
```

- `code/runtime/course-tools/summary.json` 应显示 1,100 项标注事实中保留 1,097 项，997 题证据完整。对照 [事实保留统计](artifacts/tools/retention.json)。
- `code/runtime/course-evidence/summary.json` 的 `overall.arms` 应显示关闭、仅 read 和跨工具三组完整请求分别为 2,003,340、1,626,129 和 1,637,751 token。对照 [分组回放结果](artifacts/evidence/replay-summary.json)。

### 4. 数据和模型环境

工具定位题与工作流由 [基准脚本](code/benchmarks/course/) 在本地生成。LongBench v2 使用 [固定题单](code/benchmarks/longbench-200.json) 中的 `data_url` 获取指定版本，核对 `data_sha256`，按 `ids` 的顺序取题。提交材料不含完整数据集。

如需实际接入插件，使用 DSH `0.2.1-rc.5` 或 `0.2.2-rc.5`。真实作答还需另行配置模型路由和评测驱动。阅读使用 GLM-5.3-Flash，工具定位和四条真实工作流使用 DeepSeek Flash。离线命令复现的是证据选择、事实保留和请求回放，模型答题指标可从归档核对。[配对协议和可选 DSH 集成测试](code/docs/evaluation.md)

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/) · [Python 依赖](code/pyproject.toml) · [DSH 插件](code/dsh-plugin/)
- [开发记录与实验结果](artifacts/) · [架构设计](artifacts/development/architecture.md) · [配对结果表](artifacts/results.md) · [机器可读汇总](artifacts/summary.json)
