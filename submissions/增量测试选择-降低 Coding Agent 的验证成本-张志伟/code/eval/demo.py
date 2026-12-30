#!/usr/bin/env python3
"""Print the verify tool result for one run, for the slides' demo panel.

Usage: .venv/bin/python eval/demo.py results/main-<UTC> t1 1 full
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    run_dir = Path(sys.argv[1])
    task, rnd, mode = sys.argv[2], int(sys.argv[3]), sys.argv[4]
    raw = run_dir / "raw" / f"r{rnd}-{task}-{mode}.jsonl"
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
            print(json.dumps(result, ensure_ascii=False, indent=2)[:4000])
        else:
            print(str(result)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
