# 组内分工

| 成员 | 主要工作 | 对应成果 |
| --- | --- | --- |
| 向金城（组长） | 统筹方案设计与模块集成，开发实验复现和结果核验脚本，检查记录是否完整，复算日志 token 并重测已保存的修复。 | [复现实验](code/verify.py)、[归档核验](code/evidence.py)、[接口与数据校验测试](code/tests/test_public_interface.py)、[复核记录](artifacts/verification.txt) |
| 谷东田 | 开发 pytest 日志压缩器和命令行工具，实现失败段提取、关键词评分、预算控制与按编号回读，测试异常日志和预算边界。 | [压缩器](code/compressor.py)、[命令行工具](code/inspect_log.py)、[压缩器测试](code/tests/test_compressor.py)、[筛选结果](code/results/offline/paired.json) |
| 杨天奇 | 设计购物车与预约业务的对照实验，开发离线回放、预算分析和绘图脚本，分析关键词缺失、同分和误导时的选择结果。 | [购物车实验](code/experiment.py)、[预约实验](code/booking_study.py)、[图表生成](code/plot_results.py)、[实验数据](code/results/offline/) |
| 王山岚 | 开发 Agent 试修工具和 mini-SWE-agent 接入检查，测试缓存回读与代码修改范围，整理试修案例，制作汇报 PPT 并担任期末汇报主讲。 | [试修工具](code/agent_pilot.py)、[接入检查](code/harness_check.py)、[试修流程测试](code/tests/test_pilot.py)、[试修记录](code/results/pilot/sessions.json)、[期末汇报 PPT](slides/slides.pptx) |
