# artifacts

本目录保存项目的**选题调研**与**实验原始数据**；实现和复现命令在 [`../code/`](../code/)，汇报材料在 [`../slides/`](../slides/)，项目概述在 [`../README.md`](../README.md)。

## 目录结构

```text
artifacts/
├── README.md                 本说明
├── docs/                     选题过程
│   ├── 01-选题调研.md        调研材料、统计数据、最终推荐
│   └── 02-候选选题.md        五个候选方向、对比矩阵与推荐依据
└── results/                  实验数据（按阶段命名）
    ├── 01-小规模试跑1-3次/    第一次数据采集试跑，3 次会话
    ├── 02-小规模试跑2-3次/    第二次数据采集试跑，3 次会话
    ├── 03-第一轮实验-30次/    2 任务 × 3 模式 × 5 轮
    ├── 04-第二轮实验-60次/    4 任务 × 3 模式 × 5 轮
    └── 05-最终实验-120次/     8 任务 × 3 模式 × 5 轮，主数据
```

提交仓库的其余部分：

- [README.md](../README.md)：项目简介、复现命令、结果口径；
- [CONTRIBUTIONS.md](../CONTRIBUTIONS.md)：组内分工；
- [slides/slides.pptx](../slides/slides.pptx)：答辩 PPT；
- [code/README.md](../code/README.md)：DSH 插件、faultlib 基准、实验脚本与 Flask 离线检查。

## docs/

| 文件 | 内容 |
|---|---|
| [01-选题调研.md](docs/01-选题调研.md) | 课程约束、DSH 插件生态数据、真实会话浪费统计、选题判断标准与最终推荐 |
| [02-候选选题.md](docs/02-候选选题.md) | R1–R5 候选方向、现有方案差异、实验指标、风险与最终选择 |

## results/

各阶段都包含 `rows.json` 与 `raw/`；`05-最终实验-120次/` 另外包含 `summary.json` 和 `selection-quality.json`。

| 文件 | 说明 |
|---|---|
| `rows.json` | 每次会话一行的结果明细。主要字段：`task`、`mode`、`round`、`session`、`hiddenPass`、`visiblePass`、`verifyCalled`、`verifyLedger`、`verifyResultBytes`、`wallMs`、`usage` |
| `summary.json` | 聚合结果：`protocol`、`totals`、`perMode`、`perTask`、`comparisons`、`selectionQuality`（`05-最终实验-120次`） |
| `raw/r{round}-{task}-{mode}.jsonl` | 该次 headless 会话的原始事件流；同名 `.err` 保留 stderr |
| `selection-quality.json` | 离线选测质量：缺陷版失败集、参考修复 diff、`selected` / `naive` 命中情况（`05-最终实验-120次`） |

### 主数据口径

`05-最终实验-120次/` 是最终口径：

- 8 个任务（`t1`–`t8`）× 3 种模式（`full`、`selected`、`naive`）× 5 轮 = 120 次；
- 每模式 40 次；`rows.json` 中 `hiddenPass`、`visiblePass` 均为判定依据；
- 主要数字：验收 120/120，离线召回 `selected` 8/8、`naive` 6/8，验证字节均值 740 → 98.6 B，验证耗时均值 2890.7 → 136.5 ms，端到端墙钟均值 10.75 → 7.97 s，token 中位 9232 → 9229。

数据为自建 `faultlib` 受控基准（8 个注入缺陷、634 项可见测试）；真实仓库部分只做 Flask 两例的离线召回检查，不把它当作端到端外部验证。
