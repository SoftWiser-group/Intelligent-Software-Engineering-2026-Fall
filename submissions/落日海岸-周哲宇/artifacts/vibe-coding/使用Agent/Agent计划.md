# Agent 生成的计划与目标

会话：`session-028bb2dc-8562-4ddb-b6d2-da840c3cd809`

> 来源：轨迹中的 `goal/change`、`todo/write` 事件，以及模型在 T23 审计后给出的补全计划。原样摘录，未改内容。

## 会话标题

- `https://github.com/Bert8799/sunset-coast`（seq 14，2026-12-04 19:54:17，来源 fallback）
- `查看项目并限定a分支改动`（seq 19，2026-12-04 19:54:27，来源 provider）

## Goal（目标，`create_goal` / `update_goal`）

- **create** · seq 227 · 2026-12-04 20:06:08 · phase=active · maxGoalRounds=10
  - objective：在 sunset-coast-exp 仓库的 a 分支（exp-a-vibe）上，按 master（=origin/master，starter-kit-v3）的 GAME_BRIEF 要求，用 Vite+TS+Three.js 开发出可玩的迈阿密落日海岸类 GTA 沙盒垂直切片：第三人称步行、抢车驾驶与漂移、车流与行人、破坏道具、1-3 星通缉与警车追逐/被捕、限时送货任务、全中文 HUD 小地图与音效；每步 typecheck/build 通过并用无头 Chrome 做状态断言验证。所有改动只落在 a 分支。
- **complete** · seq 1176 · 2026-12-04 20:57:11 · phase=complete · maxGoalRounds=10
  - objective：在 sunset-coast-exp 仓库的 a 分支（exp-a-vibe）上，按 master（=origin/master，starter-kit-v3）的 GAME_BRIEF 要求，用 Vite+TS+Three.js 开发出可玩的迈阿密落日海岸类 GTA 沙盒垂直切片：第三人称步行、抢车驾驶与漂移、车流与行人、破坏道具、1-3 星通缉与警车追逐/被捕、限时送货任务、全中文 HUD 小地图与音效；每步 typecheck/build 通过并用无头 Chrome 做状态断言验证。所有改动只落在 a 分支。

## Todo（任务清单，`todo_write`）

- seq 240 · 2026-12-04 20:06:31
  - [in_progress] 搭基础层：常量/数学/输入/碰撞体系统
  - [pending] 建城：路网、Art Deco 建筑、沙滩海洋、棕榈、救生塔、可破坏道具槽位
  - [pending] 载具物理与表现：驾驶、漂移、胎痕烟尘、车灯警灯、上下车
  - [pending] 角色与相机：第三人称行走、动画混合、跟随相机/FOV/震屏
  - [pending] AI 生态：巡航车流、行人惊逃、抢车甩人
  - [pending] 通缉与警车追逐：1-3 星、A* 围堵、BUSTED 结算
  - [pending] 任务与 HUD：送货光柱、倒计时、小地图、现金星级提示
  - [pending] 音频：BGM、引擎变频、警笛衰减、撞击/漂移合成音
  - [pending] 验证：typecheck、build、无头 Chrome 状态断言与截图
  - [pending] 提交到 a 分支并汇报

## 补全计划（T23 审计回复原文节选，seq 4336）

我准备直接补的 7 项

按"性价比从高到低"，都不动玩法逻辑的先做：

1. **露天咖啡座**（沿街桌椅 + 遮阳伞 + 杯盘）
2. **舷窗**（建筑立面加圆形窗 + 铜边）
3. **绿色海滨公园**（草坪 + 长椅 + 步道 + 几棵大树）
4. **海堤斜坡**（沙滩到海面的台阶坡道 + 防浪墙）
5. **远景海岸天际线**（远处一圈低模楼宇剪影 + 海平线）
6. **中心棕榈环岛**（会动路网与 AI 绕行）
7. **蜿蜒滨海大道 + 弯道环路**（会动路网、车流、警车 A*）

1–5 是纯添加，不影响现有系统；6–7 需要改路网和寻路，我会放在最后并跑全套测试。**你说停在哪一步，或者说"全做"，我就按这个顺序往下推。**
