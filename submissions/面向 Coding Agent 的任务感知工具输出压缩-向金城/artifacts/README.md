# 实验结果与汇报核对

[汇报 PPT](../slides/slides.pptx) 的第 11 页把两种实验放在一起。左图统计**首轮有没有选中报错**，右表统计**修改代码后能否通过测试**。前者可以用规则重复回放，后者保留了当时的工具返回和修复结果。

这里收录开发过程、实验分析、[图表](figures/)和[复核记录](verification.txt)。核验程序还会读取的表格、日志和会话记录统一保存在 [code/results/](../code/results/)，下表直接链接到对应文件。

从本组目录执行 `python -B code/evidence.py`，可以直接核算下列汇总。执行 `python -B code/verify.py`，可以重新运行 pytest，逐条比较新结果和归档数据。两种检查的输出均收录在[复核记录](verification.txt)中。

## 从幻灯片查证据

| 页码 | 可核对的内容 | 入口 |
| --- | --- | --- |
| 3、5–8 | 三处失败、编号、排序和 token 变化 | [原始日志](../code/fixtures/order1.txt)、[选择器](../code/compressor.py)、[第一个排列下的运费消息](../code/results/offline/paired.json) |
| 6 | pytest 输出进入 Agent 对话，按编号补看 | [中文工单](../code/results/integration/chinese.json)、[优惠券工单](../code/results/integration/coupon.json) |
| 9 | 同一运费问题在不同策略下的返回 | [工具记录](../code/results/pilot/sessions.json) 中的 N2 和 B5、[运费修复](../code/fixtures/repairs/shipping.py) |
| 10–11 | 6 个排列、3 个目标、3 种提示、2 种策略 | [108 条离线明细](../code/results/offline/paired.csv)、[六组汇总](../code/results/offline/paired.json) |
| 11–12 | 9 次试修、回读量和累计 token | [逐次结果](../code/results/pilot/results.json)、[实际复核输出](verification.txt) |
| 汇报后补充 | 8 个预算下的首轮命中及开销 | [48 组敏感性分析](../code/results/offline/budget.csv)、[开发过程与局限](development.md) |
| 汇报后补充 | 无提示、共享词或误导词下如何选择 | [预约实验与误选实例](booking.md)、[192 条明细](../code/results/offline/booking.csv) |

## 证据类型

| 类型 | 可从材料中核对 | 不能据此推断 |
| --- | --- | --- |
| 购物车离线回放 | 同一日志和提示下，两种策略的首轮选择与长度 | 智能体之后会怎么修复 |
| 历史 Agent 试修 | 当时的工具返回、已保存的代码变化与复测结果 | 模型再次运行时一定生成相同补丁 |
| 接入检查 | 脚本能取回原文，完整会话只执行一次初始测试 | 模型能否自主选对回读编号 |
| 预约补测 | 首轮命中、首轮长度，以及给定规则下的模拟补看量 | 真实工单中误导词的频率或实际模型成本 |

## 离线回放

对积分、优惠券、运费三个测试的全部排列各生成一份真实日志。[输入目录](../code/fixtures/)中的 `order1.txt` 到 `order6.txt` 与明细中的 `order` 对应。每个排列设 3 个排查目标，形成 18 个场景。两种策略面对同一条工单和同一份日志，首轮上限均为 80 个 token。

| 工单提示 | 按序命中 | 按任务命中 | 按序首轮合计 | 按任务首轮合计 |
| --- | ---: | ---: | ---: | ---: |
| `unique`，仅一个匹配词 | 6/18 | 18/18 | 1,302 | 1,302 |
| `two`，另加一个干扰词 | 6/18 | 9/18 | 1,302 | 1,302 |
| `none`，纯中文描述 | 6/18 | 0/18 | 1,302 | 504 |

`goal` 为评分标签，选择器只接收 `query` 和日志。`shown` 是展开详情的原始编号，空白表示仅发目录。`hit=1` 要求目标编号被选中且原始失败段完整出现。`first_tokens` 包括退出码、失败数、编号、详情和剩余目录。504 个 token 来自 18 份各 28 个 token 的目录，首轮没有给出任何完整报错。

## 九次独立试修

每次复制同一份[初始程序](../code/cart.py)与[测试](../code/test_cart.py)。日志顺序固定为积分、优惠券、运费。每张工单含一个明确的目标英文词。每个策略和目标的组合只运行一次。下表中的括号给出会话编号，便于在 [sessions.json](../code/results/pilot/sessions.json) 搜索。

| 返回策略 | 积分 | 优惠券 | 运费 | 首轮合计 | 回读 | 总量 | 通过 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 原文 `raw` | 250（W4） | 250（C8） | 250（U7） | 750 | 0 次 | 750 | 3/3 |
| 按序 `fixed` | 69（F9） | 69 + 57（H6） | 69 + 47（N2） | 207 | 2 次 | 311 | 3/3 |
| 按任务 `task` | 69（R2） | 79（L3） | 69（B5） | 217 | 0 次 | 217 | 3/3 |

原文组没有首轮上限。按任务合计首轮多发 10 个 token，但省去两次回读的 104 个 token，最终比按序少 94 个。`results.json` 中 `first` 是首轮长度，`reads` 是回读次数，`observation` 是首轮和回读之和。统计使用 tiktoken 的 `o200k_base` 编码。排除 `check` 的 PASS 消息、工具请求、源码、对话历史、模型回复和推理。

**核对一次运费修复。** 打开 N2，首次显示积分详情和剩余条目目录。`read 3` 返回 `assert shipping_fee(100) == 0` 和 `E   assert 8 == 0`。B5 在首次就看到了同一条失败。两次修改都将 `> 100` 改成 `>= 100`。重新运行目标测试和边界检查后通过。这里的通过只针对指定函数，另外两处缺陷仍保留。

### 三处修复具体改了什么

| 目标 | 原表达式 | 试修后 | 一个额外边界检查 |
| --- | --- | --- | --- |
| [积分](../code/fixtures/repairs/reward.py) | `total // 10` | `total // 5` | [4 元为 0 分，5 元为 1 分](../code/regression/reward.py) |
| [优惠券](../code/fixtures/repairs/coupon.py) | `total - int(rate)` | `total - total * rate` | [40 元全部抵扣后为 0 元](../code/regression/coupon.py) |
| [运费](../code/fixtures/repairs/shipping.py) | `total > 100` | `total >= 100` | [99.99 元收 8 元，100 元免运费](../code/regression/shipping.py) |

示例中 `test_regression` 把一个目标的多组输入写进同一测试函数。因此每次 `verified.txt` 的 `2 passed` 表示一个目标测试和一个额外检查函数通过。每组具体输入可点击表格最后一列查看。

### 原始记录如何归档

- [工单和工具记录](../code/results/pilot/sessions.json) 按原会话编号汇集原始工单与事件数组。保存了工具命令、返回文本和 token 数。没有收集完整模型对话、模型内部推理或整轮费用。
- 九份试修的[修改前日志](../code/fixtures/pilot_before.txt)、[目标测试输出](../code/results/pilot/after.txt)、[目标加回归检查输出](../code/results/pilot/verified.txt) 分别逐字节相同，每类保留一份。修改前试修日志与离线日志的计时不同。
- [修复源码](../code/fixtures/repairs/)及[额外检查](../code/regression/)按目标去重。`verify.py` 仍按原编号逐次核验工具消息并执行九份副本。
- [此次复核记录](verification.txt) 源于整理材料时重新运行的命令。两组 mini-SWE-agent 接入检查使用预设动作，各调用一次真实 pytest，单列于试修统计之外。
