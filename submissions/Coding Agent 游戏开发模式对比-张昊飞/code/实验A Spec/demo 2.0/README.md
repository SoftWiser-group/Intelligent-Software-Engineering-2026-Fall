# 棱镜围场 Demo 2.0

基于 Demo 1.1 增量实现，直接依据 `ADVANCED_SPEC.md` v2.0.1；未被覆盖的规则继续遵循 `SPEC.md`。HTML5 Canvas 2D + 原生 JavaScript + HTML/CSS，无游戏引擎、打包步骤、网络资源或游戏运行依赖。

## 启动

用桌面 Chrome / Edge **直接打开 `index.html`**，点击“开始游戏”。也可启动本地静态服务器：

```powershell
node tools/serve.cjs 8080
```

访问 <http://127.0.0.1:8080>，Ctrl+C停止服务器。直接打开HTML不需要Node.js。

原Demo 1.1的独立可运行快照在 `versions/demo-1.1/index.html`，包括源码、原测试、原规格和历史截图；根目录现为Demo 2.0。`video/`中的既有素材未改动。

## 操作与机制

| 输入 | 操作 |
| --- | --- |
| WASD / 方向键 | 移动，斜向归一化 |
| 鼠标 | 瞄准；初始朝右 |
| Q | 三段棱斩：独立按下接续，恢复末段可缓冲一次Q |
| E | 线束弹，快速单发 |
| R | 环刃脉冲，短前摇后全周伤害 |
| F | 棱镜爆裂，首碰爆炸；不叠加直击伤害 |
| Space | 闪避冲刺，前9步保护、总12步；可取消攻击，不能穿墙 |
| P | 暂停/继续；失焦也会暂停 |
| N | 暂停或结算后重开 |

攻击按住不连发；一次只能执行一个攻击动作。暴击概率15%，伤害1.5倍；每3次连续命中增加5%伤害，最高25%，受伤或2秒未命中断连。小怪和Boss受到有效伤害后警觉6秒，继续命中刷新，保留Demo 1.1的视野外反击修复。

清理三波敌人后挑战Boss。第二/三波加入替换名额的精英；Boss在55%生命进入永久二阶段，增加扇形弹幕和终端锁定。红橙区域有真实前摇，可以走开或利用中央核心遮挡。血包接触回复25生命，满血时保留。

教程与暂停界面的“减少动态效果”关闭震动及背景流光、减少装饰粒子，保留全部危险预警和伤害规则；跨重开保留，刷新页面重置。

## 源码结构

- `js/config.js`：只读数值、美术参数和预算。
- `js/geometry.js` / `navigation.js`：保留的分轴碰撞、slab首碰、四邻域A*。
- `js/entities.js`：工厂、三波精英槽位、三个独立随机流与上下文。
- `js/input.js`：唯一输入接线、Space及单个Q缓冲。
- `js/combat.js`：前摇/突进/恢复动作、弹体/爆炸、统一伤害、暴击/连中和弹幕组。
- `js/ai.js` / `world.js`：基础AI、警觉/返家、精英技能、Boss阶段及固定步集成。
- `js/effects.js`（新增）：纯视觉固定步状态、粒子预算、尾迹、镜头偏移。
- `js/art.js`（新增）：原创程序化场景、角色、技能表现与懒初始化缓存。
- `js/render.js` / `main.js`：层序/关键轮廓补画、场外HUD、原状态机与唯一rAF。

## 测试与证据

Node.js 18+，逻辑测试无需安装包：

```powershell
node tests/logic.test.cjs
```

浏览器测试需要可解析的Playwright和本地Edge/Chromium；可使用Codex内置依赖，或仅为开发测试安装 `npm install --no-save --package-lock=false playwright`。默认使用Windows Edge，可用 `BROWSER_PATH` 指向其他Chromium可执行文件。

```powershell
node tests/browser.test.cjs
node tests/playthrough.test.cjs
node tests/visual.test.cjs
node tests/performance.test.cjs
```

浏览器回归包含真实等待，约2分钟；性能检查在自动模式预热5秒、采集60秒。所有Demo 2.0输出位于 **`test-results/advanced/`**，不会覆盖根目录的历史结果。结果和人工待验收项见该目录的 `README.md`。

可选 `node tests/record.cjs` 录制真实自动模式浏览器片段，需本地FFmpeg支持 `h264_nvenc`，通过 `FFMPEG_PATH` 指定路径；本次使用机器上已有的FFmpeg，不是游戏依赖。录屏片段为明确的白盒场景实录，完整无位置/血量注入通关证据另见自动输入试玩结果。

正常游戏不启用调试。`?debug=1`仅提供 `BattleGame.test.snapshot()`；再加 `&manual=1` 才提供标准 `step(n)`，依然遵守暂停和终局。

## 当前验收边界

程序实现、自动化结果、实际截图和录屏分别记录。自动输入通关不冒充真人试玩；新键位节奏、密集战斗定位速度、预警舒适度及最终平衡仍需用户进行至少3次真人尝试确认。规格参数未自行调整，未添加装备、升级、存档、联机或音频系统。
