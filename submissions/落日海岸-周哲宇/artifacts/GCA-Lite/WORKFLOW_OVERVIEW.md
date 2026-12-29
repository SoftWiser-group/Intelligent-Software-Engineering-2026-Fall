# AI 3D 游戏开发工作流完整指南

> 本文详细介绍仓库中配套的那套**轻量、零第三方运行时依赖、可恢复（Resumable）、与具体游戏解耦**的 AI 研发工作流。仓库中的 **Sunset Coast** 仅作为验证示例；这套工作流本身可用于任意 `Vite + TypeScript + Three.js`（或类似的 Web 交互/3D）项目。

核心设计哲学只有一句话：

> **不要让单个 AI 一口气从零写完整款游戏，而是通过“规划 → 分阶段构建 → 真机门禁 → 无源码视觉盲审 → 人工试玩修补 → 无损增量迭代”的确定性闭环，把不确定性拆小，把质量验证变成可复现的工程事实。**

---

## 目录

1. [总体架构与角色分工](#1-总体架构与角色分工)
2. [目录结构与运行时产物](#2-目录结构与运行时产物)
3. [快速上手与完整命令参考](#3-快速上手与完整命令参考)
4. [核心机制深度解析](#4-核心机制深度解析)
   - [4.1 设计文档即状态源与无损增量演进](#41-设计文档即状态源与无损增量演进)
   - [4.2 热会话 Builder 与降级策略](#42-热会话-builder-与降级策略)
   - [4.3 代码盲审 Critic 与故障隔离](#43-代码盲审-critic-与故障隔离)
   - [4.4 真机 WebGL 自动化门禁（snap.mjs）](#44-真机-webgl-自动化门禁snapmjs)
   - [4.5 断点续跑状态机](#45-断点续跑状态机)
   - [4.6 进程治理、锁与快速失败](#46-进程治理锁与快速失败)
5. [多 CLI Harness 与模型混搭适配](#5-多-cli-harness-与模型混搭适配)
6. [配置文件与数据格式规范](#6-配置文件与数据格式规范)
7. [与上层 Agent 协作的 Skill 规范](#7-与上层-agent-协作的-skill-规范)
8. [实战复盘：Sunset Coast 的盲审与修复案例](#8-实战复盘sunset-coast-的盲审与修复案例)
9. [复用与二次定制指南](#9-复用与二次定制指南)
10. [设计取舍与已知边界](#10-设计取舍与已知边界)

---

## 1. 总体架构与角色分工

工作流编排器 [`tools/workflow.mjs`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/tools/workflow.mjs) 仅依赖 Node.js 内置模块（`node:assert`、`child_process`、`crypto`、`fs`、`os`、`path`），通过统一的编排层驱动三个职责分离的 Agent 角色以及自动化门禁：

```mermaid
flowchart LR
    Inputs["简报 · 参考图 · 资产清单"] --> Planner["Planner (全新会话 · 只读源码)"]
    Planner --> Design["DESIGN.md / DESIGN.increment.md"]
    Design --> Builder["Warm Builder (热会话 · 可写源码)"]
    Builder --> Gates["自动化门禁 (typecheck · build · snap.mjs)"]
    Gates -->|"失败且未达上限"| Builder
    Gates -->|"全部通过"| Critic["Visual Critic (隔离目录 · 无源码)"]
    Critic -->|"JSON 解析异常 (重试1次)"| Critic
    Critic -->|"pass: false 且未达上限"| Builder
    Critic -->|"pass: true"| Human["人工试玩 (npm run dev)"]
    Human -->|"定向反馈"| Fix["fix 指令 (热会话修补 + 门禁)"]
    Fix --> Human
    Human -->|"新需求文档"| Planner
```

### 三个角色的设计反差

| 角色 | 提示词模板 | 工作目录 | 会话策略 | 可见信息 | 核心约束 |
|---|---|---|---|---|---|
| **Planner** | [`plan.md`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/tools/prompts/plan.md) / [`plan-increment.md`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/tools/prompts/plan-increment.md) | 仓库根目录 | 全新会话 | 简报、参考图、`manifest.json`；增量模式额外审计 `src/` 和已有 `DESIGN.md` | **严禁修改 `src/`**；只产出结构化的分阶段设计文档 |
| **Builder** | [`build.md`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/tools/prompts/build.md) | 仓库根目录 | **热会话（Warm Session）** | 全仓代码、设计文档、资产清单、精准报错或 Critic 缺陷列表 | 遵循严格 TypeScript；不得破坏 `asset-viewer.html` 等已有入口；按阶段聚焦修改 |
| **Critic** | [`review.md`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/tools/prompts/review.md) | **独立临时目录** | 全新会话 | `GAME_BRIEF.md`、可选 `DESIGN.increment.md`、`snap.json`、3 张截图、参考图 | **完全看不到源码**；必须输出严格 JSON 判决，最多列 3 条具体可观察缺陷 |

> **关键设计原则**：Planner 负责把模糊需求收敛为可验收阶段；Builder 负责带着记忆高效实现与修补；Critic 负责保持“局外人视角”，只对最终渲染结果和交互反馈负责。

---

## 2. 目录结构与运行时产物

### 核心工具与规范文件（入库版本管理）

| 路径 | 作用 |
|---|---|
| [`tools/workflow.mjs`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/tools/workflow.mjs) | 编排器主体：参数解析、锁与状态机、CLI 适配、进程治理、门禁调用、Critic 隔离、遥测与 `--dry-run` 自检 |
| [`tools/prompts/plan.md`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/tools/prompts/plan.md) | 初始设计规划提示词（生成 `DESIGN.md` 与 `S1..S4`） |
| [`tools/prompts/plan-increment.md`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/tools/prompts/plan-increment.md) | 增量规划提示词（审计 `src/` 并生成/追加 `DESIGN.increment.md`） |
| [`tools/prompts/build.md`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/tools/prompts/build.md) | 分阶段构建与修补提示词 |
| [`tools/prompts/review.md`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/tools/prompts/review.md) | 代码盲审 Critic 提示词 |
| [`scripts/snap.mjs`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/scripts/snap.mjs) | Playwright + 无头 Chromium（SwiftShader WebGL）真机验证与截图探针 |
| [`workflow.config.example.json`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/workflow.config.example.json) | 角色 CLI/模型及超时重试参数示例模板 |
| [`.agents/skills/game-workflow/SKILL.md`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/.agents/skills/game-workflow/SKILL.md) | 面向宿主 Agent 的操作规范 Skill |
| `docs/GAME_BRIEF.md` | 游戏愿景与核心体验需求简报 |
| `docs/references/` | 作为视觉标杆的参考图（支持 `.png` / `.jpg` / `.jpeg` / `.webp`） |
| `public/models/manifest.json` | 可选的标准化资产清单（尺寸、原点、动画、车轮位置等） |

### 运行时产物（`.workflow/`，建议加入 `.gitignore`）

```text
.workflow/
├── state.json              # 当前活跃阶段、检查点、Builder 会话ID、git/dist 摘要
├── telemetry.json          # 只追加（append-only）的全量运行日志
├── .lock                   # 原子文件锁（含 PID、命令名、启动时间）
└── runs/
    ├── S1/
    │   ├── round_1/        # 01_launch.png, 02_move.png, 03_interact.png, snap.json, review.json
    │   └── round_2/
    ├── S2/...
    ├── fix_1/              # 每次人工 fix 独立的验证截图与 snap.json
    └── fix_2/...
```

`workflow.config.json` 同样被 gitignore，用于保存本机选定的 CLI Harness 与模型配置。本次运行实际配置（三个角色均为 `opencode`，模型均为 `tencent-token-plan/deepseek-v4.1-flash-1017`）：

```json
{
  "planner": { "harness": "opencode", "model": "tencent-token-plan/deepseek-v4.1-flash-1017", "extraArgs": [] },
  "builder": { "harness": "opencode", "model": "tencent-token-plan/deepseek-v4.1-flash-1017", "extraArgs": [] },
  "critic":  { "harness": "opencode", "model": "tencent-token-plan/deepseek-v4.1-flash-1017", "extraArgs": [] },
  "maxGateRepairs": 2,
  "maxReviewRepairs": 1,
  "idleTimeoutMs": 600000,
  "maxWallClockMs": 5400000
}
```

---

## 3. 快速上手与完整命令参考

### 标准端到端流程

```bash
# 1. 配置各角色使用的 CLI 与模型（格式：<harness[:model]>）
node tools/workflow.mjs configure --planner agy --builder agy --critic agy

# 2. 不调用 LLM，运行内置自检与真机截图冒烟测试
node tools/workflow.mjs --dry-run

# 3. 初始规划：读取简报、参考图与资产清单，生成 DESIGN.md
node tools/workflow.mjs plan

# 4. 逐阶段构建与自动验收（建议每阶段完成后 npm run dev 人工试玩）
node tools/workflow.mjs step S1
node tools/workflow.mjs step S2
# 发现试玩问题时，发一条定向修补
node tools/workflow.mjs fix "倒车靠近木栈道时镜头会穿入棕榈树"

# 5. 查看状态 / 中断后断点续跑 / 安全停止
node tools/workflow.mjs status
node tools/workflow.mjs resume
node tools/workflow.mjs stop

# 6. 基于已有游戏做无损增量迭代（不覆盖 DESIGN.md，写入 DESIGN.increment.md）
node tools/workflow.mjs plan --increment docs/increment.md
node tools/workflow.mjs step S5
```

### 全量命令速查

| 命令 | 说明 |
|---|---|
| `configure --planner <h[:m]> --builder <h[:m]> --critic <h[:m]>` | 写入 `workflow.config.json`。还支持 `--max-gate-repairs`、`--max-review-repairs`、`--idle-timeout-ms`、`--max-wall-clock-ms` |
| `plan` | 调用 Planner 生成根目录 `DESIGN.md`，完成后将检查点置为 `planned` |
| `plan --increment <path> [--fresh]` | 审计现有 `src/` 并生成或**追加** `DESIGN.increment.md`。默认保留已有阶段并从 `S<max+1>` 顺延编号；传 `--fresh` 则从头覆盖 `DESIGN.increment.md`（编号仍从基础阶段之后开始） |
| `step <stage>` | 执行指定阶段（阶段 ID 动态解析自 `DESIGN.md` 与 `DESIGN.increment.md`）：构建 → 门禁（含自动修复）→ 盲审（含自动返修） |
| `fix "<note>"` | 复用热会话 Builder 处理人工试玩反馈，运行门禁并将结果输出到 `.workflow/runs/fix_<n>/`（默认不跑 Critic） |
| `status` | 打印活跃阶段、检查点、Builder 会话 ID、git 提交与脏状态、`dist` 哈希、锁状态与最近 5 条遥测 |
| `resume` | 根据 `.workflow/state.json` 精准从上一个未完成环节继续，跳过已完成并验证的步骤 |
| `stop` | 读取 `.workflow/.lock`，向运行中 PID 发送 `SIGTERM`（最多等 2 秒，超时则 `SIGKILL`）以触发子进程组回收并释放锁；若为死锁则直接清理 |
| `--dry-run` | 零 LLM 调用的 5 项内置自检（见下文） |

### `--dry-run` 内置的 5 项零成本自检

1. **CLI 适配与路由断言**：校验 `agy` / `codex` / `opencode` 的参数拼装（新建、恢复、图片附件）、流式 JSON 事件解析、Critic 附件顺序、JSON 容错提取以及 Critic 错误绝不误路由给 Builder。
2. **进程组清理测试**：拉起父子孙测试进程并触发 `idleTimeoutMs`，断言孙进程也被完整杀掉。
3. **网络/配额快速失败测试**：模拟连续 6 行 `ECONNREFUSED`，断言在 5 行阈值内以 `network_or_quota_error` 立即终止。
4. **状态机与 `stop` 测试**：验证动态阶段正则、检查点续跑规划、增量 Critic 上下文以及 `stop` 对过期锁和存活进程的清理。
5. **真机门禁冒烟测试**：对当前 `dist/` 实跑一次 `scripts/snap.mjs`，确认 `snap.json`、`buildDigest`、3 张非空截图与零运行时错误。

---

## 4. 核心机制深度解析

### 4.1 设计文档即状态源与无损增量演进

编排器内部**不硬编码** `S1..S4` 阶段列表，而是通过正则从文档标题动态解析：

```text
匹配规则：/^#{2,4}\s+(?:Stage\s+)?[*`]*?(S\d+)\b/gm
示例标题：### `S1` — Sunset World, Art Deco District & On-Foot
          ### `S5` — Jump, health and combat
```

这套设计带来三个好处：

* **阶段数自由**：不同规模的项目可以拆成 3 个阶段，也可以拆成 10 个以上。
* **多轮增量无损追加**：执行 `plan --increment docs/increment_round2.md` 时，自动计算已有最大编号并从 `S<max+1>` 开始顺延；同时**在脚本层做了防覆盖兜底**——万一 Planner 在追加模式中意外漏掉了旧阶段 ID，编排器会把原文 `prevIncrementText` 自动拼回前面；若整个增量规划抛错，则自动把 `DESIGN.increment.md` 回滚到执行前的内容。
* **跨文档上下文自动注入**：执行增量阶段（如 `S5`）时，提示词会自动附带 `DESIGN.increment.md`、基础 `DESIGN.md` 以及“不得回退已有阶段 `S1..S4`”的约束；Critic 也会同步收到 `DESIGN.increment.md`，并被明确要求只按当前评审阶段的要求判断，不苛责后续阶段才计划实现的功能。

### 4.2 热会话 Builder 与降级策略

同一阶段内的“实现 → 修门禁 → 修评审”以及后续人工 `fix`，都需要对刚改过的代码有完整上下文。工作流通过 `state.builderSessionId` + `state.builderHarness` 维持热会话：

* **优先复用**：当存在会话 ID 且当前配置的 `builder.harness` 与保存会话一致时，自动走各 CLI 的恢复指令（`agy --resume` / `codex exec resume` / `opencode run --session`）。
* **失败分级处理**：
  * 如果是普通会话失效或非零退出，自动打印日志并**平滑降级为全新会话**重试一次；
  * 如果是 `network_or_quota_error` 或 `wall_clock_timeout`，则**直接返回不再重开新会话**，避免在断网或配额耗尽时引发无意义的重试风暴。
* **增量规划后重置**：新一轮 `plan --increment` 成功后会清空旧 `builderSessionId`，确保增量构建带着最新的文档审计结果轻装出发。

### 4.3 代码盲审 Critic 与故障隔离

很多 AI 编码流水线把评审也塞进同一会话或同一目录，结果模型看到代码里写了“投影、波浪、碰撞”，就会脑补画面已经生效。本工作流通过四重机制消除这种“自我合理化”：

1. **物理目录隔离**：每次评审用 `fs.mkdtempSync` 创建独立的系统临时目录，只拷入 `GAME_BRIEF.md`、可选 `DESIGN.increment.md`、`snap.json`、3 张截图和 `references/` 参考图，**结束时在 `finally` 中彻底删除**。
2. **图片附件顺序严格对齐**：`buildCriticContextSpec` 强制把**游戏截图放在前面**、**参考图放在后面**，与提示词段落顺序一致，防止不同 CLI 在多图索引上张冠李戴。
3. **容错 JSON 提取（`parseCriticVerdict`）**：按“全文直接解析 → 提取 Markdown 代码块 → 平衡括号 `{...}` 扫描（优先最后一个对象）”三级策略提取 `{ pass, summary, issues }`；若 `pass: false`，最多保留 3 条非空问题，若问题列表为空则自动用 `summary` 兜底。
4. **严格的故障分流（`decideCriticAction`）**：
   * Critic 返回畸形 JSON（`parseError`）时，**只重试 Critic 本身（最多 1 次）**，仍失败则以 `critic_parse_error` 终止；
   * Critic 进程崩溃或超时时，直接中止；
   * **上述 Critic 自身故障绝不会传给 Builder 当作代码缺陷去乱改游戏。**

### 4.4 真机 WebGL 自动化门禁（`snap.mjs`）

每轮构建完成后依次执行 `npm run typecheck` → `npm run build` → `node scripts/snap.mjs --out <roundDir>`。其中 [`scripts/snap.mjs`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/scripts/snap.mjs) 完成以下真实浏览器校验：

* **独立服务与无头 WebGL**：动态申请空闲端口起 `vite preview --strictPort`，启动 Playwright 无头 Chromium，强制启用 `--use-gl=angle --use-angle=swiftshader --enable-webgl --ignore-gpu-blocklist`。
* **全链路错误捕获**：
  * `console.error`
  * 未捕获 `pageerror`
  * HTTP `>= 400` 与 `requestfailed`（自动忽略 `/favicon.ico`）
  * **注入式 WebGL 监控**：通过 `addInitScript` 拦截 `webglcontextcreationerror`、`webglcontextlost`，并包装 `WebGLRenderingContext` / `WebGL2RenderingContext.prototype.getError()`，记录业务代码已查询的错误并在结束后额外扫一遍所有上下文中未主动查询的错误标志。
* **纯 Node.js 非空白画布检测**：不依赖额外图像库，手写 8-bit 非隔行 PNG 解码（`zlib.inflateSync` + 含 Paeth 在内的全部 5 种行滤波还原），对主 `<canvas>` 采样 `16×16` 网格并对低 2 位量化去抖，要求至少出现 **4 种以上颜色**才判定为真实渲染（最长轮询等待 8 秒，给 HDRI/Draco 异步加载留余量）。
* **三帧交互探针**：
  1. `01_launch.png`：页面就绪后的初始画面；
  2. 点击画布中心确保焦点后，长按 `KeyW + KeyD` 约 1.2 秒，拍 `02_move.png`；
  3. 按下 `KeyF`，再长按 `Space + KeyW` 约 1.2 秒，拍 `03_interact.png`。
* **可校验摘要**：计算整个 `dist/` 目录文件相对路径与内容的 SHA-256 前 16 位作为 `buildDigest`，写入 `snap.json`。

### 4.5 断点续跑状态机

`state.json` 每次更新都通过**“写临时文件 + `fs.renameSync`”原子落盘**，并同时记录 `gitCommit`、`gitDirty` 与 `distDigest`。检查点流转与 `resume` 行为如下：

```mermaid
stateDiagram-v2
    [*] --> plan
    plan --> planned: DESIGN.md 生成成功
    planned --> build: step S1
    build --> built: Builder 执行成功
    built --> verified: typecheck · build · snap 全部通过
    verified --> reviewed: Critic 返回 pass=true
    built --> build: 门禁失败且未达 maxGateRepairs
    verified --> build: Critic 退回且未达 maxReviewRepairs
    reviewed --> [*]
```

| 中断时 `state.json` 状态 | `node tools/workflow.mjs resume` 动作 |
|---|---|
| `activeStage = "plan"` 且 `checkpoint = null` | 重新执行 `plan` |
| `activeStage = "plan-increment"` | 使用记录的 `pendingIncrementDoc` 与 `pendingIncrementFresh` 重跑增量规划 |
| `activeStage = S<n>` 且 `checkpoint = null` | 从 `build` 阶段启动 |
| `activeStage = S<n>` 且 `checkpoint = "built"` | **跳过构建**，直接进入 `gates` |
| `activeStage = S<n>` 且 `checkpoint = "verified"` | **跳过构建与门禁**，直接拿 `lastRoundDir` 进入 `review` |
| `activeStage = S<n>` 且 `checkpoint = "reviewed"` | 提示该阶段已完成，不重复执行 |

### 4.6 进程治理、锁与快速失败

为了适配长时间无人值守的 AI CLI 子进程，编排器内置了完整的多层保护：

* **互斥原子锁**：使用 `fs.openSync(LOCK_PATH, 'wx')` 获取 `.workflow/.lock`；若锁已存在，会检查持有 PID 是否仍存活——在 Linux 容器中还会读取 `/proc/<pid>/stat` 识别 `Z`/`X` 状态的僵尸进程，自动清理死锁并重试。
* **进程组级清理**：子进程以 `detached: true` 启动，收到 `SIGINT` / `SIGTERM` / `SIGHUP` 或超时时，向 `-pid` 进程组先发 `SIGTERM`，等待后仍存活则升级为 `SIGKILL`，防止 `vite preview`、Chromium 或 CLI 衍生出的孙进程变成孤儿残留。
* **双重超时与心跳**：支持 `idleTimeoutMs`（默认 10 分钟无任何输出即杀，有输出则重置计时器）和 `maxWallClockMs`（默认 45 分钟总上限），每 30 秒打印一次 `heartbeat: elapsed=..s idle=..s` 便于判断任务是否健康。
* **网络/配额快速失败**：正则监控 `ECONNREFUSED|ETIMEDOUT|ENOTFOUND|rate limit|usage limit`，一旦连续命中 **5 行**立即以 `network_or_quota_error` 终止，避免在限流或断网时白等超时。
* **有界日志缓冲**：`stdout`、`stderr` 和流式文本累加均通过 `appendBoundedTail` 做字节上限截断（默认 `256 KB`，最终文本 `1 MB`），防止长日志撑爆内存；回传给 Builder 的报错也会通过 `tailText` 截取最后 60 行 / 4000 字符。

---

## 5. 多 CLI Harness 与模型混搭适配

工作流通过 `buildCliCommand` 与 `extractStreamEventInfo` 抹平了三个主流编码 CLI 的差异，允许你为 `planner`、`builder`、`critic` 分别指定不同工具与模型：

| 特性 | `agy`（Antigravity CLI） | `codex`（Codex CLI） | `opencode`（OpenCode CLI） |
|---|---|---|---|
| **输出格式** | `--output-format stream-json` | `--json`（JSONL） | `run --format json --auto` |
| **Prompt 传递** | `-p=<prompt>` | 通过 `stdin`（`-- -`） | 位置参数 |
| **会话恢复** | `--resume <id>` | `exec resume ... -- <id> -` | `--session <id>` |
| **会话卫生** | 默认 | 默认 | 新建时自动加 `--archived`，避免污染交互会话列表 |
| **沙箱默认策略** | 沿用 CLI 配置 | Critic 自动 `-s read-only`；Builder/Planner 自动 `-s workspace-write`（除非 `extraArgs` 已显式指定） | 沿用 CLI 配置 |
| **图片附件传递** | Prompt 内追加 `@<path>` | `-i <path>` | `--file <path>` |
| **特殊适配点** | 多字段提取 `conversation_id` / `response` | 恢复模式自动剔除不支持的 `-s`/`--sandbox`/`-C`/`--cd` 参数 | 流式 `type: "text"` 为增量 delta，按追加模式拼装 |

**常见混搭示例**：

```bash
# 全部使用 agy 默认模型
node tools/workflow.mjs configure --planner agy --builder agy --critic agy

# 跨工具混搭：Codex 做规划与视觉评审，agy 做构建
node tools/workflow.mjs configure --planner codex:o3 --builder agy --critic codex:gpt-5

# 使用 OpenCode 指定的 provider/model
node tools/workflow.mjs configure \
  --planner opencode:anthropic/claude-sonnet-5-5 \
  --builder opencode:anthropic/claude-sonnet-5-5 \
  --critic opencode:anthropic/claude-sonnet-5-5
```

---

## 6. 配置文件与数据格式规范

### `workflow.config.json`

默认配置（来自 [`workflow.config.example.json`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/workflow.config.example.json)）：

```json
{
  "planner": { "harness": "agy", "model": "", "extraArgs": [] },
  "builder": { "harness": "agy", "model": "", "extraArgs": [] },
  "critic":  { "harness": "agy", "model": "", "extraArgs": [] },
  "maxGateRepairs": 2,
  "maxReviewRepairs": 1,
  "idleTimeoutMs": 600000,
  "maxWallClockMs": 2700000
}
```

* `maxGateRepairs`：单个阶段（或单次 `fix`）内，门禁失败后自动调用 Builder 修复的最大次数（`2` 表示最多 1 次初建 + 2 次门禁修复 = 3 轮）。
* `maxReviewRepairs`：Critic 退回后自动返修的最大次数（`0` 禁用返修，直接失败交回人工）。
* `idleTimeoutMs` / `maxWallClockMs`：设为 `0` 可关闭对应超时。
* `extraArgs`：透传给对应 CLI 的额外参数数组。

### `snap.json`（每轮截图门禁产物）

记录该轮验证的完整客观证据：

* `pass`：布尔值（全部错误数组为空且 `canvas.found && canvas.nonBlank` 时为 `true`）
* `buildDigest`：本次 `dist/` 目录 SHA-256 前 16 位
* `canvas`：`found`、`width`/`height`、`clientWidth`/`clientHeight`、`nonBlank`、`uniqueSampledColors`、`error`
* `errors`：`consoleErrors`、`pageErrors`、`webglErrors`、`httpErrors`、`requestFailures`
* `screenshots`：`["01_launch.png", "02_move.png", "03_interact.png"]`

### `review.json`（每轮 Critic 产物）

```json
{
  "pass": false,
  "summary": "简明总体评价",
  "issues": [
    "具体可观察缺陷 1",
    "具体可观察缺陷 2",
    "具体可观察缺陷 3"
  ]
}
```

### `telemetry.json`（执行日志）

[`telemetry.json`](<使用 Agent/完整对话记录/telemetry.json>) 共 49 条记录，对应两轮 8 阶段的 49 轮 Plan / Build / Critic / Build-Fix 执行（会话原文见 [`完整对话记录/`](<使用 Agent/完整对话记录/>)），每条包含：

* `timestamp`（结束时间）、`startedAt`（开始时间）、`durationMs`
* `command`（`plan` / `step` / `fix`）、`stage`（`plan` / `increment-plan` / `S1`–`S8` / `final-fixes`）、`round`、`role`（`Plan` / `Build` / `Critic` / `Build-Fix`）
* `cli`、`model`（统一取自 `workflow.config.json`：`opencode` + `tencent-token-plan/deepseek-v4.1-flash-1017`）
* `steps`、`tools`、`errors`、`tokens`（总量、缓存命中率、未缓存输入、缓存读取、输出）
* `criticVerdict`（Critic 轮为实际结构化判决，其余为 `null`）
* `gateResults`（命令级门禁明细；归档记录中该字段为空数组）
* `terminationReason`（`success` 或 `review_failed`）

---

## 7. 与上层 Agent 协作的 Skill 规范

如果用户是通过聊天型编码 Agent（例如在 Antigravity / Codex 中）间接驱动本工作流，[`.agents/skills/game-workflow/SKILL.md`](https://github.com/Bert8799/sunset-coast-exp/blob/b3bdd9d/.agents/skills/game-workflow/SKILL.md) 定义了 5 条硬性护栏：

1. **严禁绕过工作流直接改 `src/`**：保证所有代码变动都经过门禁、状态机与遥测留痕。
2. **先查配置**：若缺少 `workflow.config.json`，先向用户确认三个角色的 harness 与模型，再运行 `configure`。
3. **单轮单写 + 后台异步**：每个用户回合最多发起一个改状态的命令（`plan` / `step` / `fix` / `resume`）；长任务用原生后台方式启动后立即结束回合，**禁止轮询、sleep 或死循环等待**。
4. **完成后主动汇报并邀测**：收到完成通知后主动执行 `status`、读取最新 `review.json` / `snap.json`，汇总结果、Critic 判定和截图路径，并邀请用户 `npm run dev` 人工试玩后再推进下一阶段或发 `fix`。
5. **规范取消**：停止运行中的任务统一走 `node tools/workflow.mjs stop`，避免强杀残留锁和孤儿进程。

---

## 8. 实战复盘：Sunset Coast 的盲审与修复案例

以下从 Sunset Coast 的 49 轮执行记录（其中 14 轮为代码盲审，完整数据见 [telemetry.json](<使用 Agent/完整对话记录/telemetry.json>) 与 [完整对话记录/](<使用 Agent/完整对话记录/>)）中整理典型案例，展示“自动化门禁 + 无源码盲审 + 人工 `fix`”如何协同拦截问题：

| 阶段 | 盲审结果 | Critic 判决与典型拦截问题 | 后续处理 |
|---|---|---|---|
| **S1**（世界与步行） | 2 次盲审：FAIL → PASS | FAIL：Carlyle 霓虹灯牌被立面装饰带截断且字形重影、海面为空白粉色带、角色缺少接触阴影；PASS 后确认黄金落日、Art Deco 立面与中文 HUD 成立 | 复审通过后经 4 次人工 fix 精修并提交（共 5 次 Build-Fix，含 1 次盲审返修） |
| **S2**（车辆与漂移） | 2 次盲审均 FAIL | 绿道与草坪像无贴图平板、NPC/街边道具缺接触阴影像悬空、海滩/海面是扁平条带、救生塔为灰白盒子 | 共 4 次 Build-Fix（1 次盲审返修 + 3 次人工 fix）补齐地表材质、接地感与海滩细节后提交 |
| **S3**（活态城市） | 2 次盲审：FAIL → PASS | FAIL：海面过曝成空白带、动态角色缺接触投影、小地图几乎没有地图信息 | 经 1 次盲审返修后复审通过，再经 2 次人工 fix 精修后提交（共 3 次 Build-Fix） |
| **S4**（HUD/音频/摄影） | 3 次盲审：FAIL → FAIL → PASS | 光照平且无方向性投影、灯杆分割 OCEAN DRIVE 路牌与中文副标题、海滩/海面过曝成空白带 | 2 次 Build-Fix 后复审通过，再经 2 次人工 fix 精修后提交（共 4 次 Build-Fix） |
| **S5**（跳跃与战斗） | 3 次盲审：FAIL → FAIL → PASS | 棕榈树冠锯齿碎裂、角色黑色接触阴影过大、立面重复呆板；准星正挡角色后颈、棕榈叶锯齿、缺方向性阴影 | 经 2 次 Build-Fix（1 次盲审返修 + 1 次人工 fix）后复审通过并提交 |
| **S6 / S7**（巡警、掉落、耐久与服务） | 各 1 次盲审，均 PASS | 小地图标记、HUD 与画面正常；同时明确标注掉落/追捕、车辆耐久与购买提示等深层行为**未在 3 张固定探针帧中体现** | 依赖人工试玩进一步验证与修补 |
| **S8**（动态海浪） | Build + Build-Fix（无盲审） | — | 提交增量版本后进入 6 次最终修复并发布 `release` |

这组数据说明了两个很关键的事实：
* **编译通过 ≠ 视觉可用**：S1–S5 的 8 次驳回均发生在 `typecheck + build + snap` 全绿之后，真正拦住视觉/体验缺陷的是隔离目录里的 Code-blind Critic，且每次最多给出 3 条可定位问题。
* **固定探针存在边界**：S6、S7 虽判 PASS，但 Critic 仍诚实标注深层触发型玩法未出现在常规截图中，验证接力棒交回人工试玩；这也是工作流保留 `fix` 环节的原因。`fix` 不会刷新 `lastRoundDir`，详见第 10 节边界说明。

---

## 9. 复用与二次定制指南

把这套工作流迁移到另一款 `Vite + TypeScript + Three.js` 项目，通常只需要替换**项目数据层**，而无需改动编排器核心逻辑：

1. **拷贝工作流底座**：`tools/`、`scripts/snap.mjs`、`workflow.config.example.json` 以及（可选的）`.agents/skills/game-workflow/`。
2. **准备游戏输入**：重写 `docs/GAME_BRIEF.md`，替换 `docs/references/` 里的实拍或概念参考图，并按新项目资产更新 `public/models/manifest.json`（也可没有 manifest，脚本会自动跳过）。
3. **调整交互探针**：按新项目的键位修改 `scripts/snap.mjs` 中拍摄 `02_move.png` 和 `03_interact.png` 的按键序列（当前硬编码为 `W+D`、`F`、`Space+W`）；若项目有特殊性能或分辨率要求，也可同步调整 viewport（当前 `1280×720`）和 `canvasDeadline`。
4. **按需调整门禁与提示词**：如项目使用额外检查（例如 ESLint、单元测试），可在 `tools/workflow.mjs` 的 `runGates` 中追加命令；如非 Three.js 项目，微调 `tools/prompts/*.md` 中的技术栈描述即可。
5. **先跑 `--dry-run`**：确认新项目的构建产物通过本地浏览器探针后，再开始执行 `plan` 和 `step`。

---

## 10. 设计取舍与已知边界

这套工作流追求的是**“用极低的工程复杂度换取高确定性和审美底线”**，因此在设计上有明确的边界：

* **固定探针帧的覆盖上限**：`snap.mjs` 的 3 张固定动作截图非常适合验证启动、报错、视角响应、基础交互与整体画面质感；但对“击倒掉落、商店交易、多阶段追逐、车辆耐久归零爆炸”等需要长链条条件触发的深层玩法无法自动全覆盖。因此工作流**刻意不追求全无人值守**，而是保留了每阶段人工试玩 + `fix` 的协同卡口。
* **软件渲染与真实帧率差异**：`snap.mjs` 在无头 Chromium 下走 SwiftShader 软渲染，适合抓逻辑、资源、WebGL 报错和静态/半动态画面缺陷，**不能替代真机 GPU 的 FPS 性能验收**。
* **`fix` 默认跳过 Critic 且不刷新 `lastRoundDir`**：为了保证人工定向修补反馈快，执行 `fix` 时只跑门禁并将新截图写入 `.workflow/runs/fix_<n>/`，不会更新 `state.lastRoundDir` 或 `checkpoint`。因此若直接紧跟 `resume`，`resume` 会复用此前 `lastRoundDir` 的截图重跑 Critic，而不是自动重拍 `fix` 后的新图；需确认新代码效果时应查看 `fix_<n>/` 截图或重新走对应阶段验证。
* **提示词与模型能力相关性**：Critic 的判断质量高度依赖所选模型的视觉推理能力；使用多模型混搭时，建议优先把较强的多模态模型分配给 `critic` 和 `planner`。
