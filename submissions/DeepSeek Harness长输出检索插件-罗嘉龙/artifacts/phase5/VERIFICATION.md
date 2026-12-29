# 同批三组数据包核验

批次：`samebatch-final-20261104`；核验日期：2026-11-04。

数据包：`samebatch-final-20261104.zip`。

- 大小：1,426,335 字节；219 个成员。
- SHA-256：`5860951ff975ea56fb7b59fb92a689395381d3b2825578ef463b018d2fd03281`。
- ZIP CRC 与 EXPORT-SHA256.json 全部成员哈希通过。
- 独立解包至项目 tmp 下的新目录，展开 72 份 events/audit 日志；检查 211 次模型请求中的消息哈希及去重引用，全部可重建。
- 对明文和解压日志检查用户名脱敏；不包含个人用户名。导出使用白名单，排除 .env、凭据与 DSH home。
- 使用包内 documentation/phase3/analyze.py 对脱敏记录重新评分，36 个逐次结果、完整 summary.json 与私有原始数据完全一致。
- 使用包内 documentation/phase5/report.py 重新生成派生统计和表格，index-comparison.json、RESULTS.md、BY-TASK.md 与原始结果完全一致。
- 包内实际分析器、报告脚本哈希分别匹配 summary.json、index-comparison.json。
- 原始记录的 36 份 stdout 文本均与预定任务输出哈希相符；两个改进组逐题工具 schema 相同，原生未注册专用检索工具；三组主任务模型配置一致。
- 原始模型调用共 173 次工具调用，三组均 12/12 严格正确。新索引组六次 URI/reference 错误及 T05 重复检索均保留。

访问审计的 `Get-ChildItem -Force` 误报修正与原因记录在 DEVELOPMENT-NOTES.md，原分析器保留于 sources/phase3/analyze.py；最终分析器位于 documentation/phase3/analyze.py。回归测试五项全部通过。工具、索引、任务与运行器在本批保持不变。

复算步骤：解压 ZIP，在原目录展开所有 *.ndjson.gz 后，执行：

```powershell
python documentation/phase3/analyze.py .
python documentation/phase5/report.py .
```

这是既有 12 道题的同批重复验证，不是新的保留集；每题每组一次。完整过程与负向结果均保留，小样本结论不得外推为真实代码修复或普遍成本收益。
