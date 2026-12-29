# 架构与原文恢复

Python 包负责选取和打包文本，JavaScript ESM 插件接入 Cordis、调用 Python，并判断历史工具结果是否仍然对当前模型请求可见。阅读、单次输出压缩都能从 CLI 独立运行；跨轮去重依赖 DSH 的会话和请求事件。

## 入口与依赖

| 模块 | 职责 |
| --- | --- |
| Python CLI、分词、原文库 | `cli.py` 处理 `read`、`tool`、`restore`、`count-views`；`tokens.py` 加载包内 tokenizer；`sources.py` 保存并按范围恢复原始输入。[源码](../../code/dsh_token_recycler/) |
| 阅读压缩 | `passages.py` 切分原文，`lexical.py`、`structure.py` 计算相关性及结构约束，`pairs.py` 生成关联原文对。`elastic.py` 选择证据，`packing.py` 以最终 JSON 的 token 数约束预算。[源码](../../code/dsh_token_recycler/reading/) |
| 工具输出压缩 | `routing.py` 分类，`service.py` 调用一种处理器并复核预算和退出状态，`packing.py` 为多个处理器选择预算可容纳的行。十类处理器均在 `handlers/`。[源码](../../code/dsh_token_recycler/tool_output/) |
| 插件注册 | `index.mjs` 组装服务，`config.mjs` 处理配置，`bridge.mjs` 调用指定的 Python 解释器并传播取消、超时和计数结果。[源码](../../code/dsh-plugin/) |
| 工具接入 | `reading-tool.mjs` 绑定允许读取的文件并注册阅读工具。`tool-output.mjs` 按白名单处理最终展示文本。[源码](../../code/dsh-plugin/integration/) |
| 压缩桌宠 | `pet/receipts.mjs` 去重并汇总回执，`desktop.mjs` 管理 Electron 子进程与 IPC。`pet/banter/` 持有互动额度，在宿主端执行可选的 DSH 搜索、素材缓存及独立模型生成。`pet/window/` 负责手势、菜单和本地比例偏好。角色素材位于 `pet/assets/`。[源码](../../code/dsh-plugin/pet/) |
| 证据去重 | `sources.mjs` 核对实际展示的行，`ledger.mjs` 将证据绑定到会话及工具消息，`project.mjs` 计算可引用区间，`request.mjs` 在模型请求发出前复核，`force-read.mjs` 提供按区间重读的协议。[源码](../../code/dsh-plugin/evidence/) |

## 阅读输入压缩

1. DSH 通过 `compress_reading` 提交已登记的文档 ID、问题和可选的选项。插件校验文件身份与大小，读取 UTF-8 原文并交给 Python。
2. Python 切分带原文坐标的片段，结合词法排名、标题、定义等结构关系组成基础证据包，其中规则核心最多 3,072 token。
3. 在保护核心的条件下尝试关联原文对，按额外覆盖收益使用剩余预算。常规补充槽为 1,024 token，核心较小时可借用剩余空间。最终紧凑 JSON 最多 4,096 token。
4. 模型收到原文片段及其 Unicode 字符区间 `[start, end)`，每个片段满足 `text == source[start:end]`。收据单独记录核心、补充和最终证据的 token。

## 单次工具输出压缩

工具完成后，插件检查工具名、调用层级、执行状态及渲染结果。只有白名单内、成功且含一个文本块的顶层调用进入 Python。插件保留结构化的 `value`，并尊重先前策略已产生的替换。PTC 等程序化内部调用继续使用原始结果；命令返回非零退出码也可能是有价值的诊断内容。

Python 先保存收到的原始文本，再依据工具名、调用参数和文本格式选择一个处理器。输入已在预算内就原样展示。对于超预算输入，处理器生成候选，服务层把退出状态等必要信息加回，用同一个 tokenizer 对完整视图重新计数。只有比原文短且满足预算才接受普通压缩视图。

默认回退模式 `original` 在无安全视图时返回完整输入。选择 `reference` 后，可以用记录在原文库中的定位符代替超预算结果。定位符和必要退出状态也必须放得下。上游截短或回查提示、DSH 网页信任提示等受保护内容可能导致结果继续超额。DSH 工具执行或压缩器故障时保留原有结果。工具收据记录最终原因和是否超预算。

规则设计参考了 Headroom 的搜索、日志、diff 和结构化记录选择，RTK 的目录、测试、Git 和构建输出解析，以及 Caveman 的终端和正文提取。本项目以独立的 Python 处理器实现这些思路，并用自己的预算校验决定是否采用候选。[Headroom](https://github.com/headroomlabs-ai/headroom/blob/main/docs/content/docs/text-and-logs.mdx) · [RTK](https://github.com/rtk-ai/rtk/tree/develop/src/cmds) · [Caveman](https://github.com/JuliusBrussee/caveman/tree/main/engine/compressors)

## 跨工具证据去重

例如，`grep` 的最终结果显示某文件第 20–25 行，后续 `read` 请求第 18–30 行。只有同一文件版本中，确实逐字展示过的完整行才能被引用。第 18–19 行和第 26–30 行照常展示。短引用的来源留在同一个请求中，便于模型直接查对。

1. **登记来源。** 插件核对工具执行前后的文件版本。`read` 还需同文件的读取观察事件；`grep` 取原生匹配与最终渲染文本的交集，目录搜索首次遇到缺少执行前版本的文件时跳过；4K 阅读按同次读取原文的字符区间验证完整行。未展示行、截断行、来源不明和版本变动均不足以作为证据。每项登记绑定会话、助手发起调用的消息与实际工具结果，淘汰后可以重新展示原文。
2. **选取区间。** 后续原生 `read` 逐行匹配同文件、版本、坐标和原文。在保留路径、顺序、新增行和尾注后，只有最终视图的 token 确实减少才折叠。并行同批的结果不能互相作证，短引用也不能作为下次折叠的原文来源。
3. **发送前复核。** 如果 DSH 在计算折叠后压缩了上下文，来源可能已经消失。插件在模型请求边界复核，发现失效引用时拦下该请求，从完整工具结果重建。在带有折叠事件的历史节点派生新会话时，同样可以恢复原文。

`phase=planned` 表示一次请求组装决策，`netSaved` 已扣除引用文字。要统计整轮输入还需计入新增工具定义、重读交互及历史消息。DSH 会将临时展示和恢复写入会话事件，长会话可能增加事件文件大小与本地计数耗时。区间处理及可见性判断可参照以下项目。[dsh-file-mount](https://github.com/acefun29/dsh-file-mount) · [pi-jev-context](https://github.com/Nyarlathoteppppp/pi-jev-context)

## 两种原文恢复

| 需要的内容 | 入口 | 数据来源与使用方式 |
| --- | --- | --- |
| 当时工具返回的原始输入 | `dsh-token-recycler restore SOURCE_ID --store …` | SHA-256 定位保存的 UTF-8 文本。`--lines 6:12` 指从 1 开始的闭区间；`--chars START:END` 指从 0 开始、终点不含的字符区间；`--pointer /jobs/3` 取保存 JSON 的指定位置。若上游工具已截短，使用上游附带的回查位置。 |
| 某文件当前的指定行 | `force_evidence_read`，随后调用原生 `read` | `shadow` 或 `'on'` 模式下提交 `{"file_path":"src/app.py","start":30,"end":45}`，再按返回参数用相同路径、`offset=30`、`limit=16` 调用 `read`。最新登记的区间只对该会话的下一次匹配读取生效，原生权限和行长、字节限制继续适用。 |

编辑文件后，历史输出和当前行内容可能不同。原文库的内容哈希指向一份快照，证据登记还需要当前文件版本与可见消息作为依据。

[安装与配置](../../code/README.md) · [测试与评测](../../code/docs/evaluation.md)
