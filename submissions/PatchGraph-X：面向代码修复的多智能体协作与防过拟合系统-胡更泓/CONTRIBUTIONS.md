# 第五组分工

| 成员 | 主要工作 | 对应成果 |
| --- | --- | --- |
| 胡更泓（组长） | 统筹实验设计与系统集成，负责修复流程调度、检查点策略及材料复核 | [流程调度](code/src/orchestrator.py)、[实验配置](code/experiments/run.py)、[项目说明](README.md) |
| 池训涛 | 负责代码索引和缺陷定位，比较标准 Ochiai 与调用深度加权方案，分析首位命中结果 | [AST 索引](code/src/ast_index.py)、[覆盖统计](code/src/sbfl_cd.py)、[对照实验](artifacts/controls/summary.json) |
| 王彦君 | 负责课堂演讲、开源项目调研整理和案例讲解，说明实验结论与适用范围 | [汇报与逐页讲稿](slides/slides.pptx)第 2、9–16 页、[案例分析](artifacts/README.md) |
| 单子嘉 | 负责基准任务和差分探针，核对候选排序、留出测试及二分查找的失败样例 | [任务集](code/benchmark/hardswe_bench40.py)、[SP-CV](code/src/test_synth_v4.py)、[补充验证](artifacts/search_audit.json) |
