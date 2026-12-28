# 开发记录与实验结果

下表按[期末汇报 PPT](../slides/slides.pptx)的放映顺序排列，答疑备查为第 12–15 页。项目仓库的链接均指向固定版本或对应开发提交。

| PPT 页码 | 核对内容 | 记录与证据 |
| --- | --- | --- |
| 3–4 | 静态分析和业务讲解 | [调用解析实现](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/how2trust/analyzer.py) · [第 71 行调用点](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/how2trust/collaboration.py#L68-L71) · [讲解校验](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/how2trust/semantics.py) |
| 5–6、15 | 分块、按阶段复用和调用条件变化 | [分块与缓存设计](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/docs/代码分块与增量缓存教程.md) · [近处分支和远处提前退出用例](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/tests/test_incremental_semantics.py#L108-L162) |
| 7 | 两个仓库的增量生成实验 | [改动前后和请求计数](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/docs/答辩/历史版本/How2Trust-答辩缓存实测.json) · [GraphRAG 逐批复用日志](graphrag-replay.txt) |
| 8–9 | CodeWikiBench 的六个领域、56 项判读 | [分项成绩及 8 项证据缺口](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/examples/graphrag-a398cc38/README.md) · [评分与证据明细](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/examples/graphrag-a398cc38/scores.json) |
| 10 | PyCG 调用对精确率与召回率 | [112 个用例的结果](pycg-results.json) · [历次评测与失败原因](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/docs/首轮源码架构评测.md) |
| 12–13 | Scrapy 调用条件、类关系与模块协作 | [Scrapy 的五个调用点](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/docs/首轮源码架构评测.md) · [Discussion 持有 Snapshot](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/how2trust/discussion.py#L297-L301) · [GraphRAG 离线图](https://github.com/Ykujico55/ProductGrapher/tree/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/examples/graphrag-a398cc38) |
| 14 | 两个业务组共用审计函数时，归并还需要哪些证据 | [库存归并用例](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/tests/test_capability_domains.py#L93-L133) · [全量回归日志](tests.txt) |

## 第 7 页的三次改动

| 对象和改动 | 观察结果 | 统计范围 |
| --- | --- | --- |
| GraphRAG 只新增测试文件 | 复用 125/125 批，新增 0 次模型请求，生成 991 项讲解 | 使用已保存的 DeepSeek 响应重放，日志末尾记录总数 |
| GraphRAG 将排序参数 `reverse=True` 改为 `False` | 命中 124/125 批，待发送正文从 2,851,109 降到 38,665 字符，减少 98.64% | 只统计初读阶段 |
| python-dotenv 1.1.1 调换环境变量判断顺序 | 请求从 14 次降到 2 次，输入从 208,521 降到 58,569 字符，减少 71.91% | 使用本地模拟模型记录全流程请求，修改后仅需一次初读、一次复核 |

两个百分比分别按各自的输入字符数计算，不能直接换算为模型费用。完整测量值保留在[缓存记录](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/docs/答辩/历史版本/How2Trust-答辩缓存实测.json)中。

## 第 8–10 页的评测口径

**业务讲解覆盖度。** DeepSeek Flash 为 [GraphRAG 固定提交](https://github.com/microsoft/graphrag/tree/a398cc38bb75c17ee37894f2f2a751e2231d9347)生成业务图，Codex 根据图中可见的讲解逐项判读。配置与工作流覆盖 9/9 项，可视化与分析覆盖 1/2 项。图中能找到 GraphML 导出和社区上色的说明，但缺少在 Gephi 中分析网络的操作依据。48 项得分经层级加权后为 82.59/100。下载项目后打开 `examples/graphrag-a398cc38/scorecard.html` 可查看每条判读和对应源码。

**静态调用对。** [补全构造、装饰器等调用解析](https://github.com/Ykujico55/ProductGrapher/commit/eff902d85291d68c3331c4dc4f96d1e6927df66b)后，命中数由 162 增至 206。第 10 页采用更新后的结果，精确率为 206/224 = 91.96%，召回率为 206/254 = 81.10%。逐例结果中有 18 个参考外预测和 48 个漏检。例如 `lambdas/call` 漏掉了从 `main` 到 `main.<lambda1>` 的调用。

## 测试记录

[python-dotenv 功能测试与复测记录](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/examples/python-dotenv-1.1.1/试跑记录.md)对比了同一版本源码在修复前后的分析结果。修复后，工作台补全了原先遗漏的 3 处调用关系。记录还对照命令行的实际输出，列出了业务讲解中对空字符串和无值键的处理偏差。

[复现说明](../code/README.md)列出了数据版本、命令和测试样例换行处理方法。[测试日志](tests.txt)保留 196 个用例的执行结果，已去除末尾两行本机临时文件路径。
