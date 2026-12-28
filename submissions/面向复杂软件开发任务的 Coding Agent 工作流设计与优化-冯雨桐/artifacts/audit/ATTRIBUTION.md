# 来源与材料归属

## 版本记录

| 材料 | 来源 |
| --- | --- |
| 工作流与实验归档 | 代码版本和本次修改见 [SOURCE.json](../SOURCE.json) |
| 题面与基准元数据 | [NL2RepoBench 固定提交](https://github.com/multimodal-art-projection/NL2RepoBench/tree/781a1da1ee41fb8edb0bed22f586d69111610edf) |
| 部分参考代码与测试 | [Harbor 固定快照](https://github.com/harbor-framework/harbor-datasets/tree/37db108843a49bb31a592e37a75e2c40dc3f9749) |
| more-Itertools 镜像输入 | 镜像层记录见 [batch/README.md](../../code/batch/README.md) |
| DSH 运行时及 SDK | 版本见 [sdk-requirements.txt](../../code/pilot/sdk-requirements.txt) |

NL2RepoBench 和 Harbor 的固定提交已通过 GitHub API 核对。题面指纹保存在任务配置中；more-Itertools 镜像层沿用实验归档记录，本次未重新下载核验。

## 文件归属

`code/.batch-inputs/experiment/reference/` 和 jsonlines 参考目录保存第三方源码、测试及许可证。六个参考包均保留了许可证和原作者信息。

`artifacts/batch/frozen/` 和 `code/pilot/results/` 下的工作区保存模型生成的被测项目。小组承担工作流设计、代码与实验组织，具体分工见 [CONTRIBUTIONS.md](../../CONTRIBUTIONS.md)。

统计核对脚本、材料索引和审查说明用于复核实验结果。原始评分作为计算输入保留，汇总表由脚本生成。
