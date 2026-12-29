# 开发过程与材料索引

本目录整理了 Sunset Coast 项目的设计文档、演示截图、问题修复记录，以及使用 Agent 工作流的过程材料（关键对话、代码评审与运行计划）。

## 代码仓库与运行方式

- 代码仓库：<https://github.com/Bert8799/sunset-coast-exp>
- 最终发布 commit：`b3bdd9d`（tag `release`）
- 各阶段 commit：S1 `f08f426`、S2 `76f763c`、S3 `f3d0157`、S4 `b5d5aeb`、增量规划 `ad8de0f`、S5–S8 `9b20f39`、最终修复 `b3bdd9d`

```bash
git clone https://github.com/Bert8799/sunset-coast-exp.git
cd sunset-coast-exp
git checkout b3bdd9d
npm ci            # 或 npm install
npm run dev       # 本地开发预览
npm run build     # 构建 dist/
node scripts/snap.mjs --out .workflow/snap_out   # 可选：截图与运行时校验（首次需 npx playwright install chromium）
```

`workflow.config.json` 为本地 gitignore 配置；本次实际使用的完整配置（三个角色均为 `opencode` + `tencent-token-plan/deepseek-v4.1-flash-1017` 及相关超时/修复参数）见 [WORKFLOW_OVERVIEW.md 第 6 节](WORKFLOW_OVERVIEW.md#6-配置文件与数据格式规范)，配置模板见仓库 [workflow.config.example.json](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/workflow.config.example.json)。

## 工作流报告

- [WORKFLOW_REPORT.md](WORKFLOW_REPORT.md) — 工作流技术报告与 Sunset Coast 实证分析
- [WORKFLOW_OVERVIEW.md](WORKFLOW_OVERVIEW.md) — 工作流方法、使用说明与设计取舍

## 开发应用

### 需求与参考

- [GAME_BRIEF.md](<开发应用/需求文档/GAME_BRIEF.md>) — 游戏愿景与核心体验需求
- [increment.md](<开发应用/需求文档/increment.md>) — 增量需求
- [references/](<开发应用/需求文档/references/>) — 视觉参考图与 [ATTRIBUTIONS.md](<开发应用/需求文档/references/ATTRIBUTIONS.md>)

### 演示截图

最终版本（`fix_16` / release `b3bdd9d`）：

- [01_launch.png](<开发应用/演示截图/01_launch.png>)
- [02_move.png](<开发应用/演示截图/02_move.png>)
- [03_interact.png](<开发应用/演示截图/03_interact.png>)
- [snap.json](<开发应用/演示截图/snap.json>) — 验证报告（`PASS`，`buildDigest 00cdb39c21bc8f38`）

各阶段完成时的验证截图（按对应 git 提交运行 `scripts/snap.mjs` 生成，每个目录含 3 张 PNG 与 `snap.json`）：

- [S1（`f08f426`）](<开发应用/演示截图/S1/>)
- [S2（`76f763c`）](<开发应用/演示截图/S2/>)
- [S3（`f3d0157`）](<开发应用/演示截图/S3/>)
- [S4（`b5d5aeb`）](<开发应用/演示截图/S4/>)
- [S5–S8 增量（`9b20f39`）](<开发应用/演示截图/S5-S8/>)

### 问题修复记录

- [repair-notes.md](<开发应用/问题修复记录/repair-notes.md>) — 12 轮人工/定向修补的用户提示原文（`fix_4`、`fix_5`、`fix_7`–`fix_16`）

## 使用 Agent

### 关键对话

- [01-初始与增量规划.md](<使用 Agent/关键对话/01-初始与增量规划.md>) — Planner 生成初始设计契约与增量设计契约的对话原文
- [02-代码盲审拦截与返修.md](<使用 Agent/关键对话/02-代码盲审拦截与返修.md>) — S1/S5“盲审驳回 → Builder 返修 → 复审通过”完整往返，以及 S2 二次驳回案例
- [03-人工试玩反馈与最终修复.md](<使用 Agent/关键对话/03-人工试玩反馈与最终修复.md>) — 第一轮 S8 Playtest 修复与最后一轮 HUD 微调
- [关键对话说明](<使用 Agent/关键对话/README.md>) — 主题索引与完整记录链接

### 完整对话记录

- [session-record-1.md](<使用 Agent/完整对话记录/session-record-1.md>) — Plan → S4 完整会话记录（30 轮）
- [session-record-2.md](<使用 Agent/完整对话记录/session-record-2.md>) — S5–S8 + Final fixes 完整会话记录（19 轮）
- [telemetry.json](<使用 Agent/完整对话记录/telemetry.json>) — 49 轮执行日志（时间、耗时、工具数、token 分解、评审结论、模型）

### Agent 生成的计划（同时作为设计文档）

- [DESIGN.md](<使用 Agent/Agent 生成的计划/DESIGN.md>) — Planner 生成的初始设计契约（S1–S4）
- [DESIGN.increment.md](<使用 Agent/Agent 生成的计划/DESIGN.increment.md>) — Planner 生成的增量设计契约（S5–S8）

### 代码评审记录

- [critic-reviews.json](<使用 Agent/代码评审记录/critic-reviews.json>) — 14 次 Code-blind Critic 代码盲审的结构化判决（8 次驳回、6 次通过；`round` 为阶段内轮次，`reviewRound` 为该阶段第几次盲审）

## 代码仓库中的工作流文件

- [tools/workflow.mjs](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/tools/workflow.mjs) — 工作流编排器
- [tools/prompts/](https://github.com/Bert8799/sunset-coast-exp/tree/b3bdd9d/tools/prompts) — Planner / Builder / Critic 提示词模板
- [scripts/snap.mjs](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/scripts/snap.mjs) — 浏览器验证与截图脚本
- [.agents/skills/game-workflow/SKILL.md](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/.agents/skills/game-workflow/SKILL.md) — 工作流操作规范 Skill
