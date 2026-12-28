# 使用 Coding Agent 基于 Unity 引擎开发游戏

**选题方向**：Track 1

## 项目简介

本项目以单人 3D 模拟经营游戏 SproutHarbor 为载体，探索使用 Coding Agent 基于 Unity 6（URP）引擎开展完整游戏工程开发与迭代的实践方法，重点包括：

- **AI 友好的工程结构**：通过 Unity CLI 驱动编译与实机反馈循环，运行时由 C# 代码按外置配置生成场景，3D 模型与图标由脚本批量导出，避免直接改动复杂场景序列化文件。
- **渲染与光影迭代**：共用底层模型与主 URP 着色器，按 JSON 配置动态切换多种卡通渲染风格，并通过多轮实机审图逐步叠加斜射阴影、SSAO、分区调色与雾效控制。
- **Multi-Agent 隔离协作**：将 C# 玩法、Shader 着色与 3D 建模任务拆入独立上下文并行开发，再由主 Agent 统一合入并解决跨模块冲突（如角色描边对照方案）。
- **需求写法对照（Vibe vs. Spec）**：在季节与天气系统上对比模糊需求与详细规格的差异，总结出技术边界须明确规范、主观视觉效果可让 Agent 先探索多方案再由人选定的原则。
- **人工审查与交互打磨**：针对自动化测试通过后仍存在的坐标轴反转、动画穿模、遮挡角色和冗余 UI 文案等问题，通过每轮人工试玩持续修正。

## 如何运行或复现实验

1. **环境要求**：Unity `6000.6.6f1`（URP，见 `code/ProjectSettings/ProjectVersion.txt`）；资产建模与导出脚本可选使用 Blender 5.1 与 Python 3.12。
2. **编辑器试玩**：在 Unity Hub 中以 `6000.6.6f1` 打开本目录下的 `code/` 文件夹，加载 `code/Assets/_Game/Scenes/Riverside.unity` 后点击 Play。
3. **命令行构建与验收**（在 `code/` 目录打开 PowerShell 执行）：
   - 打包 Windows 试玩版：`.\Tools\BuildWindows.ps1`（产物位于 `code/Builds/Windows/SproutHarbor.exe`）
   - 实机流程验收（1600×900）：`.\Tools\TestWindows.ps1 -Stills Artifacts/FirstPlayable`
   - 启动两分钟早市/冬日试玩或自动演示：构建后可运行 `code/Play-MarketMorning.cmd`、`code/Play-WinterMorning.cmd` 或 `code/Watch-MarketMorning.cmd`。
4. **实验核对**：各课题的对照说明、同机位截图与 CSV 测量表见 `artifacts/Docs/`，汇总索引见 [artifacts/README.md](artifacts/README.md)。

## 演示视频

- **实机运行效果演示**（1 分 26 秒，1600×900，无音轨，含多种渲染效果、昼夜交替、晴雨变化与四季流转）：[南大网盘链接](https://box.nju.edu.cn/f/dd40e79ac4a644418c74/)

## 材料索引

- [汇报 PPT（已移除内嵌视频，第 11 页含网盘超链接）](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)（说明见 [code/README.md](code/README.md)）
- [开发记录与实验结果](artifacts/)（索引见 [artifacts/README.md](artifacts/README.md)）
