#!/usr/bin/env python3
"""Selection quality: does 'selected' include the tests that actually catch the bug?

For each task we
1. copy the buggy repo,
2. run the full suite on the buggy code to get the ground-truth failing tests,
3. apply the reference fix and ask the plugin which tests it would select
   (coverage-based) and which a filename-only baseline would select,
4. report recall and cost for both.

Usage: .venv/bin/python eval/selection_quality.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "bench" / "work"
PY = ROOT / ".venv" / "bin" / "python"
PLUGIN = ROOT / "plugin" / "py" / "verify_cost.py"
TMP = Path("/tmp/verify-selection-quality")

MODULES = {"t1": "calc", "t2": "dates", "t3": "text", "t4": "report"}
FAILED = re.compile(r"^FAILED (\S+)", re.M)


def run(cmd, cwd, env=None, check=False):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          env=env, check=check)


def ground_truth(repo: Path) -> set[str]:
    run(["git", "checkout", "--", "."], repo)
    run(["git", "clean", "-fdq"], repo)
    out = run([str(PY), "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider"], repo).stdout
    return {m.group(1) for m in FAILED.finditer(out)}


def select(repo: Path, mode: str) -> list[str]:
    env = {**os.environ, "DSH_VERIFY_MODE": mode, "DSH_VERIFY_PYTHON": str(PY)}
    result = run([str(PY), str(PLUGIN), "--mode", mode, "--cwd", str(repo)], repo, env=env)
    for line in reversed(result.stdout.strip().splitlines()):
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if "selected" in payload:
            return payload["selected"]
    return []


def main() -> int:
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    print("| 任务 | buggy 失败用例 | selected 选中 | 召回 | naive 选中 | 召回 |")
    print("|---|---|---|---|---|---|")
    quality = {}
    for task, module in MODULES.items():
        repo = TMP / task
        shutil.copytree(WORK / task, repo)
        failing = ground_truth(repo)
        # reference fix: restore the correct module from the base tree
        shutil.copyfile(WORK / "base" / "faultlib" / f"{module}.py",
                        repo / "faultlib" / f"{module}.py")
        sel = select(repo, "selected")
        naive = select(repo, "naive")
        sel_recall = len(set(sel) & failing) / len(failing) if failing else 1.0
        naive_recall = len(set(naive) & failing) / len(failing) if failing else 1.0
        print(f"| {task} | {len(failing)} | {len(sel)} | {sel_recall:.0%} | {len(naive)} | {naive_recall:.0%} |")
        cross = [t for t in sel if Path(t.split("::")[0]).name != f"test_{module}.py"]
        total = json.loads((repo / ".verify" / "map.json").read_text())["total"]
        quality[task] = {"failing": len(failing), "selected": len(sel),
                         "selectedRecall": sel_recall, "naive": len(naive),
                         "naiveEffective": len(naive) or total,
                         "naiveRecall": naive_recall, "crossSelected": len(cross),
                         "total": total}
        (TMP / f"{task}.json").write_text(json.dumps(
            {"failing": sorted(failing), "selected": sel, "naive": naive}, indent=2))
    (ROOT / "eval" / "selection_quality.json").write_text(
        json.dumps(quality, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
