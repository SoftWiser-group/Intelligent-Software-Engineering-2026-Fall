# 开源美术与动效素材署名 (Open-Source Asset Credits)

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


## 5. `v12` 原版美术 4× 高清无损重制（4× xBR HD Remaster of `v10`）
- 严格保留 `v10` 全部角色、Boss、小怪、村民、行商、建筑、道具、瓦片、视差背景、试炼场与动作帧结构，不做任何造型替换或画面重设。
- 全部 94 张原版 PNG 贴图均经 `4× xBR Level-2`（边缘导向对角线重建 + 分帧隔离 + 无缝边缘填充 + 透明边界色溢清理）无损提升至 4 倍分辨率（16 倍像素密度），配合 PixiJS `resolution: 4`、`SCALE_MODES.LINEAR` 与抗锯齿渲染呈现更清晰、顺滑且保持原版原貌的高清画质；两张试炼场全景图（`bg_arena_castle.jpg`、`bg_arena_crypt.jpg`）保持原生 `1344×756` 高清分辨率。


## 6. `v13` 主角手绘高清细节重制与前方跟随剑气优化
- **主角全套贴图高精度细节重制**：严格保持 `v10` 圣剑士原貌与动作姿态，重新高精度手绘并按原比例分帧封装 8 组高分辨率（4× `resolution: 4`）角色动画序列（`hero_idle` 4 帧、`hero_run` 8 帧、`hero_jump` 5 帧、`hero_attack` 5 帧、`hero_jump_attack` 3 帧、`hero_climb` 2 帧、`hero_crouch` 2 帧、`hero_hurt` 2 帧），精细刻画银发、猩红双眸、金色肩甲护膝、黑金礼服与黄金圣剑细节，并经白底外域防溢色去边处理，确保深色背景下清晰锐利无白边。
- **前方投射并动态跟随人物的攻击剑气**：在 `js/player.js` 与 `js/particles.js` 中为玩家平砍、上劈、下劈剑气添加人物前方偏置（平砍居中前方 `+58px` 攻击判定区）与逐帧位置绑定（`follow: { target: this, offsetX, offsetY }`），奔跑、冲刺或跳跃挥剑时剑气始终同步保持在角色身前，不会停留在原地与人物模型重叠。


## 7. `v14` 磁吸石（Magnet Stone）磁力牵引与金币飞行动画
- **先爆出再被依次磁吸**：在 `js/drops.js` 中为每枚掉落金币加入短暂弹出缓冲（`pickupDelay = 0.16s`，`magnetDelay = 0.24s + i * 0.055s` 错峰起飞），击杀怪物后金币会先可见地向上弹飞，再逐枚被吸入磁力场。
- **弧线加速追踪主角身体中心**：`520px` 范围内触发磁吸后，金币沿交替弧线由慢渐快追踪玩家身体中心（并根据主角移动/冲刺速度叠加追踪速度，确保奔跑时也能飞抵胸口），至主角身体中心 `dist < 16` 时才完成吸入入袋。
- **立体磁力视觉特效**：佩戴磁吸石后主角身体周围显示微弱青蓝磁场环与环绕粒子；当金币飞行被牵引时，角色身周出现向内收缩的双重青蓝吸力波纹，每枚飞行金币带有弧形磁力牵引细线、青金渐隐彗星尾迹与入体瞬间的青金火花及胸口吸收光环。


## 8. `v15` 区域跨边界背景严格切换（消除场景边缘贴图重叠）
- **移除边缘空间渐变叠图**：修改 `js/level.js`，不再使用基于摄像机距离的相邻区域半透明叠加逻辑（如人物站在《风蚀古塔》靠近下方边缘时，天空云海会半透明叠出下方古镇房屋）。
- **严格基于玩家跨区域检测切换**：只要主角中心点仍位于当前房间矩形范围内，即使紧贴区域边缘也不发生背景渐变或叠图，严格保持唯一当前场景背景完整显示（`alpha = 1, visible = true`，其余 5 套背景完全隐藏）。只有当主角实际跨越当前区域边界进入下一不同生态房间时，才切换到新场景背景并附带瞬时非叠加暗幕脉冲平滑过渡。


## 9. `v16` ESC 暂停菜单、音量独立调节、自定义按键与退出网页功能
- **ESC 暂停菜单**：局内按 `Esc` 立即暂停并弹出设置菜单，包含 **背景音量** 与 **游戏音效** 独立滑块（0%–100% 实时调节并保存至 `localStorage`）、**返回游戏**、**自定义按键**、**重返起点** 与 **退出游戏** 按钮。
- **WebAudio 背景音乐与音效总线（`js/audio.js`）**：拆分 `bgmGain` 与 `sfxGain` 两条独立混音增益通道并内置暗夜哥特 D 小调合成背景乐循环，支持随时调节背景音量与音效音量。
- **全动作自定义按键菜单（`js/input.js` + `js/player.js` + `js/ui.js`）**：支持对 11 项操作（移动/交互/下劈/跳跃/攻击/冲刺/回血/背包/地图/无敌）点击改键，支持键盘按键实时捕获、冲突自动互换、恢复默认按键及底部 HUD 提示文本同步更新。
- **退出游戏直接关闭网页**：停止音频与退出对局并调用 `window.open('', '_self'); window.close();` 关闭当前标签页（若受浏览器安全策略拦截则显示清晰的关闭提示兜底界面）。


## 10. `v17` 便捷作弊功能（试炼轮次秒杀 `K` 与 `Tab` 地图点击传送）
- **秒杀本轮试炼怪（默认 `K` 键，可在自定义按键菜单修改）**：在 `R6 试炼结界Ⅰ` 或 `R9 试炼结界Ⅱ` 连战进行时按下 `K`，立即击杀当前波次所有存活试炼怪（正常触发闪电/死亡特效、掉落金币与清除敌方弹幕），自动推进至下一波或在最后一波直接解除结界；非试炼状态不会误杀大世界小怪或 Boss。
- **`Tab` 地图点击瞬移传送**：打开舆图后悬停任意房间会以金色边框高亮并切换手型指针，点击任意房间（`R1`–`R12`）即可直接传送至该房间经过验证的安全站立位置，自动关闭地图、刷新唯一场景背景与镜头；从进行中的试炼房或 Boss 房传出时会自动解除对应封锁。
