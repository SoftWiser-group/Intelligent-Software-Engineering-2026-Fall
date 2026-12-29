# 日志引用兼容修正（0.1.1）

Phase 5 结束后，根据六次实际参数错误改进工具易用性。模型把完整 `dsh-spill://<ID>` 填进只接受裸 ID 的 reference，导致 spill_read 报 invalid spill reference。

## 修改

- v2/v3 的 spill_search、spill_read 同时接受裸的 32 位小写十六进制 ID 和完整 dsh-spill://<ID>。
- 工具入口只去掉精确协议前缀，再做完整 ID 校验。含路径、查询参数、fragment、重复协议或其他协议的输入仍拒绝。
- 继续通过原有 loadSpill 按调用方 workspace/session 解析，不接受任意文件路径，不改变归属和符号链接检查。
- 两个工具的 reference 参数说明均注明支持两种写法；v2/v3 通知均补全 spill_read 的 reference 使用示例。
- 默认窗口、返回上限、搜索语义和索引算法没有改变。包版本更新为 0.1.1。

## 验证

15 项 Node 测试全部通过，含新增的 URI/ID 结果一致、跨会话/工作目录拒绝、未知引用和畸形 locator 拒绝；既有存储、桥接、检索与索引测试通过。

对原始 Phase 5 保留的会话产物回放六次错误调用：

| 题目 | 工具 | 旧快照 | 当前实现 |
| --- | --- | --- | --- |
| t01-10202 | spill_read | invalid spill reference | 与裸 ID 读取结果一致 |
| t02-10201 | spill_read | invalid spill reference | 与裸 ID 读取结果一致 |
| t02-10202 | spill_read | invalid spill reference | 与裸 ID 读取结果一致 |
| t03-10201 | spill_read | invalid spill reference | 与裸 ID 读取结果一致 |
| t03-10202 | spill_read | invalid spill reference | 与裸 ID 读取结果一致 |
| t04-10201 | spill_read | invalid spill reference | 与裸 ID 读取结果一致 |

回放使用原调用参数、workspace、sessionId 和原日志。先调用 Phase 5 冻结源码，确认原错误，再调用当前实现，逐字比较其结果和裸 ID 结果。没有请求模型，也没有修改历史日志、评分、token 或报告。

```powershell
node --test --experimental-test-isolation=none phase1/spill-retrieval/test/core.test.mjs phase1/spill-retrieval/test/retrieval-v2.test.mjs phase1/spill-retrieval/test/index-v3.test.mjs
node phase1/spill-retrieval/replay-reference-fix.mjs phase5/runs/samebatch-final-20261104
```

## 版本与结果边界

项目 DSH 配置通过 junction 指向源码，下次启动使用 v2/v3 的作业会话会加载本次修正。日常桌面版配置未因此改变。

旧 Phase 3/4/5 数字描述修正前源码，冻结快照和提交 ZIP 保持不变。回放只证明六次参数错误已可被兼容，不能据此扣减原实验 token 或推导新的整批平均收益。若重新测量模型表现，须使用新批次并同时更新各对照组。
