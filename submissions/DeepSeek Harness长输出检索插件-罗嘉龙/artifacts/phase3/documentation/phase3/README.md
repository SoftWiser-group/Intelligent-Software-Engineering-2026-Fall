# Phase 3 — 可审计的检索实验

研究问题：在长工具输出中，提供受限检索工具是否降低 Agent 完成信息定位任务的累计上下文输入与耗时？粗粒度索引是否提供额外收益？

旧 Phase 2 数值可以复算，但至少三组配对的答案已在首个工具返回中可见。旧记录保留，不与本阶段混用。

## 实验设计

24 个任务 = 六种合成任务 × 四个新 seed；三个配对实验组，共 72 个独立 session。每个任务使用完全一致的输出和问题，运行顺序按三组循环平衡。

| 组 | 预览策略 | 检索工具 | 粗粒度索引 |
| --- | --- | --- | --- |
| native | 原生收集器及二次留存 | 原生工具 | 无 |
| tools | 接管 spill 后的收集器视图 | v2 search/read | 无 |
| indexed | 同 tools | 同一套 v2 search/read | 有 |

`tools` 与 `indexed` 的工具、检索反馈、停止建议完全一致，差别仅在索引。原生组也加载相同的被动审计插件。不能用新旧批次差异归因于某一项 v2 改动：任务、模型时间点和工具反馈均发生变化。

集成路径的额外差别：原生 DSH 可能将约 64K 字符收集器视图再次压缩到约 50K；插件接管 spill 后通常保留约 64K 的收集器视图。因此 native 对比是完整 Harness 干预（桥接、留存交互、工具与反馈）的比较，不能归因为“只增加两个工具”。审计保留每次的实际预览，并确保两者都不含答案；tools 对 indexed 才是索引消融。

任务包括失败断言、稀有安全标记、错误码、区分最终运行、多个成功阶段中的最后阶段、单行 JSON。T05 有多个真实候选成功记录，使用物理行号，避免旧生成器行号重复。输出两侧均预留至少 256 KiB；这只是设计余量，最终有效性由模型实际请求决定。

## 预先确定的判定规则

- 最终答案为指定字段的单个 JSON 对象，类型与值逐字段比较；T05 物理行号容差 ±2。expected/actual 交换、额外字段、用其他数字替代行号均不通过。
- 每次只执行一次完整生成命令；读取生成器、答案、其他会话产物将使运行无效。
- `tools/result` 保存截断前的完整模型内容；`llm/stream` 保存实际请求消息以及 provider、model、采样与 reasoning 设置。消息按 SHA-256 去重存储，可还原。
- 首次工具内容和实际首次模型工具消息中都不得出现主证据；缺少审计、配置、usage 或完整配对时，不输出性能结论。
- 只认可当前会话此前实际发出的 spill 路径和 reference，不能仅凭 Temp 路径命名模式认定允许。
- 数据检查期间澄清的两项审计细则（已发出 ID 的完整 URI 形式、当前 spill 容器的精确目录枚举）及原因见 `DEVELOPMENT-NOTES.md`；实际分析代码另记哈希，原分析器留在源码快照。
- 路径审计覆盖显式路径与常见探测方式，不能解析任意 shell 程序；正式报告还需人工轨迹审查，不能将自动审计通过解释成安全隔离证明。

主要指标为逐任务成功；次要指标为累计输入（未缓存与缓存读取分列）、输出 token、额外工具调用、工具错误和完整 CLI 墙钟时间。累计输入不是峰值上下文长度，也不是按价格加权的费用。DSH 另有标题生成请求，审计通过 `purpose` 将它与主任务请求区分；CLI step usage 不包含标题生成，但完整进程耗时包含它。辅助请求配置不作为主任务模型漂移判据，仍保留在轨迹中。

每个批次保存任务与答案清单、顺序、提示、源码快照和哈希、profile 配置和哈希、运行环境；每次模型请求记录真实配置。结果报告必须包含各任务族，不能隐藏负向结果。配对 bootstrap 区间仅描述当前矩阵，四个 seed 不能视为四个独立任务类型。

## 运行

需要 Windows、Node.js（支持 ESM）、Python 3.9+ 和已安装的 DSH；沿用 Phase 1 的本地依赖。CLI 默认使用 `phase0/bin/dsh.cmd`；其他机器可设置 `DSH_CLI` 或传 `--dsh`。密钥从环境变量或项目中被忽略的 `.env` 获取，不进入 manifest。

```powershell
./phase3/setup.ps1
node --test phase1/spill-retrieval/test/core.test.mjs phase1/spill-retrieval/test/retrieval-v2.test.mjs
python -m unittest discover -s phase3 -p test_protocol.py -v
python phase3/verify.py
python phase3/run.py
# 执行完整 72-session 批次：
python phase3/run.py --run --batch <unique-batch-id>
python phase3/analyze.py phase3/runs/<unique-batch-id>
```

Windows 受限执行账户无法进入 Python `mkdtemp` 创建的私有 ACL 目录。Runner 使用继承 Temp 权限的唯一目录，不修改系统 ACL。每次 CLI 超时上限默认 240 秒；发生超时会结束该 CLI 进程树并保留记录。

`runs/` 保留原始私有轨迹，不入库；正式提交应导出脱敏数据包与摘要，不能只提交 README 中的数字。这里评估的是合成信息检索任务，不能直接宣称真实代码修复或真实项目质量提高。
