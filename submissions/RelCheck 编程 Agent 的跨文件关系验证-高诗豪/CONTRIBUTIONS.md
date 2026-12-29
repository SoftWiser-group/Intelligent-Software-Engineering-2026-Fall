# 组内分工

| 成员 | 主要工作 | 对应成果 |
| --- | --- | --- |
| 高诗豪（组长） | 负责测试，验证预设故障和正常对照，组织基准实验并核对结果。 | [场景测试](code/tests/test_examples.py)、[测试记录](artifacts/checks/)、[实验结果](artifacts/README.md) |
| 萨米尔 | 参与 RelCheck 核心开发，与管裕晨共同实现片段关系管理、变更识别和检查流程。 | [关系模型](code/relcheck/model.py)、[变更识别](code/relcheck/diff.py)、[检查引擎](code/relcheck/engine.py) |
| 谭志勇 | 汇总项目方法、示例和实验对比，整理局限与改进方向，负责期末汇报。 | [汇报 PPT](slides/slides.pptx) 第 2–8 页的方法与示例、第 9–16 页的实验分析和第 18 页的总结 |
| 管裕晨 | 参与 RelCheck 核心开发，与萨米尔共同完成关系检查、命令行操作和工作流集成。 | [检查实现](code/relcheck/checks/)、[命令行入口](code/relcheck/cli.py)、[工作流集成](code/relcheck/integration.py) |

两位开发成员的链接列出共同开发的代表性模块。
