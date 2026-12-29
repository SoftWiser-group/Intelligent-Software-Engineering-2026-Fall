# 开发记录与实验结果

## 推荐阅读顺序

1. [最新 Phase 6 完整报告](phase6/documentation/phase6/RESULTS.md) 与 [六类分表](phase6/documentation/phase6/BY-TASK.md)。
2. [设计演进与典型案例](DESIGN-AND-CASES.md)。
3. [总体 CSV](results/summary.csv)、[分类 CSV](results/by-task.csv)、[逐次结果 CSV](results/trial-scores.csv)。CSV 由本次提交的 Phase 6 JSON 派生，不是新的实验。
4. 根据 `phaseN/ARCHIVE-MAP.json` 的路径找到原始脱敏事件、审计和冻结源码。

## 四批材料的作用

| 批次 | 会话数 | 用途 |
| --- | ---: | --- |
| Phase 3 | 72 | 修正预览证据可见性后的正式比较；保留 T03-9101 原生案例 |
| Phase 4 | 36 | 新稀疏导航索引候选方案；结果只代表当批小样本 |
| Phase 5 | 36 | 修正前的同批三组重复验证；保留六次引用格式错误和 T05 负例 |
| Phase 6 | 36 | 插件 0.1.1 的最终同批三组重复验证，PPT 最新结果来源 |

Phase 2 有效性问题说明位于 `development/phase2/`，不把该批作为最终效果结论。历史批次独立保留，不挑选跨批最优数字拼成对照。

## 归档保存与去重

这些文件来自本机已验证的脱敏导出包，不是直接复制私有 `runs/`。每个 `ARCHIVE-MAP.json` 保存原 ZIP 名称、SHA-256，以及原成员到提交文件的对应路径与哈希；源归档的 392／220／219／220 个成员都可逐字节恢复。重复源码与说明文件只保留一个内容副本，历史不同版本位于 `../code/history/`。压缩日志保持 `.ndjson.gz`，避免直接展开后增加体积。

`VERIFICATION.md` 是原导出包的核验记录，里面的 ZIP 大小和整体哈希描述原始归档，而不是当前重排后的目录。当前提交的来源记录见 [PACKAGING-PROVENANCE.json](PACKAGING-PROVENANCE.json)。

离线执行 `python code/scripts/reproduce.py --all` 可恢复全部四批并重新评分。原统计器主错误指标使用 `isError`；Phase 6 另保留一次 `pwsh` 非零退出作为事后诊断。平均输入包含缓存读取，不直接代表费用。

归档中的原始 Markdown 保留当时的相对链接；重排后请用归档映射查找对应文件。当前提交入口 README 的链接已检查。`development/` 中两份早期记录仅对本机用户目录作了脱敏。
