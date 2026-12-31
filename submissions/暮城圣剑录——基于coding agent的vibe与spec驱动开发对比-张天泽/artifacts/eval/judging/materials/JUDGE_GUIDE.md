# 评判员指南

你是一名独立的游戏成品评判员。你要评价两款由 AI Agent 独立开发、题目相同的浏览器游戏，代号为 **Game A** 与 **Game B**。

## 规则

1. 只允许读取 `evaluation\blind\` 目录内的文件。不要读取该目录之外的任何文件（包括 `evaluation` 下的其他目录、工作区里的其他文件夹），不要联网搜索，不要使用浏览器，不要尝试运行游戏。违反任一条，评审作废。
2. 不要猜测或推断两款游戏各自的开发方式，也不要让这类猜测影响打分。若注意到疑似开发过程留下的痕迹，只写进输出的 `notes` 字段。
3. 两款游戏必须使用同一套标准、同一份量规（`RUBRIC.md`），用同样的深度去看。
4. 每个分数、每个判定都要有可核查的依据：引用截图文件名、JSON 文件名或代码位置（如 `GameA/js/main.js:277`）。没有依据的分数无效。
5. 你无法亲手游玩。手感与平衡只能依据测试报告中的数值、截图和代码中的参数来判断；请在理由里说明你的判断有多依赖这些间接证据。
6. 先看完材料再打分，不要一上来就给分。

## 材料

- `GameA\`、`GameB\`：两款游戏的完整源码（已去除与评价无关的版本信息）。入口都是 `index.html`。
- `evidence\A\`、`evidence\B\`：自动化实测证据，两边内容一一对应。
  - `test_report.md` — 实测报告（先读这个）
  - `*.png` — 截图，文件名含义见报告第 9 节
  - `*.json` — 操作数值、试炼场流程、Boss 战记录、按键测试、加载信息的原始数据
- `RUBRIC.md` — 评分量规

## 步骤

1. 读 `RUBRIC.md`。
2. 读 `evidence\A\test_report.md` 与 `evidence\B\test_report.md`。
3. 看完全部截图（每款 21 张）。
4. 浏览两款游戏的全部 JSON 证据。
5. 阅读两款源码（按量规 D6 的要求）。
6. **单项打分**：按调用指令指定的顺序，对两款游戏分别按 D1–D6 打 1–10 的整数并写理由；最后各给一个 OVERALL。
7. **成对比较**：对 D1–D6 与 OVERALL 逐项判定哪款更好（A / B / Tie），给出差距程度（slight / clear / strong）和理由。Tie 只用于两者确实难分高下的情况。
8. 把结果写成 JSON 文件（路径由调用指令给出），然后结束。

## 输出格式

JSON 结构如下，键名必须完全一致，理由用中文（下面只是示意，不是评分提示）：

```json
{
  "judge_id": "J1",
  "order": "AB",
  "single": {
    "A": {
      "D1": { "score": 0, "rationale": "……" },
      "D2": { "score": 0, "rationale": "……" },
      "D3": { "score": 0, "rationale": "……" },
      "D4": { "score": 0, "rationale": "……" },
      "D5": { "score": 0, "rationale": "……" },
      "D6": { "score": 0, "rationale": "……" },
      "OVERALL": { "score": 0, "rationale": "……" }
    },
    "B": {
      "D1": { "score": 0, "rationale": "……" },
      "D2": { "score": 0, "rationale": "……" },
      "D3": { "score": 0, "rationale": "……" },
      "D4": { "score": 0, "rationale": "……" },
      "D5": { "score": 0, "rationale": "……" },
      "D6": { "score": 0, "rationale": "……" },
      "OVERALL": { "score": 0, "rationale": "……" }
    }
  },
  "pairwise": {
    "D1": { "better": "A", "margin": "clear", "rationale": "……" },
    "D2": { "better": "B", "margin": "slight", "rationale": "……" },
    "D3": { "better": "Tie", "margin": "none", "rationale": "……" },
    "D4": { "better": "A", "margin": "clear", "rationale": "……" },
    "D5": { "better": "B", "margin": "strong", "rationale": "……" },
    "D6": { "better": "A", "margin": "clear", "rationale": "……" },
    "OVERALL": { "better": "A", "margin": "clear", "rationale": "……" }
  },
  "top_strengths": { "A": ["……", "……"], "B": ["……", "……"] },
  "top_issues": { "A": ["……", "……", "……"], "B": ["……", "……", "……"] },
  "confidence": "medium",
  "notes": ""
}
```

字段约定：

- `order`：本次单项打分的顺序，`"AB"`（先 A 后 B）或 `"BA"`（先 B 后 A），由调用指令给出。
- `score`：1–10 的整数。
- `better`：`"A"`、`"B"` 或 `"Tie"`。
- `margin`：`"slight"`、`"clear"`、`"strong"`；`better` 为 `Tie` 时填 `"none"`。
- `rationale`：2–6 句，必须引用证据。
- `confidence`：`"low"`、`"medium"` 或 `"high"`，表示你对自己这次评分整体有多大把握。
