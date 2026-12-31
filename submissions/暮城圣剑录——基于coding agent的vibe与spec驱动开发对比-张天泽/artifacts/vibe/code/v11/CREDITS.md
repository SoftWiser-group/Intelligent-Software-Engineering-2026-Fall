# 高画质精绘重制与素材说明 (`v11`)

`v11` 版本为 **《暮城圣剑录》HD 高画质精绘重制版**，全面升级渲染管线（WebGL 抗锯齿 `antialias: true`、三线性平滑 + 各向异性过滤、`image-rendering: auto`）、角色骨骼与全景场景：

1. **高精多骨骼主角、Boss 与四类暗黑怪物 (`assets/hd/`)**：
   - `hero_*`：5 骨骼模块化暮城圣剑猎手（头、披风、副手护手、无臂暗金礼服躯干、银金圣剑臂）。
   - `boss_*_hd`：3 骨骼最终 Boss「虚空掠夺者 · 渊翼魔君」（紫金符文魔翼本体、幽焰大剑臂、虚空魔爪臂）。
   - `enemy_*_hd`：骸骨骑士/焦尸卫、猩红提灯秘术师、狱火魔颅、幽冥死灵高精立绘，驱动全套攻击抬手、冲撞与受击动画。
   - `prop_merchant_baron.png` / `prop_merchant_crow.png` / `prop_bench_hd.png` / `prop_lamp_hd.png`：高精暗黑奇幻商人、雕花圣椅与路灯。
2. **六大无缝高清场景全景 (`assets/bg/`) 与石砖瓦片 (`assets/tiles/tile_gothic_hd.jpg`)**：
   - `bg_town_hd.jpg`（暮光古镇）、`bg_cemetery_hd.jpg`（血月墓窟）、`bg_sky_hd.jpg`（苍穹悬崖）、`bg_arena_castle.jpg`（试炼结界Ⅰ · 古堡回廊）、`bg_arena_crypt.jpg`（试炼结界Ⅱ · 暗夜大厅）、`bg_church_hd.jpg`（血月圣堂 Boss 房）。
3. **平滑抗锯齿光效与连携特效 (`assets/hd_vfx/` + `assets/fx/`)**：
   - 使用平滑手绘新月剑气 `vfx_slash_arc`、冲击光爆 `vfx_hit_flare`、柔烟 `vfx_smoke`、辉光火花 `vfx_spark`/`vfx_sparkle`/`vfx_streak`，并保留魔法阵、天穹雷罚与地刺序列特效。

`v8` 版本全部角色、怪物、Boss、场景背景、建筑瓦片、装饰道具及核心像素魔法特效均采用开源、成体系的西幻像素美术素材（**GothicVania** 系列与配套像素剑气特效）：

## 1. GothicVania 系列 — Luis Zuno (`@ansimuz`)
- **GothicVania Town** (Public Domain / CC0)
  - 来源: https://opengameart.org/content/gothicvania-town
  - 用途: 暮光古镇多层视差背景、石砖路面与墙体瓦片、木质单向平台、中世纪房屋/街灯/木桶/货箱/马车/水井/路牌、城镇 NPC 村民待机动画
- **GothicVania Cemetery Pack** (Public Domain / CC0)
  - 来源: https://opengameart.org/content/gothicvania-cemetery-pack
  - 用途: 血月墓窟多层视差背景、墓地草土瓦片、古石柱/雕像/墓碑/枯树/灌木、骸骨卫士行走帧动画、灵魂消散特效
- **GothicVania Church Pack** (Public Domain / CC0)
  - 来源: https://opengameart.org/content/gothicvania-church-pack
  - 用途: 血月圣堂 Boss 房拼接背景与哥特石柱、紫晶石砖与碎裂地面瓦片、烛台石栏杆/壁龛/拱门、炼狱焦尸卫、猩红秘术师（含 10 帧抬手施法动画）、火球弹幕、敌人火焰爆散特效
- **GothicVania Patreon's Collection** (CC0 1.0 Universal)
  - 来源: https://opengameart.org/content/gothicvania-patreons-collection
  - 用途: 主角圣剑士全套帧动画（待机/奔跑/跳跃/挥剑/空中斩/下蹲/受击/攀墙）、最终 Boss 渊翼魔君（虚空掠夺者）帧动画与地狱烈焰吐息、狱火飞颅、幽冥死灵（含尖啸施法与隐现/消散帧）、古堡大厅与暗影地牢背景及瓦片
- **GothicVania Magic Pack 9** (CC0 1.0 Universal)
  - 来源: https://opengameart.org/content/gothicvania-magic-pack-9
  - 用途: `Dark-Bolt` 虚空暗雷（地刺喷发）、`Fire-bomb` 蓄能烈焰爆裂（连环爆炸与 Boss 战败演出）、`Lightning` 天穹雷罚、`spark` 打击/弹反/无敌护盾火花

## 2. Magic Cliffs Environment — Luis Zuno (`@ansimuz`)
- **许可**: CC-BY 3.0 (http://creativecommons.org/licenses/by/3.0/)
- **用途**: 高空悬崖区域 (`R4`/`R5`/`R10`) 四层视差天空/云海/远洋/浮岛背景

## 3. Pixel Art Sword Slash Effect
- **许可**: CC0 1.0 Universal
- **来源**: https://opengameart.org/content/pixel-art-sword-slash-effect
- **用途**: 9 帧挥剑月牙剑气动画（主角前/上/下劈与 Boss 三连斩）

## 4. `v10` 试炼场全景背景与金币道具扩展
- `assets/bg/bg_arena_castle.jpg`、`assets/bg/bg_arena_crypt.jpg`：按 GothicVania 暗夜哥特像素风重绘的无缝连贯试炼回廊与暗夜大厅全景背景（取代原 `bg_castle.png` 图集），并衔接两处房间拱门、天窗、蜡烛祭坛与动态结界符文。
- `assets/props/prop_coin.png`：16×16 哥特像素金币精灵，配合 `js/drops.js` 实现怪物掉落金币、两位行商交易（`商·巴伦`、`商·乌鸦`）与圣椅行囊秘宝系统（幸运骰子、磁吸石、增伤卷轴、圣血秘药、星灵圣瓶）。
- `assets/props/prop_bench.png`（铁艺木椅）、`assets/props/prop_spring.png`（符文跃迁台）及微粒辅助图（`vfx_pixel`、`vfx_diamond`、`vfx_glow`、`vfx_ring`、`vfx_rune_circle`、`vfx_rays`、`vfx_streak`、`vfx_stone_chunk`）按 GothicVania 调色板与像素网格程序化生成，用于衔接像素粒子池与 UI 光晕。
