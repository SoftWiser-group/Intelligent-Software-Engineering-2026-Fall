# Phase 4 — 可操作的稀疏索引

当前状态：充值后以新批次 `holdout-index-v3-20261104-rerun` 完整重跑 36 次会话，三组均为 12/12 正确，并通过完整审计。新索引相对无索引的平均累计输入下降 24.2%、耗时下降 22.9%，但区间仍跨零，不能证明稳定的整体优势。旧的余额不足批次单独留档，未混入统计。详见 `RESULTS.md` 和 `BY-TASK.md`。

动机来自 Phase 3 的负例：粗索引的类别名称不是日志中的字面量（例如 success 类包括 completed），模型可能搜索不存在的类别名；10% 位置桶也没有直接映射到读取窗口。即使第一次检索已获得证据，部分 T05 仍反复猜词。

## 改动与假设

新索引只使用固定通用日志词表，并输出实际出现的字面量 query、全量精确匹配数、末次命中前最多 180 字符的 readOffset。模型可以直接 search 或读取 600 字符窗口。索引不复制命中原文、阶段名、文件名、时长、错误码或物理行号。

出现超过 32 次的高频词不进入索引；最多六个条目，整体限制在 900 字符。没有有用条目时，提示与仅工具组完全相同。例如密集 JSON stage 字段会退回无索引。稀疏条目的 counts 只描述相应字面量，不能当成语义完整性证明。

不改检索工具、原始输出桥接或其余停止提示。v3 通过继承 v2，仅覆盖生成索引通知的方法，以便把新结果归因于索引设计。

## 冻结后的保留集验证

三组分别为 `tools`（无索引）、`coarse`（原 v2 粗索引）、`actionable`（新 v3 索引）。均使用同一套 v2 search/read、桥接、初始收集器视图和实际请求审计。

12 个未用于调试的新任务：六类任务各两个新 seed（10201、10202），共 36 次独立会话；循环平衡组顺序。T05 在 completed、finished、passed、succeeded 中变化，包含多个候选阶段；提示逐字段声明 JSON 类型，时长明确为带 s 的字符串。全部组使用一致的新输出与提示。

指标和成功标准沿用 Phase 3，主比较为 actionable 对 tools，并补充 actionable 对 coarse。发生任何失败、泄漏或访问问题均保留，不按结果挑选任务。不修改既有 Phase 3 的数值；不能跨批次直接比较并声称单个功能消除了退化。两个 seed 和共享模板只能提供小规模保留集证据。

```powershell
node --test --experimental-test-isolation=none phase1/spill-retrieval/test/index-v3.test.mjs
python phase4/verify.py
./phase4/setup.ps1
python phase4/run.py
python phase4/run.py --run --batch <unique-batch-id>
python phase3/analyze.py phase4/runs/<unique-batch-id>
python phase4/report.py phase4/runs/<unique-batch-id>
```

分析复用冻结在 manifest 中的 Phase 3 分析器，三个组同样校验完整工具结果和实际首次模型请求不含主证据、配置一致、配对完整。辅助标题请求单独标记。累计输入包括缓存读取，不直接等同费用。

分析器的样本数量描述已改为从逐次数据计算，避免在两 seed 的验证中沿用旧批次“四 seed”的固定说明；评分和审计算法未改变，实际分析文件有独立哈希。

只有通过本地测试与保留集对照后，才讨论是否推荐索引；不保证新索引必然优于无索引。

首次未完成批次的说明保留在 `INCOMPLETE-20261104.md`；正式重跑期间索引实现、任务和提示均未更改，哈希与原计划一致。新增报告中的模型轮次和无匹配搜索为事后机制诊断，不替代预先确定的指标。
