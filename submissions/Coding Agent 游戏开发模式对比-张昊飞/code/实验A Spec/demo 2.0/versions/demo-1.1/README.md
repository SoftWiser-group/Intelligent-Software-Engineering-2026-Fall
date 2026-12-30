# 棱镜围场

Demo 1.0（键位与受击警觉小修），依据 `SPEC.md` v1.2。HTML5 Canvas + 原生 JavaScript + HTML/CSS，无游戏运行依赖、外部素材或网络请求。

## 启动

用桌面 Chrome / Edge **直接打开 `index.html`**，点击“开始游戏”。也可使用本地静态服务器：

```powershell
node tools/serve.cjs 8080
```

浏览器访问 <http://127.0.0.1:8080>。结束服务器按 Ctrl+C。游戏本身不需要 Node.js；服务器和测试才需要。

## 操作

| 操作 | 按键 |
| --- | --- |
| 移动 | WASD / 方向键，斜向归一化 |
| 瞄准 | 鼠标；初始朝右 |
| 近战 / 远程普攻 | Q / E |
| 近战 / 远程技能 | R / F |
| 暂停 / 继续 | P，失焦或隐藏页面也会暂停 |
| 重开 | 暂停或结算后按 N，或点击按钮 |

攻击每次需重新按下，按住不连发。恢复后需重新按移动键。接触血包回复 25 HP，满血时保留。清完三波小怪后挑战 Boss；走出红色圆形预警避开震击。障碍物阻挡角色、子弹及隔墙范围攻击。

怪物及 Boss 受到玩家有效伤害后警觉6秒，即使在视野外也会尝试追击/反击；继续命中刷新计时，并可中断返家/回血。警觉结束且玩家仍在视野外时恢复返家规则。玩家原有射程、伤害和冷却不变。

## 文件

```text
index.html / styles.css     页面、教程、暂停和结算
js/config.js               SPEC 常量与只读配置
js/geometry.js             分轴滑动、视线、连续碰撞
js/navigation.js           四邻域 A* 与路径跟随
js/entities.js             工厂、出生点、ID、固定种子随机源
js/input.js                唯一一组键鼠及失焦事件
js/combat.js                四种攻击、命中与统一伤害
js/ai.js                    追击、退让、返家、回血、Boss 决策
js/world.js                 固定步、死亡、掉落、波次和胜负
js/render.js / js/main.js   只读绘制、状态机与唯一动画循环
tests/                     逻辑测试、浏览器验收、输入试玩
test-results/              实际 JSON 结果及截图
TEST_REPORT.md             验收范围、缺陷记录与人工待验收项
```

## 测试

Node.js 18+（本次实测 24.15.0），逻辑测试无需安装包：

```powershell
node tests/logic.test.cjs
```

可选浏览器测试需要 Playwright 和本地 Edge / Chromium。本次使用 Codex 内置 Playwright；其他环境可先执行 `npm install --no-save --package-lock=false playwright`，只用于开发测试。默认使用 Windows Edge，也可设置 `BROWSER_PATH` 指向其他 Chromium 可执行文件。

```powershell
node tests/browser.test.cjs
node tests/playthrough.test.cjs
```

两者自动启动并关闭临时静态服务器，输出结果到 `test-results/`。浏览器测试约需一分钟，截图会覆盖。录屏默认关闭；设置 `RECORD_VIDEO=1` 且安装 Playwright 的 FFmpeg 后可录制浏览器验收。

精确调试仅在 `?debug=1` 提供 `BattleGame.test.snapshot()`；再加 `&manual=1` 才提供 `step(n)`。单步仍遵守暂停和终局，普通游戏不会自动启用调试模式。

## 当前状态

10 项基础功能均已实现。小修后45项逻辑检查、10组浏览器检查和正常输入自动试玩通过，详见验收记录。用户已实际试玩初版并反馈基础功能正常；本次新键位手感和警觉体验仍建议人工复验。本次仅改键位、重开快捷键与受击警觉，并同步修改SPEC；没有扩展为Demo 2.0。
