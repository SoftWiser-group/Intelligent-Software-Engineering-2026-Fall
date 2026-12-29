# 代码与运行配置

本目录包含复现实验所需的全部源码、提示词与评测脚本。**场景 `.ply` 文件与 `node_modules` 未随仓库提交**，按根目录 README 的步骤重新生成与安装。

```text
code/
├── task/                 两臂共用的任务输入
│   ├── BRIEF.md            任务简报（逐字一致）
│   └── prompts/
│       ├── SPEC.md         规格臂的派发提示词
│       └── VIBE.md         直接臂的派发提示词（与 SPEC 仅「工作方式」一段不同）
├── arms/
│   ├── spec-arm/         规格臂的最终产物（t1 快照）
│   └── vibe-arm/         直接臂的最终产物（t1 快照）
├── harness/
│   ├── acceptance/run.mjs  17 项自动化验收（headless Chrome + CDP）
│   ├── baseline/           两臂共用的起始脚手架
│   └── scene/gen-ply.mjs   场景生成器（gallery / rings，各 50 万高斯）
├── eval/                 评测与观测脚本
│   ├── score.mjs           17 项验收 + 四维加权 → 0–100 总分
│   ├── gate.mjs            中止规则判定
│   ├── calibrate.mjs       仪器稳定性（同一版本连测两次）
│   ├── probe.mjs           相机控制与旋转序列探针
│   ├── pose0.mjs           抓取带相机矩阵的单帧（供参考渲染对齐）
│   ├── ref.py              3DGS 参考渲染器（CPU、深度排序 + alpha 混合）
│   ├── compare_ref.py / compare_ref2.py   与参考图的对照
│   ├── analyze_probe.py    探针统计
│   ├── make_sheet.py / make_ui.py         对照图拼接
│   └── wheelcheck.mjs      滚轮缩放是否改变相机位置
└── tools/
    ├── run.mjs             prepare / freeze / evaluate / gate 运行器
    ├── make_fig.py         生成汇报中的两臂渲染对照图
    ├── build_deck.py       生成汇报 PPT
    └── build_report.py     生成研究报告
```

## 运行说明

- 评测脚本的依赖：Node.js ≥ 22（`fetch` / `WebSocket` 全局可用）、Chrome 或 Edge。
- 参考渲染与图像指标需要 Python 3.12 + `numpy` + `Pillow`。
- `tools/run.mjs` 中的 `ROOT` 默认为原实验工作区，可用环境变量覆盖：`EXP_ROOT=<路径> node tools/run.mjs ...`。
- 两臂的 `README.md`、`SPEC.md`（规格臂）记录了各自的实现取舍；`arms/*/tools/` 是两臂自带的验收与截图脚本，可用于单独复核。
- 评测脚本只读地驱动页面，不修改被测代码；两臂的 `public/scenes/*.ply` 与 `server.mjs` 冻结未改。
