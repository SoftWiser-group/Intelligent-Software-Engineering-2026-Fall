# headless CLI 能力验证

结论先行：**能脚本化，能拿退出码，能拿结构化事件流；但默认没有凭据，且 DSH_HOME 必须指到工作区内。**

## 1. 入口链路

`D:/deepseek harness/resources/runtime/cli/bin/dsh.cmd`
→ `ELECTRON_RUN_AS_NODE` 跑 `app.asar/dsh/node_modules/@deepseek-ai/dsh-desktop-host/lib/cli.js`

路径含空格，直接调用会断词。已加包装脚本 `phase0/bin/dsh.cmd`（转发 `%*` 并 `exit /b %errorlevel%`）。

## 2. 已确认的调用形态

```
dsh headless <一次性 prompt>          # 位置参数，跑完即退
dsh headless -                       # 从 stdin 读 prompt
dsh headless --json <prompt>         # NDJSON 事件流
dsh headless --session-id <id>       # 复用/固定 session
```

实测 `dsh --profile headless --help` 的 usage 原文包含：

- `Task text (or - to read from stdin)`
- `Stream NDJSON events instead of printing the final text`
- `Resume or pin the session`

## 3. 退出码

| 情况 | 退出码 | 实测 |
| --- | --- | --- |
| 成功 | `0` | 未验证（缺凭据） |
| 失败/错误 | `1` | **已验证**，缺 API key 时 `exit=1` |

非交互结束这一点已成立：进程自己退出，不需要人工干预。

## 4. `--json` 事件流（已实测）

```
{"type":"session","sessionId":"session-180c81a0-...","cwd":"F:\\智能化软件工程作业"}
{"type":"status", ... "turn_start" / "step_start" / "step_end" / "turn_end"}
{"type":"final","text":""}
```

README 声明事件含 `status` / `text` / `thinking` / `tool_call` / `tool_result`。
**待确认**：`tool_result` 是否带 token 计数。若无，token 从 usage events（`.dshw-usage.json` 里带时间戳的 request 事件）按运行时间窗汇总。

## 5. 限制（每条都实测过）

1. **凭据**：headless 默认不读 GUI 已存凭据。缺 key 时 stderr 原文：
   `dsh: MISSING_CREDENTIAL: llm-deepseek: no API key for provider route "deepseek-official"; store DEEPSEEK_API_KEY through the credentials service (the web Models page writes it), or export DEEPSEEK_API_KEY in the launching environment`
   → 跑真实任务前必须 `set DEEPSEEK_API_KEY=...`，或放 `<cwd>/.env`。**不能**把 key 写进任何提交物。
2. **DSH_HOME 必须可写**：首次初始化 profile 会在 `$DSH_HOME/profiles/<name>` 建目录。默认 `~/.dsh` 在沙箱下 `EPERM`。
   → 用 `DSH_HOME=F:/智能化软件工程作业/.dsh-home`（已建好 `profiles/headless`，`cordis.patch.yml` 与 `cordis.yml` 为空，即纯原生行为）。
3. **profile 是裸的**：`headless` 只装 `@deepseek-ai/dsh-base` + `@deepseek-ai/dsh-headless`，不加载用户插件（tracetrim 等）。这正是我们要的原生基线。
4. **子进程写盘受沙箱限制**：`TEMP` 指到工作区外时，`mkdir` 直接 `EPERM`。spill 目录必须落在工作区内。

## 6. 还没验证的

- 成功路径的完整事件流（需要 key）。
- 一次运行的实际墙钟耗时与 token 量级。
- 并发跑多个任务是否互相污染（同一 `DSH_HOME`；计划靠独立 workspace + 独立 session 隔离，串行执行）。

## 7. 对实验设计的影响

- 每次运行 = 一次 `dsh headless --json`，可直接 `--session-id` 固定，便于事后对齐 usage events。
- 原生臂用 `--profile headless`，改进臂用另一个 profile（Phase 1 再建），两臂调用方式完全一致。
- 越界访问可以从 `tool_call` 事件的参数里逐条审计，不需要事后猜。
