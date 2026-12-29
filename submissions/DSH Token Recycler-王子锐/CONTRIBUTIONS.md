# 组内分工

| 成员 | 主要工作 | 对应成果 |
| --- | --- | --- |
| 王子锐（组长） | 负责总体架构和开发，实现弹性 4K 阅读、十类工具输出压缩与跨工具证据去重，编写项目文档并完成汇报。 | [阅读压缩](code/dsh_token_recycler/reading/)、[工具处理器](code/dsh_token_recycler/tool_output/handlers/)、[跨工具证据复用](code/dsh-plugin/evidence/)、[架构说明](artifacts/development/architecture.md)、[汇报 PPT](slides/slides.pptx) |
| 林煜佳 | 负责测试与评测，设计测试用例，验证各模块功能，运行配对实验并汇总正确率、证据保留和 token 用量。 | [功能测试](code/tests/)、[样本与评测脚本](code/benchmarks/)、[配对实验结果](artifacts/results.md)、[逐题评分](artifacts/tools/tool-scores.jsonl)、[工作流回放记录](artifacts/evidence/workflows.jsonl) |
| 王乾丞 | 负责回退机制，设计并实现原文保留、回退和回查逻辑，集成 DSH 插件和桌宠。 | [原文存储与恢复](code/dsh_token_recycler/sources.py)、[工具结果回退](code/dsh_token_recycler/tool_output/service.py)、[插件接入](code/dsh-plugin/integration/)、[桌宠](code/dsh-plugin/pet/)、[使用说明](code/docs/desktop-pet.md) |
