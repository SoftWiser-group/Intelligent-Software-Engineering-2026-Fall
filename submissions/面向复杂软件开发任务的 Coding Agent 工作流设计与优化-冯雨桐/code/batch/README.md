# 六题多模型 A/B 实验

本批次评测 retrying、markdownify、schedule-master、box、dbutils、more-Itertools，共 1,156 项参考测试。A 组自主规划和交付，B 组执行六阶段、四角色工作流。各组从独立空工作区开始，使用相同的配置预算。流程见[工作流设计](../pilot/README.md)，任务配置和参考校准分别见 [tasks.json](tasks.json) 与 [calibration.json](calibration.json)。

## 输入与环境

[固定输入](../.batch-inputs/experiment/)包含题面、参考代码、外部测试和许可证。题面来自 NL2RepoBench 提交 `781a1da1ee41fb8edb0bed22f586d69111610edf`；参考快照记录使用 Harbor 提交 `37db108843a49bb31a592e37a75e2c40dc3f9749`。more-Itertools 的参考与测试输入来自官方镜像 1.0 的层 `ce691fa2` 和 `083fca0b`，其中一项按 Python 版本跳过，评分分母为 682。

评分环境使用 Python 3.10.18 和[评分依赖](requirements-mac.txt)，控制环境使用 Python 3.12.16 和 [SDK 依赖](../pilot/sdk-requirements.txt)。安装与复评命令见[项目说明](../../README.md)。

## 执行与计分

[supervise.py](supervise.py)读取任务配置，组织 A/B 运行，并将进度和新结果写入 `batch/run/`。程序按参考用例 ID 计分，失败、缺失和超时均不得分；离线安装检查另行记录。more-Itertools 的中断用例由 [regrade_interrupted.py](regrade_interrupted.py)复评。

`SSE_MODEL` 指定模型路由。GPT 使用 Responses 接口，其余模型使用 Messages 接口。模型标识的核查情况见[材料审查](../../artifacts/audit/REVIEW.md)。

已有实验的分数、代码和逐用例记录分别保存在[分数表](../../artifacts/batch/scores.csv)和[冻结提交](../../artifacts/batch/frozen/)中，汇总结果见[实验报告](../../artifacts/batch/REPORT.md)。
