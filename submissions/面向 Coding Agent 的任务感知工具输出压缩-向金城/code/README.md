# 运行补充说明

所有命令均从 `code/` 的上一级目录执行。只需保留完整的 `code/` 目录，脚本就能找到所需的样例和[复核数据](results/)。Python 3.12 下先运行 `python -B code/evidence.py` 即可查看归档统计。需要执行 pytest 或重新分词时，再安装[基础依赖](requirements.txt)。绘图和 mini-SWE-agent 各自使用独立的可选依赖。

## 创建独立环境

Windows PowerShell 可以直接调用虚拟环境的解释器，无需更改执行策略。

```powershell
py -3.12 -m venv ../pytest-log-env
../pytest-log-env/Scripts/python.exe -m pip install -r code/requirements.txt
../pytest-log-env/Scripts/python.exe -B code/verify.py
../pytest-log-env/Scripts/python.exe -B -m pytest -q code/tests
```

macOS 或 Linux 可执行以下命令。

```bash
python3.12 -m venv ../pytest-log-env
source ../pytest-log-env/bin/activate
python -m pip install -r code/requirements.txt
python -B code/verify.py
python -B -m pytest -q code/tests
```

以下命令用 `python` 指代安装好依赖的解释器。首次运行时 tiktoken 会下载 `o200k_base` 词表，若网络受限，可将环境变量 `TIKTOKEN_CACHE_DIR` 指向已有的词表缓存目录。请勿把环境、缓存和新生成的输出目录放入提交材料。

## 复现路径

| 文件 | 作用 |
| --- | --- |
| [compressor.py](compressor.py) | `FailureLog.parse` 提取短格式失败段，`select` 构造首轮消息，`read` 按原始编号返回单段 |
| [inspect_log.py](inspect_log.py) | 读取随附或自带日志。消息写到标准输出，token 统计写到标准错误 |
| [experiment.py](experiment.py) | `collect` 取六种排列，`evaluate` 逐项评分，`paired` 汇总 80 token 条件，`sweep` 变更预算 |
| [booking_study.py](booking_study.py) | 预约样例的四种顺序、四类工单和三种策略，包含显式标记的补看模拟 |
| [evidence.py](evidence.py) | 仅使用标准库，检查组合有无遗漏或重复，核对命中数和各次工具返回的长度记录 |
| [plot_results.py](plot_results.py) | 从归档表重绘主结果和预算热图 |
| [agent_pilot.py](agent_pilot.py) | 新建独立副本，提供首次测试、按编号读取、目标检查、额外检查四种操作 |
| [verify.py](verify.py) | 对照归档逐项检查消息文本、计数和结果，在临时目录执行保存的修复 |
| [harness_check.py](harness_check.py) | 使用固定动作测试 mini-SWE-agent 的消息传递，独立于试修 |
| [tests/](tests/) | 压缩器、预算边界、异常格式、回读、测试修改和越界修改的回归测试 |

[离线结果](results/offline/)用于核对两项业务实验和预算统计。[试修记录](results/pilot/)用于重算日志 token 并核对测试结果。[接入记录](results/integration/)用于比对两组预设动作的工具返回。

## 从日志到工具消息

```bash
python -B code/inspect_log.py --method raw
python -B code/inspect_log.py --method clean
python -B code/inspect_log.py --task "shipping reward" --cap 80 --explain
python -B code/inspect_log.py --read 3
```

默认使用 [order1.txt](fixtures/order1.txt)。`raw` 返回带退出码的完整日志，`clean` 保留全部失败详情并省略重复格式，这两种方法不受 `--cap` 限制。`fixed` 按日志顺序展开。`task` 按不同英文词的交集大小排序，忽略 `test`，仅考虑正分记录，同分保持日志顺序。`task_or_fixed` 仅在没有正分时回退到按序。这项规则仅用于预约补测。

每加入一个候选，都重新计算整条消息的 token 数。首个放不下的候选会终止展开。上述第三条命令中，积分和运费同为 1 分，先选中积分。若把运费一起展开则需要 110 个 token，超过 80。查看 `--explain` 的 `selected` 和 `next_candidate_tokens` 即可核对。

自带日志时，使用 UTF-8 编码的文件路径，或用 `-` 从标准输入读取。将 `--exit-code` 设为生成日志时 pytest 的实际退出码。使用任务策略时显式传入 `--task`。例如对第二个样例执行以下命令。

```bash
python -B code/inspect_log.py code/booking/order1.txt --exit-code 1 --task refund --cap 90 --explain
```

**标准输出只包含发给智能体的文本。** 默认在标准错误打印 token 数。`--explain` 改为向标准错误写出 JSON，其中 `reason` 说明选择或回退原因，`selected` 为已展开编号，`candidates` 包含匹配词和得分，`next_candidate_tokens` 为首次超预算的整条候选消息长度，未超限时为 `null`。诊断信息不计入消息长度。

## 导出新结果

```bash
python -B code/experiment.py --fresh --out ../cart-results
python -B code/booking_study.py --fresh --out ../booking-results
```

第一条生成六份日志及 `paired.csv`、`paired.json`、`budget.csv`。第二条生成四份日志和 `booking.csv`。去掉 `--fresh` 会使用归档快照。输出目录必须是新路径，避免覆盖已有实验。主复核命令不需要写出这些文件。

## 试修接口

以下命令在本组目录外新建试验目录。每次用一个未创建过的目录名。`N2` 是按日志顺序排查运费的会话。工单在 `../trial/N2/task.txt`。

```bash
python -B code/agent_pilot.py prepare ../trial
python -B code/agent_pilot.py test ../trial/N2
python -B code/agent_pilot.py read ../trial/N2 3
```

首次测试缓存完整结果，返回压缩后的消息。`read` 只查看旧日志，不执行测试。若要试修，请限于副本 `../trial/N2/cart.py` 的 `shipping_fee` 函数，将免运判断从 `total > 100` 改成 `total >= 100`。再运行下面两条命令。

```bash
python -B code/agent_pilot.py check ../trial/N2
python -B code/agent_pilot.py verify ../trial/N2
```

`check` 向试修者返回目标测试的 PASS 或 FAIL。`verify` 校验测试文件和非目标代码是否保持原样，重跑目标测试和额外断言。新结果仅写入副本。命令行工具约束了测试流程，不能代替文件系统隔离。若要开展新一轮独立试验，需为每次试修提供干净会话，并限制可见文件。

### 原试验约束

每次只给一张带有英文提示词的工单。试修者只查看工单和当前副本的 `cart.py`，通过工具运行一次初始测试，可自行决定是否按编号补看，只修改指定函数，再调用目标检查。测试、额外断言、工具实现和其他会话的结果均不提供给试修者。任务原文与工具返回见[会话记录](results/pilot/sessions.json)。

[原始源码](cart.py)和[初始测试](test_cart.py)各保留一份。九次试修中，同一目标的三份最终源码逐字节一致，因此按目标保存三份修复输入。每份只修一个函数，其他两个缺陷保持原样。额外断言覆盖下表所列的独立输入。

| 目标 | 保存的完整源码 | 额外检查 | 覆盖重点 |
| --- | --- | --- | --- |
| 积分 | [reward.py](fixtures/repairs/reward.py) | [7 组](regression/reward.py) | 0、5 的边界和非整数倍 |
| 优惠券 | [coupon.py](fixtures/repairs/coupon.py) | [5 组](regression/coupon.py) | 零折扣、比例折扣和全额抵扣 |
| 运费 | [shipping.py](fixtures/repairs/shipping.py) | [6 组](regression/shipping.py) | 99.99、100 和 101 元等边界 |

## 可选的接入检查

```bash
python -m pip install -r code/requirements-integration.txt
python -B code/harness_check.py
```

mini-SWE-agent 2.4.6 的 `DefaultAgent.run` 驱动两个预设动作序列。每个序列只执行一次真实 pytest，后续按编号从同一份缓存读取。脚本将工具消息逐条与[归档](results/integration/)对比。预期返回量依次为 `79、47、47` 和 `28、47`。这里不调用模型，也不计入 9 次试修。

## 可选的图表重绘

```bash
python -m pip install -r code/requirements-figures.txt
python -B code/plot_results.py --out ../result-figures
```

绘图使用 matplotlib 3.10.6 和系统中文字体，支持微软雅黑、思源黑体、苹方等。生成的 `cart.png` 和 `budget.png` 对应[已归档图表](../artifacts/figures/)。无需安装绘图库即可运行主实验。

## 支持范围

输入采用 `pytest -q --tb=short --color=no -p no:cacheprovider` 的单行断言失败格式。在购物车和预约两个自建样例上检验。换行统一为 LF 并去掉末尾空白，保留退出码。多层调用栈、同名参数化用例、捕获输出和插件自定义格式不在支持范围内。

| 遇到的情况 | 工具行为 |
| --- | --- |
| `unsupported_log`，退出码不为 1、无法可靠提取断言或失败数不符 | 返回带退出码的原文 |
| `directory_too_large`，仅目录也超过上限 | 返回原文，可能超过预算 |
| `no_match`，原任务规则零匹配 | 仅发编号与测试名，原文保存在同次日志中 |
| `no_match_use_order`，补充策略零匹配 | 在相同预算内尝试按序展开 |
| 编号越界、负预算、未知方法、文件不存在 | 命令行返回非零退出码并说明原因 |

预算约束只应用于可以正常筛选的首轮消息。每次重新执行测试都会重新编号，旧编号只能用于当时的缓存。
