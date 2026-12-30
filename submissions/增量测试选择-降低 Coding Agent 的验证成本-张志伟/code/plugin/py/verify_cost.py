#!/usr/bin/env python3
"""Verification-cost core for the dsh-verify-cost plugin.

Modes
  full      run the whole suite
  selected  run only the tests whose coverage intersects the diff
  budget    skip runs that no test can exercise (docs/config-only), else selected
  naive     ablation baseline: filename-matched tests only, no coverage map

The coverage map is produced once per repository by bench/build_map.py:
  {"tests": {"tests/test_calc.py::test_mean[0]": {"faultlib/calc.py": "1,2,9"}}, "total": 118}
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

MAX_TEXT = 12_000
DOC_SUFFIXES = {".md", ".rst", ".txt"}
IGNORE_PREFIXES = (".verify/", ".git/", "__pycache__/", ".pytest_cache/")


def git(cwd: str, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return proc.stdout if proc.returncode == 0 else ""


def changed_lines(cwd: str) -> dict[str, set[int]]:
    """Map repo-relative path -> changed new-file line numbers (untracked = all lines)."""
    out: dict[str, set[int]] = {}
    diff = git(cwd, "diff", "-U0", "--no-color", "--relative")
    current = None
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:]
            if current.startswith(IGNORE_PREFIXES):
                current = None
            else:
                out.setdefault(current, set())
        elif line.startswith("@@") and current:
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            if not m:
                continue
            start = int(m.group(1))
            count = int(m.group(2) or "1")
            out[current].update(range(start, start + max(count, 1)))
    untracked = git(cwd, "ls-files", "--others", "--exclude-standard").splitlines()
    for rel in untracked:
        if rel.startswith(IGNORE_PREFIXES) or not Path(cwd, rel).is_file():
            continue
        try:
            n = sum(1 for _ in open(Path(cwd, rel), encoding="utf-8", errors="ignore"))
        except OSError:
            n = 1
        out.setdefault(rel, set()).update(range(1, n + 1))
    return {k: v for k, v in out.items() if v}


def load_map(cwd: str) -> dict:
    path = Path(cwd, ".verify", "map.json")
    if not path.exists():
        return {"tests": {}, "total": 0}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"tests": {}, "total": 0}


def is_docs_only(paths: list[str]) -> bool:
    for rel in paths:
        p = Path(rel)
        if p.suffix.lower() in DOC_SUFFIXES or rel.startswith("docs/"):
            continue
        if p.name in {"README", "LICENSE", "CHANGELOG"}:
            continue
        return False
    return bool(paths)


def covered_pairs(cmap: dict) -> dict[tuple[str, int], set[str]]:
    pair: dict[tuple[str, int], set[str]] = {}
    for test, files in cmap.get("tests", {}).items():
        for rel, spec in files.items():
            for ln in (int(x) for x in str(spec).split(",") if x):
                pair.setdefault((rel, ln), set()).add(test)
    return pair


def name_matched(cwd: str, changed: dict[str, set[int]]) -> list[str]:
    """Filename-only selection: tests/test_<module>.py for each changed module."""
    cmap = load_map(cwd)
    chosen: set[str] = set()
    for rel in changed:
        stem = Path(rel).stem
        for test in cmap.get("tests", {}):
            prefix = test.split("::", 1)[0]
            if Path(prefix).name in {f"test_{stem}.py", f"{stem}_test.py"}:
                chosen.add(test)
    return sorted(chosen)


def select_tests(cwd: str, changed: dict[str, set[int]]) -> tuple[list[str], int]:
    cmap = load_map(cwd)
    pair = covered_pairs(cmap)
    chosen: set[str] = set()
    uncovered = 0
    for rel, lines in changed.items():
        hit_any = False
        for ln in lines:
            tests = pair.get((rel, ln))
            if tests:
                hit_any = True
                chosen.update(tests)
        if not hit_any and Path(rel).suffix == ".py":
            uncovered += len(lines)
    # Safety net: a change in module M always includes tests/test_M.py, even when
    # the coverage map is stale or the changed line sits in an unexecuted branch.
    chosen.update(name_matched(cwd, changed))
    return sorted(chosen), uncovered


def run_pytest(cwd: str, ids: list[str]) -> tuple[int, str, int, int]:
    cmd = [sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", *ids]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=cwd)
    started = time.time()
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)
    duration = int((time.time() - started) * 1000)
    text = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, text, duration, len(text.encode("utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default=os.environ.get("DSH_VERIFY_MODE", "budget"))
    ap.add_argument("--cwd", default=os.getcwd())
    args = ap.parse_args()
    cwd = os.path.abspath(args.cwd)
    mode = args.mode if args.mode in {"full", "selected", "budget", "naive"} else "budget"

    changed = changed_lines(cwd)
    files = sorted(changed)
    cmap = load_map(cwd)
    total = int(cmap.get("total") or len(cmap.get("tests", {})))

    if not changed:
        result = dict(mode=mode, skipped=True, reason="no change to verify", selected=[],
                      totalTests=total, changedFiles=[], uncoveredLines=0, durationMs=0,
                      bytes=0, exitCode=0, output="",
                      text="verify: no tracked or untracked change; nothing to run.")
        print(json.dumps(result, ensure_ascii=False))
        return 0

    if mode == "budget" and is_docs_only(files):
        result = dict(mode=mode, skipped=True, reason="docs-only diff", selected=[],
                      totalTests=total, changedFiles=files, uncoveredLines=0, durationMs=0,
                      bytes=0, exitCode=0, output="",
                      text=f"verify: skipped {len(files)} documentation file(s); tests cannot exercise a docs-only diff. Marked unverified by design.")
        append_ledger(cwd, result)
        print(json.dumps(result, ensure_ascii=False))
        return 0

    if mode == "full":
        ids, uncovered, reason = [], 0, "full suite"
    elif mode == "naive":
        ids, uncovered, reason = name_matched(cwd, changed), 0, "filename-matched tests"
        if not ids:
            reason = "no filename match; fell back to full suite"
    else:
        ids, uncovered = select_tests(cwd, changed)
        reason = "coverage-matched tests" if ids else "no coverage match; fell back to full suite"
        if not ids:
            ids = []

    code, text, duration, size = run_pytest(cwd, ids)
    head = (f"verify({mode}): {len(ids) if ids else total}/{total} tests, "
            f"{duration / 1000:.1f}s, {size / 1024:.1f}KB, exit={code}, "
            f"changed={len(files)} file(s), uncovered_lines={uncovered}")
    body = text if len(text) <= MAX_TEXT else text[:MAX_TEXT] + f"\n... [truncated {len(text) - MAX_TEXT} chars]"
    rendered = head + "\n---\n" + body

    result = dict(mode=mode, skipped=False, reason=reason, selected=ids, totalTests=total,
                  changedFiles=files, uncoveredLines=uncovered, durationMs=duration,
                  bytes=size, exitCode=code, output=body, text=rendered)
    append_ledger(cwd, result)
    print(json.dumps(result, ensure_ascii=False))
    return 0


def append_ledger(cwd: str, result: dict) -> None:
    try:
        vdir = Path(cwd, ".verify")
        vdir.mkdir(exist_ok=True)
        row = {k: result.get(k) for k in ("mode", "skipped", "reason", "totalTests",
                                          "changedFiles", "uncoveredLines", "durationMs",
                                          "bytes", "exitCode")}
        row["selectedCount"] = len(result.get("selected") or [])
        row["ts"] = int(time.time() * 1000)
        with open(vdir / "ledger.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass


if __name__ == "__main__":
    sys.exit(main())
