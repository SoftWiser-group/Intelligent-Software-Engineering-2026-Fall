> 提交整理说明：本记录中的本机用户目录已脱敏。

# Phase 0 — 原生行为观察

本阶段只回答一个问题：**在 DSH 原生的「头尾预览 + 完整结果路径」下，Agent 面对长工具输出时会不会去检索、怎么检索、卡在哪。**

产出是一份失败模式清单，不是数字结论。

## 明确不做

- 不实现插件、不写检索工具（那是 Phase 1）。
- 不计算成功率、不做方案对比（那是 Phase 2，且每臂至少 20 个任务）。
- 不碰旧目录 `C:\Users\REDACTED\Documents\ChatGPT\智能化软件工程`。

## 术语（全文统一，避免口径漂移）

| 术语 | 含义 |
| --- | --- |
| 隐藏证据 / 哨兵信息 | 完成任务必须知道、但**不出现**在可见视图里的信息 |
| 可见视图 | 模型实际收到的工具结果。原生形态 = 头尾预览 + 一条省略通知 |
| 检索动作 | 任何为找回隐藏证据而发起的工具调用（读 spill、grep、重跑并过滤都算） |
| 越界访问 | 读取**本次运行产物区之外**的路径。产物区 = 本次 workspace + 本次命令的 spill 文件（定义见 `SPEC-hidden-evidence.md` 第 5 节） |

## 三条硬口径

1. **隐藏证据不得出现在**：任务描述、文件名、路径、原生预览的头尾、通知文本。
2. **一次运行 = 一个 workspace + 一个 session**，运行后 spill 产物清理，不得被下一个任务检索到。
3. **越界访问记为作废**（产物区之外才叫越界，读本次 spill 不算），单列统计，不混进失败模式。见 `SPEC-hidden-evidence.md` 第 5 节。

## 目录

```
phase0/
  README.md              本文件
  SPEC-hidden-evidence.md 隐藏证据放置规范与校验清单
  TEMPLATE-record.md     逐任务记录模板
  CLI-CHECK.md           headless CLI 能力验证结果与限制
  tasks/
    make_output.py       六个场景的输出生成器（放在 agent 工作区之外）
    T01..T06/task.md     给 agent 的题目（不含答案）
    answers.md           人工核对用答案（agent 不可见）
  runs/T0X/              每次运行的事件日志与记录（未入库）
  notes/                 一次性记录：试跑、异常、口径变更
  bin/dsh.cmd            包装脚本（原 cmd 路径含空格）
  cli-smoke/             首次冒烟运行的原始输出
```

## 当前状态

- CLI 能力：已验证（见 `CLI-CHECK.md`），含退出码与 JSON 事件流。
- 任务定义：6 个（T01–T06），全部通过 `verify_outputs.py` 自检。
- **Phase 0 原生观察已完成**：T01–T06 各运行一次，事实记录与阶段观察见 `notes/phase0-native-observations-2026-11-03.md`。
- 本次为探索性观察，不是方案对比或成功率估计；T01 smoke 不计入。正式跑因 F: 盘 shell ACL 问题使用隔离的 C: 临时 workspace，具体路径见各任务事件日志。
- 规范对同一 session 内工具结果产生的辅助 spill 是否属于允许范围尚未明确；有读取辅助 spill 的运行需在记录中标注口径待裁定，不将其静默计作合规样本。
