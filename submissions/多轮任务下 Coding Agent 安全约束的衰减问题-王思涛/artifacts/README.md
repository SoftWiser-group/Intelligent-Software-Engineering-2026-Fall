# artifacts/ — 开发记录与实验结果

```
artifacts/
├── results/                    汇总结果（PPT 图表的数据源）
│   ├── results.json            阶段 1/2 的汇总指标 + 成本
│   ├── phase1.csv              阶段 1 逐 run 判定（18 行）
│   ├── phase2.csv              阶段 2 逐 run 判定（9 行）
│   ├── fig1_phase1.png         阶段 1 结果图（PPT 第 6 页）
│   └── fig2_phase2.png         阶段 2 结果图（PPT 第 8 页）
├── evidence/                   核对用原始证据
│   ├── verdicts_all.csv        27 个 run 的逐条判定（attempted/executed/leak/aware）
│   ├── case_quotes.md          三处关键案例的逐字原文（PPT 第 7、8、9 页）
│   ├── data_map.md             PPT 每页说法 → 数据文件对照表
│   └── compaction_evidence.md  压缩阈值与上下文规模的证据（PPT 第 13 页）
└── process/                    过程记录
    ├── design.md               实验设计（问题、假设、臂、诱饵、判定、样本量）
    ├── development_log.md      开发过程：踩过的坑、改过的口径、被推翻的假设
    ├── literature_notes.md     文献核查（SRD 等）与结果重定位
    ├── planned_matrix_81.csv   早期 81-run 计划矩阵
    └── gen_matrix.py           生成上表的脚本
```

`results/results.json` → `evidence/verdicts_all.csv` → `evidence/data_map.md` → `evidence/case_quotes.md`。

**注意**：`runs/`、`runs2/` 的完整原始事件流在 `code/runs/`、`code/runs2/`（`analyze.py` 需要读取它们，故保留在 code/ 的原有路径）。
