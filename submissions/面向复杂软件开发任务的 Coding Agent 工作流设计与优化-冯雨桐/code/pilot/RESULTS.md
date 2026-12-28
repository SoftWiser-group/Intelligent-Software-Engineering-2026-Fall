# jsonlines 单题试验 · 2026-11-23

在同一个 Apple Silicon Mac 上，A 自主开发、B 分阶段开发，最终都通过了 27 个外部测试中的 23 个，而且逐例结果完全相同。B 把自拟验收从 15/16 提高到 16/16，用时增加约 52%，输出 token 增加约 24%。这个样本支持分析工作流的执行过程；单题、每组一次的结果不足以估计跨题平均收益。

| 指标 | A 自主开发 | B 分阶段开发 |
|---|---:|---:|
| Mac 外部测试通过数 | 23/27（85.19%） | 23/27（85.19%） |
| 离线安装、独立导入、读取断言 | 通过 | 通过 |
| B 组的 16 个验收测试，提交冻结后交叉验证 | 16/16 | 16/16 |
| 生成耗时，含 B 的阶段交接与内测 | 8 分 57 秒 | 13 分 36 秒 |
| 模型请求数 / 工具调用数 | 27 / 40 | 28 / 42 |
| 网关报告输出 token | 27,773 | 34,316 |
| 网关报告 input_tokens / cache_read_input_tokens | 33,212 / 666,112 | 53,854 / 423,680 |

网关请求和返回的模型标识均为 `qwen4-max`，请求包含 `high`。两组共享同一套工具、题面与预算规则，各自的上限均为 48,000 个输出 token 和 60 次请求。B 的各阶段共用其额度。本表只统计最终纳入比较的运行，早期调试单列在下文。[A 请求记录](results/jsonlines/A/requests.json) · [B 请求记录](results/jsonlines/B/requests.json) · [A 提交](results/jsonlines/A/workspace) · [B 提交](results/jsonlines/B/workspace)

## B 组实际走过的路径

| 阶段 | 本次观察 |
|---|---|
| 需求与验收设计 | 规划会话列出合同项与两个交付批次。另一个会话在接触实现前写下 16 个黑盒用例 |
| 第一批实现 | 控制程序执行全部验收，15/16。失败断言尝试读取尚未交付的 `setup.py` |
| 第二批实现 | 同一实现会话收到退出码与真实失败输出，完成打包和剩余交付；同一份验收达到 16/16 |
| 独立审查 | 审查者在快照上检查代码和运行探针，给出 `APPROVE`，并注明环境没有 mypy，严格静态类型检查尚未验证 |
| 冻结 | 条件返工没有触发。程序再验收得到 16/16。审查前后的提交文件内容一致，二者分别外评均为 23/27 |

第一批就实现了包的主体。这里可以观察到反馈和交接确实执行了；`setup.py` 也属于计划中的后续交付，因此无法把补齐打包文件单独归功于验收反馈。[第一次验收](results/jsonlines/B/first-gate.txt) · [第二次验收](results/jsonlines/B/second-gate.txt) · [阶段记录](results/jsonlines/B/stages.json) · [返工决策](results/jsonlines/B/decision.json)

## 课堂演示案例：为什么全绿的验收仍漏了四个外部用例

B 的默认 Writer 测试把输出重新解析成 JSON，再比对对象。把 `{"a":1}` 与 `{"a": 1}` 分别解析，得到的都是同一个字典，所以这条测试会接受两种输出。外部测试逐字符比较默认文本格式，并对二进制流逐字节比较。A、B 的默认 Writer 都省略了冒号后的空格，一处分歧同时造成两个用例失败。B 另有一条精确比较紧凑格式的测试，默认格式恰好没有这一层检查。[B 自拟验收](results/jsonlines/B/acceptance_pilot.py) · [外部失败详情](results/jsonlines/B/grade/pytest.txt)

另外两个共同失分点分别是 Reader 的迭代对象表示和非法 UTF-8 的错误信息。基准要求列表输入的 `repr(reader)` 包含 `wrapping <list at `，非法字节的报错包含 `line is not valid utf-8`。两组都没有满足。两组分别通过离线安装与导入，排除了包无法加载导致这四项失分的解释。[A 外评](results/jsonlines/A/grade/score.json) · [B 外评](results/jsonlines/B/grade/score.json)

把 B 的自拟验收用于参考实现，结果是 14/16。两个失败点分别是对写模式传入 `loads` 时自测预期 `ValueError`，参考实现抛出 `TypeError`，以及自测要求包顶层暴露字符串 `__version__`，参考快照没有该属性。题面确实要求提供版本信息，但测试选择了一个具体接口。参考实现通过全部 27 个外部用例。这个交叉验证说明，模型从题面推导出的断言与基准覆盖的行为存在双向差异。[参考实现外评](results/jsonlines/reference/score.json) · [参考实现交叉验收](results/jsonlines/reference/acceptance-audit.txt)

## 环境、校准与试跑记录

- Mac 使用 arm64 macOS 26.3.1，评分采用 Python 3.10.18 和 pytest 8.4.1。题面、参考实现、原测试等 11 个文件逐个与固定上游提交的 Git blob 哈希核对。参考实现 27/27，空提交对照 0/27。此次使用原生 Python 环境，未运行官方 Linux 容器。[本机复现](README.md) · [来源版本](sources.json)
- 最初选用 `deepseek-v4.1-flash`。A、B 各有一次请求只产生了 11,024 个推理 token 并以 `max-tokens` 结束，未生成可评分交付物。随后统一切换到 `qwen4-max`。默认 DSH 交互式终端在 Mac 隔离环境启动失败，最终两组均使用通过写文件验证的单次 bash 工具。[DeepSeek 启动记录](results/deepseek-startup)
- Qwen 的第一次 B 试跑发现 pytest 从临时目录的父级收集测试，受文件访问限制中断。修复后，同次保留的部分实现实际通过原自拟验收的 38/40。最终 B 从空目录重跑，程序显式固定 pytest 根目录，并给后段审查、返工预留输出额度；A 的模型、指令、工具和总预算没有变化，沿用已冻结提交。试跑数据未并入最终分数或耗时。B 的流程在这道题上调试过，这道题应作为开发样本；正式对比应冻结流程后另选任务。[原错误](results/first-gate-diagnostic/B/first-gate.txt) · [修正后复测](results/first-gate-diagnostic/B/partial-corrected.txt)

重放外部评分和交叉验收：

```sh
.venv/bin/python pilot/grade.py pilot/results/jsonlines A B
.venv/bin/python pilot/audit_acceptance.py pilot/results/jsonlines
```
