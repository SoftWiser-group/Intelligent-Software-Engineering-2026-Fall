# 评测脚本

[本地复核说明](../README.md)列出了从提交包根目录执行的命令。脚本分两类使用。

- **可直接运行**　`build_blind.ps1` 按课堂编号在新临时目录重建匿名输入。`aggregate_judges.ps1 -VerifySlides` 只读核对 PPT。直接运行 `aggregate_judges.ps1`、`audit_summary.ps1`、`reaudit_agg.ps1` 会重写相应汇总文本，复算时可对副本操作。
- **历史工具**　其他脚本保留原实验的目录结构，部分依赖原始交付包或未随提交包提供的日志。重新采集数据前需检查路径和输入文件。PowerShell 5.1 使用的脚本保留 ASCII 编码，中文替换规则另存于 JSON。

| 文件 | 作用 |
|---|---|
| `serve.ps1` | 纯 PowerShell 的静态文件服务器（HttpListener），MIME 映射与两个游戏自带的 `server.js` 一致。参数 `-Root <目录> -Port <端口>` |
| `logger.html` | 注入 `index.html` 的控制台记录器，把 `console.error` / `console.warn`、未捕获异常和未处理的 Promise 拒绝写进 `window.__logs` |
| `probe.js` | 测试探针：逐帧调用游戏自身的更新函数、注入合成键盘事件。提供 `controls`（操作数值）、`pogoProbe` / `wallProbe`、`shopProbe` / `benchProbe`、`arenaFlow`、`autoStart` + `pump` + `fightReport`（Boss 战）、`loadInfo`、`logs` 等接口 |
| `build_run.ps1` | 把两个成品复制成测试副本，并注入 logger 与探针（spec 副本末尾追加 `window.__game = game;`） |
| `inject_probe.ps1` | 把最新的 `probe.js` 覆盖到两个测试副本 |
| `metrics.ps1` | 统计 spec 各版本、vibe 各版本的规模与逐版本代码差异（输出已存为 `audit\metrics_auto.txt`、`audit\version_diffs_auto.txt`） |
| `build_blind.ps1` | 读取归档快照与证据，固定 Game A 为 Spec 初版、Game B 为 Vibe v15。输出匿名材料、编号表和清理日志。仅向评审提供 `evaluation/blind/`。 |
| `blind_rules.json`、`credits_neutral.md` | 去身份化的替换规则（vibe 一侧的版本字样、spec 一侧两句指向文档章节的说明文字），以及 vibe 一侧替换用的中性素材说明 |
| `review_compact.ps1` | 把 `comment_review.txt` 压成“每处改动一行”的清单，并标出残留分隔符、空括号等可疑写法，供人工逐条复核 |
| `flagged_lines.ps1` | 抽查指定行的原文与副本写法；列出源码注释里出现的招式标签 |
| `verify_code.ps1` | 移除注释后比对副本与原版，检查路径、标识符等改动 |
| `leakscan2.ps1` | 扫描盲评副本里是否残留版本号、需求编号、文档章节名等字样 |
| `audit_summary.ps1` | 汇总 9 份审计 TSV，输出 `audit\summary_auto.txt` |
| `aggregate_judges.ps1` | 读取 `J1_AB.json` 和 `GPT_AB.json`，等权汇总并写入 `judging/aggregate_auto.txt`。加 `-VerifySlides` 可只读核对 PPT 第 17 页。 |
| `evidence_outline.ps1` | 把两款游戏的全部 JSON 证据按字段列成提纲（`evidence_outline.txt`），用来检查两边是否对称、报告里的数字是否与证据一致 |
| `seam_metric.ps1` | 量截图里区域交界处的色差：沿水平方向逐列比较相邻两列的颜色，输出最大的几处（实测报告第 8 节的 126 / 52 就是这么得到的） |
| `fix_pogo_wall.ps1` | 从两份 `pogo_wall.json` 里删掉早期脚本留下的下劈结果，只保留贴墙下滑与蹬墙跳的数据 |
| `compare_delivery.ps1` | 把交付包 `交付-SPECv5修复-2026-12-12` 里的修复版游戏与 `spec_game`、`原始game.zip`、SPEC v1–v6 逐文件比对哈希（输出已存为 `audit\spec_fixed\compare_out.txt`）。交付包的目录名含中文，脚本里用通配符定位 |
| `build_run_fixed.ps1` | 把交付包里的修复版复制成测试副本（`%TEMP%\zc_game_analysis\run_fixed`），注入 logger、探针和 `window.__game`；不改交付包 |
| `jsonl_peek.ps1`、`jsonl_cost.ps1` | 查看 Gemini 修复会话日志（JSONL）的结构；按消息 id 去重重新统计 token、工具调用与用户消息（输出已存为 `audit\spec_fixed\jsonl_cost.txt`） |
| `claude_session_users.ps1` | 从 Claude 验收会话节选里抽出用户消息，并统计工具调用（原始会话和该脚本输出未随包提供） |
| `reaudit_agg.ps1` | 汇总修复版的复审 TSV，与修复前的审计逐条对照，输出 `audit\spec_fixed\reaudit_summary.txt`。Boss 章节 3 次独立复审取多数；Boss 的动画 / 特效 / 音效 20 条和 Boss 章节之外的 11 条各判 2 次，两次不一致的按脚本里写明的裁决表处理（裁决理由见 `05_修复轮次核查.md` 第 4 节）；界面章节对 SPEC v5、对 v6 各判 1 次；最后给出全文分数 |
| `pick_rows.ps1` | 按编号从审计 TSV 里抽出整行（参数 `-Tsv -Ids -Out`），用来看汇总文件里被截断的说明 |
| `dep_scan.ps1` | 扫描修复前的审计明细，列出"代码依据写了 `boss.js` 或 `hud.js`"的条目，以及 Boss 章节以外判不符的条目。用来确定修复之后哪些条目必须重新审计，不能沿用旧判定 |
| `diff_lines.ps1` | 报告两个文本文件从哪一行开始不同、共同结尾有多长，并列出差异区间里在对方文件中找不到相同行的行（参数 `-A -B -Out`）。用来确认 `hud.js` 的改动只涉及哪些功能 |
| `wait_reaudit.ps1` | 后台等待指定的复审结果文件写完并带上汇总行，避免反复轮询 |

关于 `pogo.json` 的说明：它由一段临时的下劈测试脚本产生（按住下、定时挥剑、记录每次弹起后的竖直速度），那段脚本是在浏览器里临时改写 `pogoProbe` 得到的，没有单独存档；字段含义写在两份实测报告第 2 节。存档的 `probe.js` 里的 `pogoProbe` 是它的早期版本，输出字段较少。

去身份化的复核结果存在 `audit\` 下：`blind_comment_changes_compact.txt`（单行清单）、`blind_code_verify.txt`（代码逐行比对）、`blind_leakscan.txt`（残留字样扫描）、`blind_build_log.txt`（构建日志）。

## 重新采集实测数据（需先配置历史脚本）

1. 运行 `build_run.ps1`，得到两个测试副本。
2. 用 `serve.ps1` 分别托管两个副本（比如 8090 和 8091）。
3. 浏览器打开后，在控制台调用 `window.__probe.*`，例如：

```js
const P = window.__probe;
P.tapKey('Enter');                 // 开始游戏
P.controls(160, 1410);             // 操作数值（返回对象）
P.arenaFlow(0);                    // 试炼场流程
P.autoStart({ target: 'boss', god: true });
P.pump(1800, 1700);                // 推进最多 1800 帧
P.fightReport();                   // Boss 战记录
P.logs();                          // 控制台错误/警告
```

注意：探针靠手动调用游戏的更新函数来推进帧，不依赖 `requestAnimationFrame`。这是有意的——浏览器标签页不在前台时 `requestAnimationFrame` 会被暂停，靠真实时间等待读到的状态不会变。反过来，标签页在前台时 `requestAnimationFrame` 正常触发（这台机器的显示器是 144 Hz），游戏自己的主循环会和探针同时推进游戏；这时要先把 `window.requestAnimationFrame` 换成空函数再测。另外页面重新加载后要等到游戏自己就绪（状态为开始界面且关卡数据已载入）再开始，`domcontentloaded` 之后资源还在加载。
