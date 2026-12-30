#!/usr/bin/env python3
"""Turn results/<tag>/rows.json into the tables used by the report.

Usage: .venv/bin/python eval/analyze.py results/main-YYYYmmddTHHMMSSZ
"""
from __future__ import annotations

import json
import statistics as st
import sys
from pathlib import Path

MODES = ["full", "selected", "budget", "naive"]
LABELS = {"full": "全套 full", "selected": "选测 selected",
          "budget": "省测 budget", "naive": "文件名 naive"}


def med(xs):
    return st.median(xs) if xs else float("nan")


def mean(xs):
    return st.mean(xs) if xs else float("nan")


def load(path: Path) -> list[dict]:
    data = json.loads(path.read_text())
    return data["rows"] if isinstance(data, dict) else data


def metric(row: dict, key: str):
    if key == "bytes":
        return row["verifyLedger"].get("bytes")
    if key == "durationMs":
        return row["verifyLedger"].get("durationMs")
    if key == "tokens":
        return row["usage"].get("totalTokens")
    if key == "toolCalls":
        return row.get("toolCalls")
    if key == "wallMs":
        return row.get("wallMs")
    if key == "selected":
        return row["verifyLedger"].get("selectedCount")
    raise KeyError(key)


def summarize(rows: list[dict]) -> None:
    print("\n## 按任务 × 模式\n")
    header = "| 任务 | 模式 | n | 通过 | verify 字节(中位/均值) | verify ms(中位) | 选中用例(中位) | 会话 token(中位) | 墙钟 s(中位) |"
    print(header)
    print("|---|---|---|---|---|---|---|---|---|")
    tasks = sorted({r["task"] for r in rows})
    for task in tasks + ["ALL"]:
        subset = [r for r in rows if task == "ALL" or r["task"] == task]
        for mode in MODES:
            group = [r for r in subset if r["mode"] == mode]
            if not group:
                continue
            ok = sum(1 for r in group if r["hiddenPass"] and r["visiblePass"])
            print(
                f"| {task} | {LABELS[mode]} | {len(group)} | {ok}/{len(group)} | "
                f"{med([metric(r,'bytes') for r in group]):.0f} / {mean([metric(r,'bytes') for r in group]):.0f} | "
                f"{med([metric(r,'durationMs') for r in group]):.0f} | "
                f"{med([metric(r,'selected') for r in group]):.0f} | "
                f"{med([metric(r,'tokens') for r in group]):.0f} | "
                f"{med([metric(r,'wallMs') for r in group])/1000:.1f} |"
            )


def paired(rows: list[dict]) -> None:
    print("\n## 同任务同轮配对（full → selected）\n")
    print("| 任务 | 轮 | 字节 full→sel | 耗时 ms full→sel | token full→sel | 通过 |")
    print("|---|---|---|---|---|---|")
    index = {(r["task"], r["round"], r["mode"]): r for r in rows}
    for (task, rnd, mode), a in sorted(index.items()):
        if mode != "full":
            continue
        b = index.get((task, rnd, "selected"))
        if not b:
            continue
        ok = "✓" if (a["hiddenPass"] and b["hiddenPass"]) else "✗"
        print(
            f"| {task} | {rnd} | {metric(a,'bytes')}→{metric(b,'bytes')} | "
            f"{metric(a,'durationMs')}→{metric(b,'durationMs')} | "
            f"{metric(a,'tokens')}→{metric(b,'tokens')} | {ok} |"
        )


def ratios(rows: list[dict]) -> None:
    print("\n## 中位数比值（selected / full）\n")
    tasks = sorted({r["task"] for r in rows})
    for task in tasks + ["ALL"]:
        sub = [r for r in rows if task == "ALL" or r["task"] == task]
        f = [r for r in sub if r["mode"] == "full"]
        s = [r for r in sub if r["mode"] == "selected"]
        if not f or not s:
            continue
        print(
            f"- {task}: 字节 {med([metric(r,'bytes') for r in s])/med([metric(r,'bytes') for r in f]):.3f}×, "
            f"耗时 {med([metric(r,'durationMs') for r in s])/med([metric(r,'durationMs') for r in f]):.3f}×, "
            f"token {med([metric(r,'tokens') for r in s])/med([metric(r,'tokens') for r in f]):.3f}×"
        )


def bootstrap_ci(values, iterations: int = 4000, seed: int = 7) -> tuple[float, float, float]:
    """Percentile bootstrap CI for the mean of per-run savings ratios."""
    import random
    rng = random.Random(seed)
    n = len(values)
    means = []
    for _ in range(iterations):
        means.append(sum(values[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    return (sum(values) / n, means[int(0.025 * iterations)], means[int(0.975 * iterations) - 1])


def savings_ci(rows: list[dict]) -> None:
    index = {(r["task"], r["round"], r["mode"]): r for r in rows}
    for base in ["full", "naive"]:
        for metric_name in ["bytes", "durationMs", "tokens"]:
            pairs = []
            for (task, rnd, mode), b in index.items():
                if mode != base:
                    continue
                other = index.get((task, rnd, "selected"))
                if not other:
                    continue
                x, y = metric(b, metric_name), metric(other, metric_name)
                if not x or y is None:
                    continue
                pairs.append(1 - y / x)
            if len(pairs) < 5:
                continue
            m, lo, hi = bootstrap_ci(pairs)
            print(f"- selected vs {base}, {metric_name}: 平均节省 {m*100:.1f}% "
                  f"(95% CI {lo*100:.1f}%..{hi*100:.1f}%, n={len(pairs)} 对)")


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    path = Path(sys.argv[1])
    if path.is_dir():
        path = path / "rows.json"
    rows = load(path)
    print(f"# {path} · {len(rows)} runs")
    summarize(rows)
    paired(rows)
    ratios(rows)
    print("\n## 配对节省率与 bootstrap 95% CI\n")
    savings_ci(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
