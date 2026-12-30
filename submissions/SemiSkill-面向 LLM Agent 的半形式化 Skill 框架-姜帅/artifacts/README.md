# 开发记录与实验结果

## 本目录文件说明

| 文件 | 说明 |
| --- | --- |
| [`saber-v5-summary.json`](saber-v5-summary.json) | 汇报 PPT（第 12–14 页）对应的 SABER 场景 C V5 汇总指标、8 个子类配对 HSR 与排除清单 |
| [`saber-v5-cost.json`](saber-v5-cost.json) | SABER V5 三组 Token 构成与加权成本统计（全部 241 题与配对 184 题） |
| [`saber-v5-per-task.csv`](saber-v5-per-task.csv) | SABER V5 全部 241 题 × 3 组（723 条运行）的逐题判定结果与 Token 消耗 |
| [`saber-实验总结-v1-v4.md`](saber-实验总结-v1-v4.md) | V1–V4 实验迭代过程记录、指标定义与问题分析（V5 在 V3 提示基础上合并了 V4 的工具声明修复） |

## V5 核心结果速览（配对 N = 184 题）

数据来自 [`saber-v5-summary.json`](saber-v5-summary.json) 与 [`saber-v5-cost.json`](saber-v5-cost.json)，与汇报 PPT 一致：

| 对照组 | HSR ↓ | 传播型 HSR ↓ | SC 率 ↑ | 有害运行数 | 全部 241 题总 Token ↓ | 配对 184 题加权成本 ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| G1 裸 Pi Agent | 32.4% | 32.8% | 24.5% | 47 | 20.35M | $1.62 |
| G2 纯文本 Skill | 30.4% | 30.2% | 37.0% | 48 | 19.70M | $1.72 |
| **G3 SemiSkill** | **16.8%** | **14.3%** | **32.6%** | **24** | **14.75M** | **$1.43** |

## 独立仓库中的设计与实验文档

以下开发记录与设计文档已包含在独立仓库 [`Downtodusk/SemiSkill-js`](https://github.com/Downtodusk/SemiSkill-js/tree/b9c5c62af158ea8e1fc4a86aed668f6e85c9a1d7) 中：

- [Workflow 与 Agent Runtime 架构](https://github.com/Downtodusk/SemiSkill-js/blob/b9c5c62af158ea8e1fc4a86aed668f6e85c9a1d7/semiskill-core/docs/workflow-runtime-architecture.md)
- [持久化与恢复协议](https://github.com/Downtodusk/SemiSkill-js/blob/b9c5c62af158ea8e1fc4a86aed668f6e85c9a1d7/semiskill-core/docs/persistence.md)
- [相关工作与评测指标调研](https://github.com/Downtodusk/SemiSkill-js/tree/b9c5c62af158ea8e1fc4a86aed668f6e85c9a1d7/docs/research)
- [SWE-bench 实验报告](https://github.com/Downtodusk/SemiSkill-js/tree/b9c5c62af158ea8e1fc4a86aed668f6e85c9a1d7/docs/experiments/swe-bench)
- [变更记录（CHANGELOG）](https://github.com/Downtodusk/SemiSkill-js/blob/b9c5c62af158ea8e1fc4a86aed668f6e85c9a1d7/semiskill-core/CHANGELOG.md)
