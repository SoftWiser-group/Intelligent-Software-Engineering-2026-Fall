# 开发记录与评测材料

[启动最终版](../README.md) · [查看课堂汇报](../slides/暮城圣剑录.pptx)

| 想核查的内容 | 资料入口 |
| --- | --- |
| Vibe 如何从线性关卡原型演进到 v17 | [版本导览](vibe/README.md) · [迭代流程](vibe/vibe版本迭代流程.md) · [关键对话](vibe/Agent关键对话记录.md) · [问题修复](vibe/问题修复记录.md) |
| Spec 如何编写规格、生成初版并修复 | [版本导览](spec/README.md) · [规格演化](spec/spec版本迭代流程.md) · [关键对话](spec/Agent关键对话记录.md) · [问题修复](spec/问题修复记录.md) |
| 评分和需求审计如何得出 | [评测导览与复算](eval/README.md) · [方法对比](eval/04_两种方法对比分析.md) |

## 版本对应关系

| 开发路线 | 课堂盲评与初次审计 | 最终试玩版 |
| --- | --- | --- |
| Vibe | [v15](vibe/code/v15/) | [v17 快照](vibe/code/v17/) 对应 [code/vibe](../code/vibe/) |
| Spec | [v1_initial](spec/code/v1_initial/) | [v2_fixed 快照](spec/code/v2_fixed/) 对应 [code/spec](../code/spec/) |

历史快照保留当时的实现，方便定位汇报中提到的问题。例如，Vibe v15 的暂停菜单缺失，v16 已修复，v17 继续沿用修复后的菜单。两条路线的关键对话均为节选。
