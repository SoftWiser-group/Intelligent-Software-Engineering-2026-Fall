# 落日海岸｜Vibe Coding 与 GCA-Lite 开发对照

**选题方向** Track1

## 项目简介

《落日海岸》是一款以迈阿密南滩为场景的浏览器 3D 沙盒游戏。玩家可以步行探索街区、驾驶车辆漂移、躲避警车追捕，也可以完成限时送货任务。

**研究问题：** 在需求、起始资产和模型相同的情况下，先写设计规格、再分阶段验收，能否改善游戏体验和代码的可维护性？

两组从同一提交 `e1da698` 出发，使用 DeepSeek 开发。Vibe Coding 先做可玩原型，再根据试玩反馈逐轮修改；GCA-Lite 先把需求写成可检查的验收条件，再分阶段实现、自动检查，并由不读代码的评审者检查截图。

**主要结论：** 课程试玩记录显示，两组交付均覆盖九类核心玩法。Vibe Coding 版更突出直线冲刺感；GCA-Lite 版的暮色街景层次和游戏反馈更清晰，模块职责、失败修复与中断恢复流程也更明确。由于开发人员不同，且未统一测量维护耗时，这些结果不能单独证明规格前置降低了开发成本。

## 如何运行或复现实验

### 1. 运行环境与数据准备

准备 Git、Node.js 22 LTS（含 npm）和支持 WebGL 2 的桌面浏览器。游戏使用 Vite、TypeScript 和 Three.js，运行所需的模型、贴图等资源随[项目仓库](https://github.com/Bert8799/sunset-coast-exp)提供，无需另行下载数据集或配置模型 API。

本提交的 `code/` 仅提供源码入口。**试玩交付版与复核汇报中的源码统计需要区分版本**：

| 用途 | Vibe Coding | GCA-Lite |
| --- | --- | --- |
| 试玩交付版（按 `code/README.md`） | `exp-a-vibe` · `3d0b4b1` | `workflow-v2-test-v2` · `b3bdd9d` |

### 2. 安装及运行命令

在准备存放项目的目录中执行以下命令，创建两个互不影响的试玩目录：

```bash
git clone https://github.com/Bert8799/sunset-coast-exp.git
cd sunset-coast-exp
git worktree add --detach ../sunset-vibe 3d0b4b1
git worktree add --detach ../sunset-gca b3bdd9d
```

打开两个终端，分别进入 `sunset-vibe` 和 `sunset-gca`，在各自目录中依次执行：

```bash
npm ci
npm run build
npm run dev
```

分别打开两个终端打印的 `Local` 地址。若默认端口已占用，第二个服务通常会自动选择其他端口。按 `Ctrl+C` 可停止对应服务。

### 3. 预期输出与核对方法

- **构建与启动**：`npm run build` 应通过 TypeScript 类型检查并生成 `dist/`。浏览器加载后应能看到海滨街区、第三人称角色和游戏界面，并能控制角色移动。
- **玩法与体验**：按[评测 Benchmark](artifacts/评测Benchmark.md)中的九类验收动作逐项试玩。比较驾驶时尽量使用同类车辆和相近路线，依次检查直线加速、手刹入弯、回正和驶入沙地后的反馈。
- **源码统计**：在克隆的 `sunset-coast-exp` 目录运行 `git worktree add --detach ../sunset-gca-stats eb69367`。分别统计 `sunset-vibe` 和 `sunset-gca-stats` 中 `src/` 下的 `.ts` 文件，保留注释、排除空白行。预期分别为 24 个文件、7,470 行和 29 个文件、10,494 行，最大单文件占比分别约为 24.1% 和 6.4%。不要用 `b3bdd9d` 核对这组数字。

以上步骤用于复跑已有游戏和核对结果，不会重新执行 AI 开发流程。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)
- [开发记录与实验结果](artifacts/)
