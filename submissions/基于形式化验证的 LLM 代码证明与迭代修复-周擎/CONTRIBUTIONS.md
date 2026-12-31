# 组内分工


| 成员 | 主要工作 | 对应成果 |
| --- | --- | --- |
| 周擎（组长） | 设计三项评估任务，整理题目、C 程序和功能规约，确定评测输入和输出。 | [题目与规约](code/data/)、[规约解析](code/contracts.py) |
| 任春磊   | 实现 C 到 Boogie 的翻译和证明检查，提取失败位置，回放反例并筛选相关变量，设计修复反馈。 | [翻译器](code/translator.py)、[验证与反例处理](code/verification.py)、[手工证明记录](artifacts/manual.tsv) |
| 王柏棋 | 组织独立采样和迭代修复对照，整理测试用例，核对通过率和提升幅度，制作汇报图表。 | [评测入口](code/evaluate.py)、[测试驱动](code/codegen.py)、[生成与修复结果](artifacts/results.csv)、[汇报 PPT](slides/slides.pptx) |
