# 开发记录与实验结果

本目录用于核对汇报中的结论，不需要重新运行项目即可阅读。

```text
artifacts/
├── design/            实验设计文档
│   ├── 实验设计.md        两臂定义、四维权重、中止规则（预注册）
│   └── 复现手册.md        实验执行步骤与口径
├── results/           原始测量与计分结果
│   ├── S1-t1-acceptance.json   规格臂 17 项验收明细
│   ├── S1-t1-scores.json       规格臂四维分与总分
│   ├── V1-t1-acceptance.json   直接臂 17 项验收明细
│   ├── V1-t1-scores.json       直接臂四维分与总分
│   ├── calibration.json        同一版本连测两次的稳定性数据
│   └── 实验结果汇总.md        17 项对照、六维汇总、原始指标
├── figures/           汇报与报告使用的对照图
├── arm-docs/          两臂自述文档
│   ├── SPEC臂-规格说明.md       规格臂在实现前撰写的 SPEC.md
│   ├── SPEC臂-README.md
│   └── VIBE臂-README.md
├── probes/            探针采集的相机矩阵与统计
└── report/            研究报告全文
```

## 图与结论的对应

| 图 | 说明 | 对应 |
| --- | --- | --- |
| `figures/fig-render-compare.png` | 同一相机参数下两臂 0°/9°/18° 的渲染对照（上：规格臂，下：直接臂） | 汇报第 9 页、报告 4.1 |
| `figures/ui-compare.png` | 同尺寸控制面板对照（左：规格臂，右：直接臂） | 汇报第 10 页、报告 4.3 |
| `figures/sheet-spec.png` `figures/sheet-vibe.png` | 旋转 8 帧接触表（每 3° 一帧） | 报告 4.1 补充 |
| `figures/ref-spec.png` `figures/ref-vibe.png` | CPU 参考渲染（深度排序 + alpha 混合） | 报告 4.1 |
| `figures/ref-compare.png` `figures/tri-compare.png` | 渲染结果与参考图的对照 | 参考渲染核验 |
| `figures/zoom-occlusion.png` | 柱体与环交叉处的放大对照 | 遮挡关系核验 |
| `figures/side-pose0.png` | 同机位两臂整体观感对照 | 画面质量 |

## 说明

- 两张 `.ply` 场景文件（各 118 MB）未提交，可由 `code/harness/scene/gen-ply.mjs` 以固定种子重新生成。
- 本组未在仓库中提供学号等个人信息。
