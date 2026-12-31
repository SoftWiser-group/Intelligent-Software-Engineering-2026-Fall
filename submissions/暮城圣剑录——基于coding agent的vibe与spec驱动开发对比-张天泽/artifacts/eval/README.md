# 评测材料与复核方法

[课堂汇报第 16–17 页](../../slides/暮城圣剑录.pptx)用 GLM5.4 和 GPT6.2SOL 的评分比较成品质量。盲评记录、选取方法与局限见 [01 评分方法](01_评分方法与协议.md)和 [02 盲评结果](02_盲评结果.md)。

## 需求符合度与修复结果

[PPT 第 18–19 页](../../slides/暮城圣剑录.pptx)对照同一份 `SPEC_v5` 核查 335 条需求。加权符合度为（完全一致数 + 0.5 × 偏差数）÷（335 − 待实测数）。这项审计与十分制盲评分开计算。

| 版本 | 完全一致 | 偏差 | 不符 | 待实测 | 加权符合度 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Vibe v15](../vibe/code/v15/) | 184 | 114 | 36 | 1 | 72.2% |
| [Spec 初版](../spec/code/v1_initial/) | 174 | 135 | 22 | 4 | 73.0% |
| [Spec 修复版](../spec/code/v2_fixed/) | 250 | 76 | 5 | 4 | 87.0% |

Boss 章节共 85 条，完全一致的条目从 5 条增至 61 条。复审保留未重新核查条目的原判定。

## 报告与原始材料

| 复核内容 | 报告 | 依据 |
| --- | --- | --- |
| 匿名处理、顺序与打分规则 | [01 评分方法与协议](01_评分方法与协议.md) | [量规](judging/materials/RUBRIC.md)、[评判员指南](judging/materials/JUDGE_GUIDE.md)、[揭盲记录](audit/blind_key.txt) |
| 两次盲评与均分 | [02 盲评结果](02_盲评结果.md) | [评分 JSON](judging/outputs/)、[汇总表](judging/aggregate_auto.txt) |
| 初版需求核查 | [03 需求符合性审计](03_需求符合性审计.md) | [Spec 逐项记录](audit/spec_game/)、[Vibe 逐项记录](audit/vibe_v15/)、[汇总表](audit/summary_auto.txt) |
| 开发方式对比 | [04 两种方法对比分析](04_两种方法对比分析.md) | [Spec 过程材料](../spec/)、[Vibe 过程材料](../vibe/) |
| 修复范围与遗留问题 | [05 修复轮次核查](05_修复轮次核查.md) | [修复复审明细](audit/spec_fixed/)、[汇总表](audit/spec_fixed/reaudit_summary.txt) |

## 如何查阅实测证据

- 对照 [Game A 实测报告](judging/materials/test_report_A.md)和 [Game B 实测报告](judging/materials/test_report_B.md)，在 [evidence/spec](evidence/spec/) 与 [evidence/vibe](evidence/vibe/) 查找对应文件。两目录合计保留了 19 份实测 JSON，盲评使用每版 21 张截图。
- 两版 Boss 终结截图分别为 [A 的横幅](evidence/spec/12b_boss_death_banner.png)和 [B 的横幅](evidence/vibe/12_boss_death.png)。Spec 目录另有一张 `12_boss_death.png`，来自原精简包，不计入 42 张盲评截图。
- 原盲评包的 [load_A.json](judging/materials/load_A.json) 和 [load_B.json](judging/materials/load_B.json) 已单列。它们与实测目录中的 `load.json` 仅页面标题不同。其余 17 份实测 JSON 与盲评包逐文件一致。
- 历史报告中的 `spec_game` 和 `vibe/v15` 分别对应上表的 Spec 初版和 Vibe v15。交付包名称和历史路径用于说明当时的工作环境。当前提交包只收录选定的评审和过程材料。

## 在本地复核

在解压后的提交包根目录打开 PowerShell。以下两条命令均不调用模型。

**核对 PPT 分数**　脚本读取两份评分 JSON，与第 17 页逐格比较。全部通过时显示 `14/14 scores match`。

```powershell
powershell.exe -NoProfile -File .\artifacts\eval\tools\aggregate_judges.ps1 -VerifySlides
```

**重建匿名输入**　脚本从历史快照和已保存的实测数据生成一份新副本，沿用当时的 A/B 编号，输出到系统临时目录。只将脚本打印的 `evaluation\blind` 文件夹提供给评审。上层目录中的编号对应表和日志会暴露身份。

```powershell
powershell.exe -NoProfile -File .\artifacts\eval\tools\build_blind.ps1
```

如需另请模型评审，请使用[外部评判提示词](judging/外部评判提示词.md)。新结果另存，避免覆盖课堂记录。相同输入下，模型重新判断的结果仍可能变化。重新采集运行数据需另行配置[历史测试脚本](tools/README.md)。
