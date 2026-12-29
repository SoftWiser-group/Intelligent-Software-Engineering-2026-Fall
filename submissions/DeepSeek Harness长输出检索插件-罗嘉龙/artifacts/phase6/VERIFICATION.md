# 修正版同批三组数据包核验

日期：2026-11-04；批次：`uri-fixed-three-arm-20261104`；插件：0.1.1。

数据包：`uri-fixed-three-arm-20261104.zip`。

- 大小：1,400,285 字节，220 个成员。
- SHA-256：`dac88eef15814e8a485388acd079280b88beb5c808faa55b8d839ec8038bf081`。
- ZIP CRC 与 EXPORT-SHA256.json 全部成员哈希通过。
- 独立解包并展开 72 份 events/audit 日志；194 次模型请求的完整消息哈希和去重引用均可重建。
- 明文及展开后的日志均无个人用户名；白名单排除 .env、密钥和本机 DSH home。
- 使用包内 documentation/phase3/analyze.py 重新评分，36 个逐次结果、完整 summary.json 与私有原始数据完全一致。
- 使用包内 documentation/phase6/report.py 重建派生结果，index-comparison.json 与包内原件完全一致；两份 Markdown 的内容在规范换行后完全一致。
- 派生比较、诊断数值与私有原始分析一致；非零退出案例的原始路径按导出规则脱敏。实际评分器和报告脚本哈希分别匹配 summary.json 与 index-comparison.json。
- 36 份实际 stdout 规范文本换行后的哈希均与预定任务输出相同；两个改进组的实际工具 schema 逐题相同，原生不含专用检索工具。主任务模型配置一致。
- 运行结束时全部源码和 profile 与冻结快照一致；本轮没有后验调整评分或访问规则。随后仅修改派生报告脚本，补充引用使用和命令退出码诊断，原始报告脚本仍保留在 sources/。
- 157 次工具调用全部保留，三组均 12/12 严格正确。引用格式错误为零，完整 URI 调用也为零；完整 URI 功能的直接验证来自此前测试与回放。
- 工具主错误计数沿用 isError，本轮为零。原生 t05-10201 有一次参数语法错误及 exit code 1，但 isError=false；以事后诊断单独记录，调用、时间、usage 均保留，没有追溯修改主计数。

复算：解压 ZIP，在原位置展开所有 *.ndjson.gz，再执行：

```powershell
python documentation/phase3/analyze.py .
python documentation/phase6/report.py .
```

这是 12 道既有题目的重复验证，每类仅两个 seed、每题每组一次，不能视为新保留集。统计区间只描述当前矩阵，累计输入不等于费用，也不直接代表真实代码修复能力。
