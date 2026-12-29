# 开发记录与实验结果

成功提交指智能体在预算内给出最终答案。超窗或用完步数仍未提交的题计错。累计输入为最终采用轨迹中各模型角色的本地输入 token 估值。

## 第 6 页 · 在线 WebWalkerQA

单源与多源各 10 题。ReAct 成功提交 16 题，答对 6 题（30%）。PACE 成功提交 19 题，答对 11 题（55%）。四道题沿用了 ReAct 搜索失败时的评分，PACE 补测时能使用 You.com，分差也受网页可得性影响。[逐题 CSV](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/docs/课程汇报/WebWalkerQA-替换459后20题.csv) · [取证过程与失败案例](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/docs/课程汇报/WebWalkerQA二十题复盘.md)

## 第 9 页 · 相同网页下的 WebWalkerQA

三组均从 242 份网页中检索证据。ReAct 答对 7/15，PACE 和关闭 Anchor 的 DAG-PACE 各答对 9/15。DAG-PACE 多用 236,295 个输入 token，其中动作决策增加 122,851 个，网页提取增加 74,626 个，合计占增量的 83.6%。[逐题 CSV，筛选 `task=web`](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/docs/课程汇报/无Anchor三组逐题结果.csv) · [实验设置与取样](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/docs/课程汇报/实验说明.md)

下表由最终轨迹的工具调用记录和各角色的请求用量汇总。

| 指标 | ReAct | PACE | DAG-PACE |
| --- | ---: | ---: | ---: |
| 决策步数 | 56 | 94 | 106 |
| 搜索次数 | 18 | 23 | 30 |
| 访问网页次数 | 24 | 41 | 49 |
| 动作决策输入 token | 167,402 | 308,203 | 431,054 |
| 网页提取输入 token | 74,642 | 157,298 | 231,924 |
| 摘要输入 token | 0 | 141,211 | 171,994 |
| 复核输入 token | 0 | 36,885 | 44,790 |
| 评分输入 token | 11,219 | 13,127 | 13,257 |
| 合计输入 token | 253,263 | 656,724 | 893,019 |

## 离线复算

在独立项目仓库根目录执行，只需 Python 标准库。以下命令从公开逐题表复算两页主表。搜索次数、访问次数和各角色用量见上表。

```sh
python3 - <<'PY'
import csv
from pathlib import Path

folder = Path("docs/课程汇报")
for page, name, token_key in [
    (6, "WebWalkerQA-替换459后20题.csv", "local_input"),
    (9, "无Anchor三组逐题结果.csv", "visible_input"),
]:
    with (folder / name).open(encoding="utf-8-sig") as source:
        rows = [r for r in csv.DictReader(source) if r.get("task", "web") == "web"]
    print("PPT", page, "方法 / 答对 / 题数 / 成功提交 / 步数 / 本地输入 token")
    for arm in dict.fromkeys(r["arm"] for r in rows):
        group = [r for r in rows if r["arm"] == arm]
        correct = sum(r["correct"] in ("1", "True") for r in group)
        submitted = sum(r["submitted"] in ("1", "True") for r in group)
        print(arm, correct, len(group), submitted,
              sum(int(r["steps"]) for r in group),
              sum(int(r[token_key]) for r in group))
PY
```

## 开发与补充实验

- [从 PACE 复现到三项基准的实验演进记录](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/docs/PACE实验演进记录.md)
- [窗口预算与压力公式](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/docs/WebWalkerQA窗口预算与压力公式实验.md) · [计量方法与网关用量核对](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/docs/WebWalkerQA用量复核.md)
- [40 题四组消融](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/DAG-PACE/experiments/ablation40.md) · [依赖块展开与评分差异](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/DAG-PACE/experiments/ablation40-notes.md)
