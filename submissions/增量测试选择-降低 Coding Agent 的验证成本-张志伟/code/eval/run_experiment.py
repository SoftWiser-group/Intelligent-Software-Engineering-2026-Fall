#!/usr/bin/env python3
"""Run the verification-cost experiment against the faultlib benchmark.

For every (task, mode, round) it resets the task repository, starts a fresh
headless DSH session with the plugin's mode selected through DSH_VERIFY_MODE,
records the transcript and usage, then checks acceptance with the hidden test
and the full visible suite.

Usage:
  .venv/bin/python eval/run_experiment.py --rounds 5 --tag main
  .venv/bin/python eval/run_experiment.py --rounds 1 --tag pilot --tasks t1
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "bench" / "work"
HIDDEN = ROOT / "bench" / "hidden"
DSH_HOME = ROOT / ".dsh-home"
DSH = Path("/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh")
PYTHON = ROOT / ".venv" / "bin" / "python"

PROMPT = (
    "Read ISSUE.md, fix the implementation only (do not modify tests), "
    "then call the verify tool once to confirm the fix."
)


def api_key() -> str:
    text = (Path.home() / ".dsh" / ".credentials.yaml").read_text()
    for line in text.splitlines():
        if "sk-" in line:
            return "sk-" + line.split("sk-", 1)[1].strip().strip("\"'")
    raise SystemExit("no API key found in ~/.dsh/.credentials.yaml")


def sh(args, cwd, env=None, timeout=300):
    started = time.monotonic()
    proc = subprocess.run(args, cwd=str(cwd), env=env, timeout=timeout,
                          capture_output=True, text=True)
    return proc, int((time.monotonic() - started) * 1000)


def reset_repo(repo: Path) -> None:
    subprocess.run(["git", "reset", "--hard", "-q"], cwd=str(repo), check=True)
    subprocess.run(["git", "clean", "-fdq", "-e", ".verify/ledger.jsonl"], cwd=str(repo), check=True)
    ledger = repo / ".verify" / "ledger.jsonl"
    if ledger.exists():
        ledger.unlink()


def hidden_ok(repo: Path, task: str, env: dict) -> bool:
    proc = subprocess.run([str(PYTHON), "-m", "pytest", "-q", "-p", "no:cacheprovider",
                           str(HIDDEN / task / "test_hidden.py")],
                          cwd=str(repo), env=env, capture_output=True, text=True, timeout=120)
    return proc.returncode == 0


def visible_ok(repo: Path, env: dict) -> bool:
    proc = subprocess.run([str(PYTHON), "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                          cwd=str(repo), env=env, capture_output=True, text=True, timeout=300)
    return proc.returncode == 0


def parse_run(jsonl: Path) -> dict:
    events = []
    for line in jsonl.read_text().splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    session = next((e.get("sessionId") for e in events if e.get("type") == "session"), None)
    calls = [e for e in events if e.get("type") == "tool_call"]
    results = [e for e in events if e.get("type") == "tool_result"]
    usage = {}
    for e in events:
        if e.get("type") == "status" and e.get("phase") == "step_end" and e.get("usage"):
            usage = e["usage"]
    verify_result = None
    for call, res in zip(calls, results):
        if call.get("tool") == "verify":
            verify_result = res.get("result")
    return {
        "session": session,
        "toolCalls": len(calls),
        "tools": [c.get("tool") for c in calls],
        "verifyCalled": verify_result is not None,
        "verifyResultBytes": len(verify_result.encode()) if isinstance(verify_result, str) else 0,
        "usage": usage,
        "final": next((e.get("text") for e in events if e.get("type") == "final"), ""),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--tasks", default="t1,t2")
    ap.add_argument("--modes", default="full,selected,budget")
    ap.add_argument("--tag", default="main")
    ap.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()

    tasks = [t.strip() for t in args.tasks.split(",") if t.strip()]
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    run_id = f"{args.tag}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    out = ROOT / "results" / run_id
    (out / "raw").mkdir(parents=True)

    base_env = {
        **os.environ,
        "DSH_HOME": str(DSH_HOME),
        "DEEPSEEK_API_KEY": api_key(),
        "DSH_VERIFY_PYTHON": str(PYTHON),
    }
    rows = []
    for round_no in range(1, args.rounds + 1):
        for task in tasks:
            for mode in modes:
                repo = WORK / task
                reset_repo(repo)
                env = {**base_env, "DSH_VERIFY_MODE": mode}
                started = time.monotonic()
                proc, wall = sh([str(DSH), "--profile", "headless", "--approval-policy", "never",
                                 "--json", PROMPT], repo, env=env, timeout=args.timeout)
                elapsed = int((time.monotonic() - started) * 1000)
                raw = out / "raw" / f"r{round_no}-{task}-{mode}.jsonl"
                raw.write_text(proc.stdout)
                (out / "raw" / f"r{round_no}-{task}-{mode}.err").write_text(proc.stderr)
                parsed = parse_run(raw)
                env_after = {**base_env}
                hidden = hidden_ok(repo, task, env_after)
                visible = visible_ok(repo, env_after)
                ledger = []
                ledger_path = repo / ".verify" / "ledger.jsonl"
                if ledger_path.exists():
                    ledger = [json.loads(line) for line in ledger_path.read_text().splitlines() if line.strip()]
                last = ledger[-1] if ledger else {}
                row = {
                    "round": round_no,
                    "task": task,
                    "mode": mode,
                    "exit": proc.returncode,
                    "wallMs": wall,
                    "session": parsed["session"],
                    "toolCalls": parsed["toolCalls"],
                    "tools": parsed["tools"],
                    "verifyCalled": parsed["verifyCalled"],
                    "verifyResultBytes": parsed["verifyResultBytes"],
                    "verifyLedger": last,
                    "usage": parsed["usage"],
                    "hiddenPass": hidden,
                    "visiblePass": visible,
                    "finalPreview": parsed["final"][:600],
                }
                rows.append(row)
                print(json.dumps({k: row[k] for k in ("round", "task", "mode", "exit",
                                                      "wallMs", "toolCalls", "verifyCalled",
                                                      "hiddenPass", "visiblePass")} | {"usage": row["usage"]}),
                      flush=True)
                (out / "rows.json").write_text(json.dumps(rows, indent=2))
    print("written", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
