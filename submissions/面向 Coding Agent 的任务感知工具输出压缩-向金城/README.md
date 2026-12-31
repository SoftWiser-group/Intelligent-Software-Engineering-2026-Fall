# 面向 Coding Agent 的任务感知工具输出压缩

**选题方向**　Track 2 · How to build

## 项目简介

> 用户反馈“订单满 100 元仍收运费”。pytest 同时报出积分、优惠券和运费三个错误。如果首轮只能给编程智能体看一条完整报错，应该先发哪一条？

我们在 pytest 执行结束后、工具消息进入对话前加入一个[规则压缩器](code/compressor.py)。它按测试拆分失败日志，保留原始断言，用工单和测试名共有的英文词排序。没展开的报错留下编号和名称，智能体需要时可以用编号取回同一次运行的原文。这个动作称为**回读**，无需重新执行 pytest。

### 同一份日志，两种返回路径

下面两次试修都要修复运费。第一次返回的上限均为 80 个 token。表中只摘录关键行，计数覆盖整条工具返回。

| 策略 | 首轮展开的原始断言 | 之后的动作 | 日志 token |
| --- | --- | --- | ---: |
| 按顺序 · N2 | `assert reward_points(50) == 10` | 回读第 3 条才看到运费 | 69 + 47 = 116 |
| 按任务 · B5 | `assert shipping_fee(100) == 0` | 直接看到实收 8 元、预期 0 元 | 69 |

[同一份原始输入](code/fixtures/pilot_before.txt) · [两次会话的工具返回](code/results/pilot/sessions.json) · [运费修复代码](code/fixtures/repairs/shipping.py)

### 主要结果

![购物车实验。每组 18 次离线选择，按任务命中 18、9、0 次，按顺序均为 6 次。三次试修合计日志量依次为 750、311、217 个 token。](artifacts/figures/cart.png)

**离线回放。** 3 个缺陷、6 种日志顺序，每种提示下每种策略各有 18 次机会。仅当首轮包含完整目标失败段才算命中。唯一匹配时，按任务筛选命中 18/18。加一个干扰词后降到 9/18，去掉共用英文词后只返回目录，命中 0/18。

**智能体试修。** 在带明确英文提示的 9 次 Codex Agent 会话中，三组各自的 3 个目标测试和额外检查均通过。按任务组首轮比按序组多发 10 个 token，但省下两次回读的 104 个 token，合计少发 **94 个日志 token**。每个组合只跑一次，计数不含模型推理、对话历史或源码读取，无法推断真实仓库的修复率或总费用。

**汇报后补测。** [预算实验](artifacts/development.md)检查 8 档上限。[预约业务实验](artifacts/booking.md)改用两个测试文件、四个缺陷，发现仅在“没有匹配”时回退到按序，仍会被工单里明确排除的关键词误导。这两项均为离线实验，单独归档。

## 如何运行或复现实验

下列命令在 **`code/` 的上一级目录**执行。推荐 Python 3.12。源码、测试样例、日志快照和复核所需的[结果文件](code/results/)均在 `code/` 中。单独复制整个 `code/` 目录也可以复现，无需另备数据或模型密钥。

### 快速核对已有数字

```bash
python -B code/evidence.py
```

只用 Python 标准库，离线检查实验组合、统计表与会话记录是否一致。预期看到 `207 + 104 = 311`、`217 + 0 = 217`。这一步不运行测试或重新分词。

### 完整复现

使用独立的 Python 3.12 环境。首次安装依赖和加载 `o200k_base` 词表需要联网。主实验依赖为 pytest 9.2.0 和 tiktoken 0.14.0。

```bash
python -m pip install -r code/requirements.txt
python -B code/verify.py
python -B -m pytest -q code/tests
```

| 检查 | 预期输出 | 核对位置 |
| --- | --- | --- |
| 固定快照与现场 pytest | 108 条购物车记录、48 组预算统计均一致 | [选择明细](code/results/offline/paired.csv) · [预算表](code/results/offline/budget.csv) |
| 预约补测 | 192 条策略选择逐行一致 | [预约明细](code/results/offline/booking.csv) |
| 试修复核 | 9/9，日志总量为 750、311、217 | [逐次结果](code/results/pilot/results.json) |
| 项目自身测试 | 45 passed | [测试代码](code/tests/) · [实际控制台记录](artifacts/verification.txt) |

`verify.py` 从保存的工具事件重算 token，在临时目录重测各次已保存的修复，不重新调用模型生成补丁。样例刻意保留缺陷，用于产生失败日志。复核命令只读归档，结果打印到终端。

### 亲自查看筛选过程

```bash
python -B code/inspect_log.py --method fixed
python -B code/inspect_log.py --read 3
python -B code/inspect_log.py --task shipping --explain
```

最后一条命令会显示运费原文，并在标准错误中单独列出三个候选的得分 `0、0、1`。详见[自带日志、实验导出及接入命令](code/README.md)与[按 PPT 页码查证据](artifacts/README.md)。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/) · [运行说明](code/README.md) · [基础依赖](code/requirements.txt)
- [开发记录与实验结果](artifacts/) · [按汇报页码核对](artifacts/README.md) · [开发过程与失败案例](artifacts/development.md) · [复核记录](artifacts/verification.txt)

复核脚本读取的结果文件只在 `code/results/` 中保留一份。下表可直接查看原始记录，无需运行代码。

| 核对内容 | 结果文件 |
| --- | --- |
| 第 6 页的工具接入回放 | [中文工单](code/results/integration/chinese.json) · [优惠券工单](code/results/integration/coupon.json) |
| 第 9、11、12 页的试修与回读 | [9 次会话的工单与工具返回](code/results/pilot/sessions.json) · [逐次结果](code/results/pilot/results.json) · [目标测试](code/results/pilot/after.txt) · [追加回归检查](code/results/pilot/verified.txt) |
| 第 10、11 页的离线对照 | [108 条选择记录](code/results/offline/paired.csv) · [命中数与消息示例](code/results/offline/paired.json) |
| 汇报后补充的离线实验 | [48 组预算统计](code/results/offline/budget.csv) · [192 条预约记录](code/results/offline/booking.csv) · [预约实验分析](artifacts/booking.md) |
