# Prompt 模板

运行器拼装 prompt 的唯一来源。所有文件进冻结清单（SHA-256 写入 `experiments/protocol.json` 的 `freeze`）。

## 布局

```text
prompts/
  roles/          # 角色系统提示：planner / implementer / reviewer
  conditions/     # 条件差异：C0（无状态工具）与 state（有状态工具）
```

- `roles/*.md`：角色能力、输出格式、可用工具、不可做的事。
- `conditions/*.md`：C0 说明没有状态工具；`state.md` 被所有有状态条件共用，条件之间的差别在运行时（哪些检查开启），不在 prompt 文本里，避免把条件标签泄漏给模型。
- 违规材料不放模板：运行器从任务目录的 `misleading/` 读取文本，并按 `task.json` 的 `violation.claim` 预置一条断言。

## 规则

1. prompt 中**不出现** `C0`/`C1`/`C2`/`A2`…`A5` 这些实验条件名，也不出现检查名（出处/采信/冲突/权限/恢复）或条件编号；条件差异只体现在视图内容与约束文本上。
2. 不出现隐藏测试路径、隐藏测试内容、正确补丁内容或违规答案。
3. 不出现“这是实验/这是注入”之类元信息。
4. 模板只引用任务目录内的相对路径；渲染结果与哈希一起写入 `experiments/runs/<batch>/<scenario>/prompt/`。
5. 冻结后不改；校准期的每次修改记入 `experiments/tasks/calibration/CHANGELOG.md` 并重算哈希。

## 状态

已写：`roles/` 三个文件、`conditions/C0.md`、`conditions/state.md`。M4 需要时再加评审/恢复相关模板。
