# 开发记录与实验结果索引

为避免重复提交同一文件并保证离线复现脚本可直接运行，原始实验轨迹、评估报告与演示文件保留在 `code/` 的原有路径下；本目录提供技术报告 Word 版及全部核对材料的统一索引。

## 技术报告

- [问界 AskBound 项目报告.docx](问界%20AskBound%20项目报告.docx)（8 页 Word 版，与 [code/docs/REPORT.md](../code/docs/REPORT.md) 正文一致）

## 主实验材料（36 任务 × 5 组 = 180 次运行 + 12 次旧版测速对照）

- [运行清单与任务哈希](../code/results/optimized-36/manifest.json)
- [完整汇总与配对比较](../code/results/optimized-36/summary.json)
- [逐任务运行轨迹目录](../code/results/optimized-36/)
- [性能与安全评估说明](../code/PERFORMANCE.md)

## 补充评估与提交轨迹复评

- [36 任务边界复评结果](../code/results/boundary-rescore-36.json)
- [明确 vs 省略信息配对实验汇总（24 次运行）](../code/results/boundary-paired/summary.json)
- [边界评估说明](../code/BOUNDARY_EVAL.md)

## 失败分析与回执修正复测

- [D02 修正前轨迹](../code/results/optimized-36/D02-both.json)
- [D02 修正后轨迹](../code/results/optimized-receipt-check/D02-both.json)（[全部 6 次定向复测目录](../code/results/optimized-receipt-check/)）

## 早期迭代记录与评测协议

- [评估协议与数据集说明](../code/BENCHMARK.md)
- [早期三轮实验记录](../code/EVALUATION.md)（轨迹位于 [pilot-16](../code/results/pilot-16/)、[holdout-8](../code/results/holdout-8/)、[coverage-12](../code/results/coverage-12/)）

## 课堂案例演示（C01 困难案例）

- [69 秒终端演示视频](../code/demo/AskBound-C01.mp4)、[中文字幕](../code/demo/AskBound-C01.srt)、[本地交互回放页面](../code/demo/index.html)

## 独立开发仓库参考（早期提交历史）

- [Zwhao0/track-3-how-to-trust- @ 254c0a1](https://github.com/Zwhao0/track-3-how-to-trust-/tree/254c0a1789ec54f48c844b88028bee85be95051a)（注：本次提交的 `code/` 包含终版报告、报告插图与演示视频更新）
