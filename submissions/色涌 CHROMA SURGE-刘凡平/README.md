# 色涌 CHROMA SURGE

**选题方向** Track 1 · Coding Agent 三轮增量开发实践

## 项目简介

《色涌》是一个网页端单机 4v4 涂地射击游戏。玩家和 7 个电脑角色分为两队，时间结束时，地面颜料覆盖率更高的队伍获胜。

本项目关注人在什么阶段介入 Coding Agent 开发。第一轮指定 Blender 和 Three.js 制作可玩原型。第二轮从试玩中发现快速转向时的视角回弹。第三轮增加二段跳、可破坏货箱、道具和排行榜。开发者提供方向与试玩反馈，Agent 协助实现。项目保留了建模脚本、运行代码和后续验收记录。

在合成鼠标输入回放中，开启过滤使一次异常反向跳变从 113.45° 降至 0°，同时也拦截了一次模拟的主动反向操作。八项定向检查均通过。现有数据能检验具体功能和修复的取舍，缺少同预算下独立开发的对照组，无法估算三轮流程相对一次性开发节省的时间或费用。

## 如何运行或复现实验

从课程仓库根目录进入本组的 `code/`。使用 Node.js 22.12 或更高版本的 22.x、npm 和支持 WebGL 2 的桌面浏览器。提交前使用 Node.js 22.21.0 和 Microsoft Edge 检查。锁文件固定了 Three.js 0.187.0、Vite 8.3.5 和 playwright-core 1.64.1。

```sh
cd "submissions/色涌 CHROMA SURGE-刘凡平/code"
npm ci
npm run dev -- --host 127.0.0.1
```

打开终端显示的本地地址。选择「半分钟」并点击「开始对战」即可快速体验，默认时长为 3 分钟。用 WASD 移动，鼠标瞄准，左键喷射颜料，Shift 潜游补墨，空格连按两次二段跳，Tab 查看排行榜。对局结束后可查看 8 人排名或再来一局。个人战绩保存在当前浏览器。

**自动复验**　在 `code/` 中执行以下命令。浏览器测试自动启动并关闭本地预览服务，优先使用已安装的 Edge 或 Chrome，也可用环境变量 `BROWSER_PATH` 指定 Chromium 系浏览器的可执行文件。

```sh
npm run build
node tests/mouse-replay.mjs
node tests/run-acceptance.mjs
```

- 第 5 页对应 `test-results/mouse-replay-results.json`。检查 `traces` 中的各段偏航变化和 `limitation` 的误过滤案例。
- 第 7 页对应 `test-results/acceptance-results.json`。预期 `passCount` 和 `checkCount` 都为 8，截图也写入 `test-results/`。电脑角色行为具有随机性，各场排名及涂地率会变化。
- 完整的短局操作和固定步长检查覆盖不同场景，详见[结果说明](artifacts/README.md)。

**可选的资产重建**　游戏已附带 [GLB 模型](code/public/models/) 和 [场地布局](code/public/data/arena.json)，直接运行无需安装 Blender。要重新生成资产，可用 Blender 5.2 将 `blender` 加入 PATH 后在 `code/` 下运行 `npm run assets`。该命令会重新写入模型和布局文件。

## 材料索引

- [期末汇报 PPT，含逐页讲稿](slides/slides.pptx)
- [个人分工与成果](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)
- [开发过程与三轮提示](artifacts/development.md)
- [实验材料及复核说明](artifacts/README.md)
- [鼠标回放数据](artifacts/mouse-replay-results.json) 和 [八项验收结果](artifacts/acceptance-results.json)
