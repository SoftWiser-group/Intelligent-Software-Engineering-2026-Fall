# 两款轻量化网页小游戏

选题方向：**Track 1 — How to use**。

本项目关心一个人开发时，怎样向 Coding Agent 提需求、分配实现和验收工作。作者以两款网页游戏的持续迭代为案例：突围首版直接按玩法描述委托，水世界首版先确认规约并在交付前独立评审；后续结合需求确认、代理分工、自动测试、浏览器复测和真人试玩。早期 Godot 三对三原型是选题背景和个人复盘，不计入书面报告统计的 31 个 Git 节点。

案例显示，影响后续步骤的玩法规则适合先确认；可直观看到的效果可以先做一版，再由人试玩反馈。自动测试、浏览器复测和真人试玩发现的问题各有不同，需要结合使用。两款游戏任务不同，且缺少可靠的人工主动时间记录，不能据此给工作流排出整体效率高低。详见[书面报告](artifacts/report.md)。

从 11 月 29 日的首版到 12 月 19 日的阶段验收，报告记录了《突围》18 个、《水世界》13 个版本节点。首版交付后，我在试玩中发现《水世界》耗尽木板后可能无法再次出航，也指出了《突围》满编时的卡顿和跑步动作问题。后续迭代逐项复现并验证了这些问题。首版耗时只统计到第一次交付，后续试玩、反馈和返工另见[迭代记录](artifacts/iterations.md)。

## 在线试玩

两款游戏都已部署在我租用的服务器上，可以用电脑或手机浏览器打开。

- 《你来？你也过不了第二关！》（突围）　<http://115.191.33.195:18110/games/gate-run/>
- 《真·疯狂水世界！》（水世界）　<http://115.191.33.195:18110/games/raft-fishing/>

服务器租期将于 **2027 年 3 月 20 日** 到期，届时无法保证以上链接仍可访问。如果链接失效，或需要复测本次提交的版本，请按下方的[本地运行与复测](#本地运行与复测)说明启动游戏。

## 环境与准备

以下命令均从含本 README 的目录执行。两款游戏是静态网页，无需安装依赖、后端或另行下载数据；使用支持 JavaScript 的浏览器即可试玩。复测环境为 Node.js 22.22.1、Python 3.14.4；Node 用于测试，Python 用于启动本地服务和生成验证页。`artifacts/records/` 包含去标识的实验表格，阅读或核对结果不需要额外准备数据。

## 本地运行与复测

在本 README 所在目录执行：

```sh
python3 -m http.server 18110 --bind 127.0.0.1 --directory code
```

在同一台电脑的浏览器打开：

- [突围 v0.8.3](http://127.0.0.1:18110/gate-run/)：左右拖动或使用方向键、A/D 选门，小队自动射击；失守后可重开。
- [水世界 v0.9.1](http://127.0.0.1:18110/raft-fishing/)：从钓竿菜单开始钓鱼，收集物资、制作和扩建；生命耗尽后可重开。

终端保持运行，按 `Ctrl+C` 停止。若 18110 端口被占用，可换空闲端口并同步修改网址。手机与电脑处于同一局域网时，可将绑定地址改为 `0.0.0.0`，并将网址中的 `127.0.0.1` 换成电脑的局域网 IP；能否访问也取决于网络和防火墙设置。

从本 README 所在目录分别执行规则测试：

```sh
(cd code/gate-run && node --test test-game.js)
(cd code/raft-fishing && node --test)
```

预期终端显示测试结果，失败数为 0；这些测试不等于真实手机体验或全部浏览器状态的验证。生成突围装备测试页和金装回归页：

```sh
(cd code/gate-run && python3 tools/build-gold-check.py)
```

命令会在 `code/gate-run/.remaos/play/` 生成单文件试玩版、装备测试页和金装回归页。服务运行时可访问 [装备测试页](http://127.0.0.1:18110/gate-run/.remaos/play/gate-run-equipment-test-v0.8.3.html) 和 [金装回归页](http://127.0.0.1:18110/gate-run/.remaos/play/gate-run-gold-check-v0.8.3.html)。金装回归页从 1499 米开始，按页面提示保持右侧，预期可观察到拾取金装后火力保护下限从 2.0 提至 3.2。具体操作和测试范围见[突围 README](code/gate-run/README.md)与[水世界 README](code/raft-fishing/README.md)。

## 结果定位与材料索引

- [汇报幻灯片](slides/slides.pptx)：六页，介绍三对三原型复盘、两款游戏的协作过程和现场演示；第 6 页演示突围 v0.8.3 与水世界 v0.9.1。
- [书面报告](artifacts/report.md)：实验口径、过程、结果和结论；重点见第三至六节。
- [全过程迭代与观察](artifacts/iterations.md)和[首交统计](artifacts/results.md)：分别用于追踪迭代过程、核对首版的时间与质量记录。水世界首版独立评审发现 10 件初始物品中 5 件不可达，修正后 10 件可达，见首交统计的「质量证据与真人反馈」。
- [逐轮工作流记录](artifacts/records/iteration-workflows.csv)及同目录的 [versions](artifacts/records/versions.csv)、[runs](artifacts/records/runs.csv)、[activity](artifacts/records/activity.csv)、[tokens](artifacts/records/tokens.csv)、[checks](artifacts/records/checks.csv)、[issues](artifacts/records/issues.csv)：共七张去标识 CSV，用于核对版本、角色、时间、用量、检查和问题。记录含水世界 v0.9.1 的 B-MOBILE-091 补录，共 32 个节点。复算报告中的 31 个节点和 86 项检查时，须筛除 B-MOBILE-091；报告统计截止水世界 v0.9.0。
- [量化验收证据选集](artifacts/evidence.json)：用于核对报告中的具体测试条件与结果，例如突围金装负面门检查的前后数值。
- [突围首版委托](artifacts/briefs/dispatch-a.txt)与[水世界首版委托](artifacts/briefs/dispatch-b.txt)：用于对照两种开工方式，保留两份委托的原始措辞。另附[水世界阶段规约](artifacts/requirements/)与[首版验收清单](artifacts/acceptance.md)。
- [突围源码及说明](code/gate-run/)和[水世界源码及说明](code/raft-fishing/)：分别为 v0.8.3 和 v0.9.1；后者比书面报告的统计截止版本 v0.9.0 更新。
- [组内分工](CONTRIBUTIONS.md)。

报告中的 86 项检查、84 项通过和 2 项失败仅代表已结构化记录的检查；覆盖范围及其他限制以报告为准。

记录表和验收选集中的会话与线程编号统一替换成顺序代号，历史工作目录改用相对路径。证据字段中的原始日志文件名用于追溯来源，可在 `evidence.json` 按文件名检索收录的条目。现场演示链接指向当时的部署，复测指定版本请使用本目录中的源码。
