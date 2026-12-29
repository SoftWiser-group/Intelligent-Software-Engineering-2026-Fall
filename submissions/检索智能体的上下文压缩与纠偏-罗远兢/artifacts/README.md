# 开发记录与实验结果

[中文实验报告](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/实验报告.md)　[报告 PDF](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/output/pdf/检索引导插件实验报告.pdf)　[课堂汇报](../slides/slides.pptx)　[复算方法](../code/README.md)

## 按汇报页码查证

| PPT 页码 | 核对内容 | 数据和记录 |
| --- | --- | --- |
| 2–3、7 | 剧集案例对应题号 886。原版搜索 21 次，其中 8 次无新增文档。改进版搜索 8 次，打开 2 篇标注相关正文。 | [原版检索诊断](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v18/stages/confirmation/diagnostics.json) 中的 `questions.886.official`、[改进版证据统计](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/evidence.json) 中的 `rows.886` |
| 4–6 | 4,043 次工具返回中有 3,693 次发生变化。逐条累计字节数减少 67.8%。 | [压缩前后字节与提醒次数](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/behavior.json)、[开发设计与前期验证](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/docs/guided-v2/README.md) |
| 8–9 | 两批题号互斥。每题每种设置独立作答一次。原版答卷沿用历史记录。 | [题目划分](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v18/study.json)、[120 题方案](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/plan.json)、[24 题方案](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v21/plan.json)、[评审核对流程](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/research/guided120/README.md) |
| 10–11 | 120 题中 110 题更便宜。总费用约少 11.27 元，其中输入费约少 11.17 元。 | [逐题表](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/paper/逐题结果.md)、[完整精度 CSV](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/paper/pairs.csv)、[配对统计](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/paper/summary.json)、[单题费用差](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/paper/costs.svg) |
| 12 | 24 题开启和隐藏常规提醒均答对 17 题。显示组比隐藏组少搜索 222 次。 | [消融报告](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v21/README.md)、[逐题表](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v21/逐题结果.md)、[完整精度 CSV](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v21/pairs.csv)、[消融统计](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v21/summary.json) |
| 13 | 至少打开过一篇相关正文的题数从 66 增至 74。 | [相关文档核对](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/evidence.json)、[累计答对数与轮次](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/paper/rounds.svg) |

## 怎样解读两项结果

**整套插件。** 120 题中，51 题两组都对，45 题都错，14 题只有改进版答对，10 题只有原版答对。正确率净增 3.33 个百分点，双侧精确 McNemar 检验 p = 0.5413。节费率为 63.9%，配对重抽样 95% 区间为 58.0% 至 68.6%。原版一次网关中断缺少用量回执，采用其已知费用下界。费用包含答错题的作答支出，不含评审和本地设备成本。

原版和改进版分批运行，既有结果曾影响方法设计。这批同题复测无法证明新题上的正确率非劣。[完整三组分析](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/README.md)同时披露了与组内前期版本 `contrast` 的比较。相对该版本的节费率为 16.0%，没有达到预设门槛。

**单独开关提醒。** 另外 24 题中，开启后有 11 题更便宜、13 题更贵。总费用从 1.69037 元降至 1.23778 元，节费率为 26.8%，95% 区间为 −2.4% 至 45.5%。两组均保留压缩和提交保护，无法据此单独估算压缩的贡献。

**失败案例。** 消融第 944 题在隐藏提醒时 11 轮答对，显示提醒时用了 23 轮仍答错。第 948 和 253 题则显著缩短，合计贡献净节省的 79.1%。两组独立采样，单题差异不足以确定因果。

## 开发过程

[原生插件改进记录](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/docs/guided-v2/README.md)说明了如何处理重复片段、保留回读入口并调整提醒时机。开发期 32 题单独记录，未计入课堂的 120 题或 24 题结果。[核账与回放](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/replay.json)记录了对改进版 2,150 次决策的核对。[消融续跑方案](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v21/continuation.json)说明了中途暂停后如何保留已有答卷，[消融核账](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v21/closure.json)给出 48 份答卷的用量汇总。
