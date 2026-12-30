"""Post-hoc robustness check. Does not participate in candidate selection."""
import argparse
import json
import subprocess
import sys
from itertools import combinations
from pathlib import Path

from benchmark.hardswe_bench40 import get_hardswe40_tasks
from src.sandbox import RepoSandbox

# The oracle is unambiguous on sorted lists of distinct integers.
AUDIT = """
import importlib, json, sys
sys.path.insert(0, sys.argv[1])
search = getattr(importlib.import_module(sys.argv[2]), sys.argv[3])
mismatches = []
for items, key in json.load(sys.stdin):
    expected = items.index(key) if key in items else -1
    try:
        got = search(items, key)
    except Exception as exc:
        got = type(exc).__name__
    if got != expected:
        mismatches.append(dict(items=items, key=key, expected=expected, got=got))
print(json.dumps(mismatches))
"""


def replay(files, diff):
    """Apply the unified diffs emitted by compute_diff_stats, checking context."""
    result = files.copy()
    current = None
    for line in diff.splitlines():
        if line.startswith("--- a/"):
            current = line[6:]
            lines = result[current].splitlines()
            offset = 0
        elif line.startswith("+++ b/"):
            if line[6:] != current:
                raise ValueError("unexpected target")
        elif line.startswith("@@ "):
            offset = int(line.split()[2][1:].split(",")[0]) - 1
        elif line.startswith("+"):
            lines.insert(offset, line[1:])
            offset += 1
        elif line.startswith(("-", " ")):
            if lines[offset] != line[1:]:
                raise ValueError("unexpected diff context")
            if line.startswith("-"):
                lines.pop(offset)
            else:
                offset += 1
        else:
            raise ValueError("unsupported diff")
        result[current] = "\n".join(lines) + "\n"
    return result


def audit(root):
    traces = json.loads((root / "main/traces.json").read_text(encoding="utf-8"))
    examples = [(items, key) for n in range(6)
                for items in combinations(range(5), n) for key in range(-1, 6)]
    tasks = {t["task_id"]: t for t in get_hardswe40_tasks()}
    output = {}
    for tid, module, func in [("HSB-25", "mod_a", "bsearch"), ("HSB-33", "core", "binary_search")]:
        diff = traces[tid]["PatchGraph-v4 (SP-CV)"]["diff"]
        task = tasks[tid]
        repo = RepoSandbox(replay(task["files"], diff))
        try:
            repo.apply_patch("holdout_eval.py", task["holdout_tests"])
            if not repo.run_tests().passed or not repo.run_tests("holdout_eval.py").passed:
                raise ValueError(f"Cannot reproduce {tid}")
            proc = subprocess.run(
                [sys.executable, "-I", "-B", "-c", AUDIT, repo.temp_dir, module, func],
                cwd=repo.temp_dir, text=True, input=json.dumps(examples),
                capture_output=True, timeout=5, check=True)
            errors = json.loads(proc.stdout)
            output[tid] = dict(total=len(examples), failed=len(errors), mismatches=errors)
            print(tid, len(errors), "mismatches in", len(examples), "checks")
        finally:
            repo.cleanup()
    (root / "search_audit.json").write_text(
        json.dumps(output, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path("runs"))
    audit(parser.parse_args().folder)
