# 组内分工

| 成员 | 主要工作 | 对应成果 |
| --- | --- | --- |
| 沈硕（组长） | 负责选题，发现并定位 RTK 改写 `python -m pytest` 后可能改变测试结果的问题，搭建项目基本框架。 | [问题定位与复现记录](artifacts/README.md)、[受控场景](code/demo.py)、[实验入口](code/verify.py) |
| 苏易 | 负责主要开发工作，修改 RTK 的命令识别和执行逻辑，保留原始 Python 调用及参数，并复用已有的 pytest 输出过滤器。 | [PR #5116 的代码变更](https://github.com/rtk-ai/rtk/pull/5116/files)、[命令识别](https://github.com/Shotsuke/rtk/blob/bed93517a87fd98af7b83ac7c73a764f3ea38213/src/discover/registry.rs)、[pytest 执行与过滤](https://github.com/Shotsuke/rtk/blob/bed93517a87fd98af7b83ac7c73a764f3ea38213/src/cmds/python/pytest_cmd.rs) |
| 徐梓鸣 | 负责测试与结果核对，整理修复前后的对照实验、进程回归测试和工作区兼容性检查结果，制作期末汇报 PPT。 | [逐次实验结果](artifacts/runs.csv)、[回归对照](artifacts/regression.csv)、[工作区测试](artifacts/workspace.csv)、[汇报 PPT](slides/slides.pptx) |
