# 项目代码与运行说明

本目录包含运行与构建 SproutHarbor 所需的完整源码、Unity 配置、Blender 源资产与脚本（已排除 `Library/`、`Builds/`、`Artifacts/`、`Logs/`、`UserSettings/` 等可再生缓存与构建产物）。

## 环境与依赖

- **Unity**：`6000.6.6f1`（URP，具体版本见 `ProjectSettings/ProjectVersion.txt`）
- **Unity 包依赖清单**：`Packages/manifest.json`、`Packages/packages-lock.json`
- **资产导出脚本（可选）**：Blender 5.1、Python 3.12（见 `Tools/`）

## 目录结构

| 路径 | 说明 |
| --- | --- |
| `Assets/_Game/` | 运行时 C# 逻辑、URP Shader、`Scenes/Riverside.unity`、资源（含 `.meta`）与验收脚本 |
| `Assets/Settings/` | URP 桌面渲染管线与 SSAO 配置 |
| `ArtSource/` | Blender 可编辑源模型（`.blend`） |
| `Packages/` | Unity 包依赖清单与锁文件 |
| `ProjectSettings/` | Unity 工程设置与版本声明 |
| `Tools/` | Windows 打包脚本（`BuildWindows.ps1`）、实机验收脚本（`TestWindows.ps1`）及资产/音频生成脚本 |
| `Play-*.cmd` / `Watch-MarketMorning.cmd` | 构建后启动试玩与实机演示的快捷脚本 |

## 运行与复现

1. 在 Unity Hub 中以 `6000.6.6f1` 打开本目录（`code/`），加载 `Assets/_Game/Scenes/Riverside.unity` 后点击 Play。
2. 在本目录打开 PowerShell 可执行：
   - 打包 Windows 版本：`.\Tools\BuildWindows.ps1`
   - 实机流程验收（1600×900）：`.\Tools\TestWindows.ps1 -Stills Artifacts/FirstPlayable`
   - 预期产物：构建输出至 `Builds/Windows/SproutHarbor.exe`，验收截图（JPG）与日志输出至 `Artifacts/FirstPlayable/`。
