#!/usr/bin/env python3
"""Compute slides/data.json and docs numbers from results/<tag>/rows.json."""
from __future__ import annotations

import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODES = ["full", "selected", "naive"]


def med(xs):
    return st.median(xs)


def load(run: Path):
    data = json.loads((run / "rows.json").read_text())
    return data["rows"] if isinstance(data, dict) else data


def demo_line(run: Path, task: str, rnd: int, mode: str) -> str:
    raw = run / "raw" / f"r{rnd}-{task}-{mode}.jsonl"
    if not raw.exists():
        return "(no transcript)"
    calls = {}
    for line in raw.read_text().splitlines():
        event = json.loads(line)
        if event.get("type") == "tool_call":
            calls[event.get("callId")] = event.get("tool")
            continue
        if event.get("type") != "tool_result":
            continue
        if calls.get(event.get("callId")) != "verify":
            continue
        result = event.get("result") or event.get("output") or ""
        if isinstance(result, dict):
            result = result.get("text") or json.dumps(result, ensure_ascii=False)
        lines = [ln for ln in str(result).splitlines() if ln.strip() and ln.strip() != "---"]
        keep = lines[:1]
        for ln in lines[1:]:
            if ("passed" in ln or "failed" in ln or "error" in ln) and "[ " not in ln:
                keep.append(ln)
                break
        return "\n".join(keep)[:620]
    return "(verify not called)"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    run = Path(sys.argv[1]).resolve()
    rows = load(run)

    table = [["模式", "验收通过", "验证字节 (中位)", "验证耗时 (中位)", "选中用例 (中位)", "会话 token (中位)"]]
    for mode in MODES:
        group = [r for r in rows if r["mode"] == mode]
        ok = sum(1 for r in group if r["hiddenPass"] and r["visiblePass"])
        table.append([
            {"full": "full 全套", "selected": "selected 选测", "naive": "naive 文件名"}[mode],
            f"{ok}/{len(group)}",
            f"{med([r['verifyLedger']['bytes'] for r in group]):.0f} B",
            f"{med([r['verifyLedger']['durationMs'] for r in group]):.0f} ms",
            f"{med([r['verifyLedger']['selectedCount'] for r in group]):.0f}",
            f"{med([r['usage']['totalTokens'] for r in group]):,.0f}",
        ])

    full = [r for r in rows if r["mode"] == "full"]
    sel = [r for r in rows if r["mode"] == "selected"]
    bytes_ratio = med([r["verifyLedger"]["bytes"] for r in sel]) / med([r["verifyLedger"]["bytes"] for r in full])
    ms_ratio = med([r["verifyLedger"]["durationMs"] for r in sel]) / med([r["verifyLedger"]["durationMs"] for r in full])
    tok_ratio = med([r["usage"]["totalTokens"] for r in sel]) / med([r["usage"]["totalTokens"] for r in full])
    tests_ratio = med([r["verifyLedger"]["selectedCount"] for r in sel]) / med([r["verifyLedger"]["totalTests"] for r in sel])

    pass_sel = sum(1 for r in sel if r["hiddenPass"] and r["visiblePass"])
    pass_naive = sum(1 for r in rows if r["mode"] == "naive" and r["hiddenPass"] and r["visiblePass"])

    big = [
        [f"{(bytes_ratio - 1) * 100:.0f}%", "验证反馈字节 · selected vs full"],
        [f"{(ms_ratio - 1) * 100:.0f}%", "验证工具耗时 · selected vs full"],
        [f"{pass_sel} / {len(sel)}",
         "选测 20 次 · 隐藏验收 + 全套回归"],
    ]

    payload = {
        "table": table,
        "big_numbers": big,
        "demo_full": demo_line(run, "t1", 1, "full"),
        "demo_selected": demo_line(run, "t1", 1, "selected"),
        "quality": json.loads((ROOT / "eval" / "selection_quality.json").read_text())
        if (ROOT / "eval" / "selection_quality.json").exists() else None,
        "numbers": {
            "bytes": {m: med([r["verifyLedger"]["bytes"] for r in rows if r["mode"] == m]) for m in MODES},
            "ms": {m: med([r["verifyLedger"]["durationMs"] for r in rows if r["mode"] == m]) for m in MODES},
            "tokens": {m: med([r["usage"]["totalTokens"] for r in rows if r["mode"] == m]) for m in MODES},
            "tests": {m: med([r["verifyLedger"]["selectedCount"] for r in rows if r["mode"] == m]) for m in MODES},
            "total": med([r["verifyLedger"]["totalTests"] for r in rows]),
            "wall": {m: med([r["wallMs"] for r in rows if r["mode"] == m]) for m in MODES},
            "ratios": {"bytes": bytes_ratio, "ms": ms_ratio, "tokens": tok_ratio, "tests": tests_ratio},
            "pass": {m: sum(1 for r in rows if r["mode"] == m and r["hiddenPass"] and r["visiblePass"]) for m in MODES},
            "n": {m: sum(1 for r in rows if r["mode"] == m) for m in MODES},
        },
    }
    out = ROOT / "slides" / "data.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload["numbers"], ensure_ascii=False, indent=2))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
