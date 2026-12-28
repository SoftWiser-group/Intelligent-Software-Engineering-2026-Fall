# 开发记录与实验结果

本目录保存六题、七模型的评分材料。PPT 主结果使用 Sol、Astra 和 DeepSeek，补充表加入 Opus 和 Qwen。下表对应各项展示内容及原始记录。

| 文件 | 内容 |
| --- | --- |
| [ppt/ppt-model-summary.csv](ppt/ppt-model-summary.csv) | PPT 第 12 页：五模型六题均值 |
| [ppt/ppt-main-summary.json](ppt/ppt-main-summary.json) | PPT 第 5 页：18 对，A 70.17%、B 71.14%，B−A +0.96 个百分点；B 胜 8 对、平 2 对、负 8 对 |
| [ppt/ppt-selected-scores.csv](ppt/ppt-selected-scores.csv) | 五模型六题的 60 份分数、运行状态和用量 |
| [batch/scores.csv](batch/scores.csv) | 84 次配置运行，其中 80 次取得评分；缺分为空，零分为 0 |
| [batch/REPORT.md](batch/REPORT.md) | 七模型六题的汇总结果、计分规则和分析 |
| [batch/frozen/](batch/frozen/) | 80 份已评分提交的 `workspace/` 和 `score.json` |
| [SOURCE.json](SOURCE.json) | 源码版本、目录结构和修改记录 |

在小组根目录运行 `python3 code/summarize_results.py`，即可复算 PPT 汇总表。输出目录为 `artifacts/recomputed/`。

## 案例索引

| PPT 内容 | 对应材料 |
| --- | --- |
| 第 2–3 页：工作流 | [设计说明](../code/pilot/README.md)、[角色指令与实现](../code/pilot/workflow.py) |
| 第 7 页：DBUtils | [Sol A](batch/frozen/gpt-6.2-sol/dbutils/A/score.json)、[Sol B](batch/frozen/gpt-6.2-sol/dbutils/B/score.json)，37/140 → 71/140 |
| 第 8 页：retrying | [Sol A](batch/frozen/gpt-6.2-sol/retrying/A/score.json)、[Sol B](batch/frozen/gpt-6.2-sol/retrying/B/score.json)，22/23 → 23/23 |
| 第 9 页：box | [Astra A](batch/frozen/gpt-6.2-astra/box/A/score.json)、[Astra B](batch/frozen/gpt-6.2-astra/box/B/score.json) |
| 第 10 页：jsonlines | [试验报告](../code/pilot/RESULTS.md)、[第一次验收](../code/pilot/results/jsonlines/B/first-gate.txt)、[第二次验收](../code/pilot/results/jsonlines/B/second-gate.txt)、[参考实现交叉验收](../code/pilot/results/jsonlines/reference/acceptance-audit.txt) |
| 开发过程 | [阶段输入输出与耗时](../code/pilot/results/jsonlines/B/stages.json)、[独立审查记录](../code/pilot/results/jsonlines/B/independent-review-tools.json)、[返工决定](../code/pilot/results/jsonlines/B/decision.json) |
| 生成开销 | 分数表的 `requests`、`wall_seconds`、`status` 字段，以及 jsonlines 的[逐请求记录](../code/pilot/results/jsonlines/B/requests.json) |

复评和验收程序需要读取 jsonlines 的工作区及记录，因此这些文件保留在 `code/pilot/results/`。空提交目录用 `.gitkeep` 保存；五处 `.gitattributes` 用于保留批处理文件的换行格式。具体路径见 `SOURCE.json`。

## 核查记录

[材料审查](audit/REVIEW.md)记录数据核对结果和 PPT 修订项，[统计表](audit/cohorts.csv)与[配对清单](audit/pair-inclusion.csv)列出计算范围，[来源说明](audit/ATTRIBUTION.md)说明各类材料的归属。
