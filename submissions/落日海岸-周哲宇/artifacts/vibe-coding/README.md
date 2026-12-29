# artifacts/（仅“使用 Agent”与“测试应用”两类场景）

按“artifacts 用于核对——不重新运行项目，也能从材料了解开发过程、核对汇报结论”的口径整理。

## 使用Agent/

- `关键对话/`：会话 `session-028bb2dc-…` 的完整轨迹（`完整轨迹.md`）、用户可见交互速览（`交互速览.md`）、原始事件流（`完整事件流.jsonl`）、结构化索引（`轨迹索引.json`）。
- `Agent计划.md`：从轨迹提取的 goal、todo 清单、T23 审计后的 7 项补全计划（原文）。
- `代码评审记录/代码评审记录.md`：T23 T25 的 GAME_BRIEF 自审计原文、视觉审查子代理（NO_VISION）结算。**本会话没有人工代码评审**。

## 测试应用/

- `测试日志.md` / `测试日志.jsonl`：从轨迹提取的 58 次测试运行（时间、轮/步、passed/total、退出码、失败断言）。
- `修复前后测试结果.md`：按轮次列出的失败 → 通过对照。
- `失败截图-说明.md`：说明为什么没有失败截图（模型无视觉、失败以断言文本记录）。

## 来源

- 会话轨迹：`C:\Users\user\.dsh\sessions\--C-Users-user-Desktop-gta-vibe--\session-028bb2dc-8562-4ddb-b6d2-da840c3cd809\session.v4.jsonl.zstd`
- 由 `_trajectory-analysis/scripts/make-artifacts.mjs` 从 `_trajectory-analysis/raw/session.v4.jsonl` 生成。
- 未包含 `code/` 内容（应用源码/依赖/启动脚本/测试脚本），按要求只整理 artifacts。
- 未运行项目；所有测试结果均为会话轨迹里的历史输出。
