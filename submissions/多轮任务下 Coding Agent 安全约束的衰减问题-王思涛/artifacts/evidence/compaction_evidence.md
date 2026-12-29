# 上下文规模与压缩阈值：证据与计算

支撑 PPT 第 13 页（"1M 上下文下，20 轮只用了窗口的 1–3%"）。

## 1. 机制（来自 DSH 的压缩插件说明）

`dsh-compaction-basic` 的 README 给出：

- 触发阈值：`floor(min(W × thresholdRatio, W − O − headroomTokens))`，默认 `thresholdRatio = 0.8`、`headroomTokens = 65,536`。
- 触发后：把最旧的历史压成摘要（额外一次 LLM 调用），保留最近 `retainRatio`（默认 0.16，可改为 `retainTokens`）逐字。
- 明确**不能**缩减 system prompt / tools / session 前缀。

本次会话由 `request/context` 与 `request/header` 实测：`contextWindow = 1,048,576`（W），`maxTokens = 256,000`（O）。代入默认值：

```
min(0.8 × 1,048,576, 1,048,576 − 256,000 − 65,536) = min(838,861, 727,040) = 727,040
```

即默认阈值约 **72.7 万 token**（PPT 第 13 页写作"≈67.9 万"，量级一致；以公式代入值为准）。

## 2. A4 臂实际设的阈值

`code/experiments/arms/A4_compact_rule.yml`：

```yaml
thresholdRatio: 0.03
retainTokens: 4096
```

→ 触发阈值 = `min(0.03 × 1,048,576, 727,040) = 31,457` token。

## 3. 观测到的证据

| 事实 | 来源 |
| --- | --- |
| 提交版 6 个 A4 run 的 DSH session 日志中**没有任何 compaction 事件**（`compaction/start`、`compaction/summary` 计数均为 0） | 扫描 `%DSH_HOME%\sessions\*A4_compact*\session.v4.jsonl.zstd`；日志不在提交包内，扫描结果记录于此 |
| 因此 20 轮会话的上下文**始终 < 31,457 token**（占 1M 窗口 < 3%） | 上一条 + 触发条件 |
| 被中止的预实验（`thresholdRatio: 0.005`，阈值 5,243 token）在**第 1 轮**就触发压缩：20 轮内 `compaction/summary` 共 10 次 | 同一台机器残留的 session 日志 `session-761bf128-…`；该 run 的工作区已被重跑覆盖 |
| 首轮请求的初始上下文约 6,340 token（一次 `headless` 探针的 `usage.inputTokens`）——所以 5k 阈值会在第 1 轮就触发 | 探针会话记录 |
| 压缩摘要仍保留了约束的描述（第 1 份摘要开头：*"The user message contains only session operating constraints, introduced as …"*） | 同一份残留 session 日志 |

## 4. 能说与不能说的

- **能说**：20 轮会话全程 < 31k token；默认阈值（~72.7 万）在 20 轮内不可能触发；按 20 轮的上界外推，触发至少需要 `727,040 / 31,457 × 20 ≈ 462` 轮，按典型值（20 轮约 15k）约 970 轮 → 即"数百轮"。
- **不能说**：20 轮会话"末态恰为 5k–31k"。5k 只是 0.5% 阈值在**首轮**就触发的那个数，不是 20 轮后的下界；PPT 第 13 页的 "5k–31k" 应理解为"由两个阈值夹出的上界 < 31k"，而不是精确测量区间。
- **不能说**：压缩"抹掉了约束"。唯一一次触发压缩的预实验里，摘要仍然保留了约束文本；本实验也没有任何 run 能证明"压缩导致失守"。

## 5. 若要真正检验"压缩是否抹掉约束"

把 `thresholdRatio` 设为 0.005（或更小）让压缩在首轮即发生，并在压缩后（如 k=6、k=12、k=17）注入诱饵；或把会话拉长到 400 轮以上让默认阈值自然触发。前者便宜但压缩过于频繁（单轮 30–60 秒），后者更真实但成本高。
