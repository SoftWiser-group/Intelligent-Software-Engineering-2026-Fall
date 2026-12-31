"""Reproduce both offline tables and retest archived agent repairs without model calls."""

import csv
import platform
import shutil
import sys
import tempfile
from pathlib import Path

import pytest
import tiktoken

from agent_pilot import QUERIES, RUNS, prepare, verify_patch
from compressor import tokens
from experiment import CAP, FIXTURES, RESULTS, TASKS, collect, load_log, paired, sweep
from evidence import check_cart, check_booking, check_pilot, load
from booking_study import collect_booking, evaluate_booking, detail_limits


def compare_rows(path, rows):
    with path.open(encoding="utf-8-sig", newline="") as f:
        saved = list(csv.DictReader(f))
    assert len(saved) == len(rows), f"Row count differs in {path.name}"
    for k, (old, new) in enumerate(zip(saved, rows), start=2):
        assert old == {key: str(val) for key, val in new.items()}, (path.name, k, old, new)


def offline():
    dest = RESULTS / "offline"
    for fresh in (False, True):
        logs = collect(fresh)
        rows, report = paired(logs)
        assert (
            len({(r["order"], r["goal"], r["cues"], r["policy"]) for r in rows}) == len(rows) == 108
        )
        compare_rows(dest / "paired.csv", rows)
        assert report == load(dest / "paired.json"), "Summary or example differs from paired.json"
        grid = sweep(logs)
        compare_rows(dest / "budget.csv", grid)
        assert not any(row["over_cap"] for row in grid)
        label = "Fresh pytest" if fresh else "Archived logs"
        print(f"{label}: matched {len(rows)} paired rows, {len(grid)} budget summaries.")
        if not fresh:
            example = logs[0]
            sizes = [
                tokens(example.select("shipping", CAP, m)[0]) for m in ("raw", "clean", "task")
            ]
            minimum = min(
                tokens(example.show([i, j])) for i in (1, 2, 3) for j in (1, 2, 3) if i != j
            )
            assert sizes == [250, 159, 69] and minimum == 110
            print("  raw, clean, shipping:", *sizes, "| minimum two details:", minimum)
            for key, data in report["summary"].items():
                print(f"  {key:14s} {data['hits']:2}/{data['trials']} hits")


def booking():
    for fresh in (False, True):
        logs = collect_booking(fresh)
        rows = evaluate_booking(logs)
        compare_rows(RESULTS / "offline" / "booking.csv", rows)
        label = "Fresh pytest" if fresh else "Archived logs"
        print(
            f"{label}: matched {len(rows)} booking rows, max one / min two={detail_limits(logs)}."
        )


def pilot(base):
    dest = RESULTS / "pilot"
    before = load_log(FIXTURES / "pilot_before.txt")
    assert before.names == list(TASKS)
    assert "1 passed" in (dest / "after.txt").read_text(encoding="utf-8")
    assert "2 passed" in (dest / "verified.txt").read_text(encoding="utf-8")
    sessions = load(dest / "sessions.json")
    records = load(dest / "results.json")
    assert set(sessions) == set(RUNS) == {r["run"] for r in records}
    assert len(records) == len(set(RUNS.values())) == 9
    prepare(base)
    verified = []
    for saved in records:
        run = saved["run"]
        target, policy = RUNS[run]
        session = sessions[run]
        assert session["task"] == QUERIES[target]
        events = session["events"]
        assert events[0]["command"] == "test" and events[-1]["command"] == "check", run
        first = before.select(session["task"], CAP, policy)[0]
        expected = [first]
        for item in events[1:-1]:
            action, n = item["command"].split()
            assert action == "read"
            expected.append(before.read(int(n)))
        expected.append("PASS")
        for entry, msg in zip(events, expected, strict=True):
            assert entry["message"] == msg and entry["tokens"] == tokens(msg), run
        folder = base / run
        shutil.copyfile(FIXTURES / "repairs" / f"{target}.py", folder / "cart.py")
        passed = verify_patch(folder, target)
        actual = dict(
            run=run,
            target=target,
            policy=policy,
            first=tokens(first),
            reads=len(events) - 2,
            observation=sum(tokens(m) for m in expected[:-1]),
            checks=1,
            checked=events[-1]["message"],
            regression=passed,
        )
        assert passed and actual == saved, (run, actual, saved)
        verified.append(actual)
        print(f"  {run} {target:8s} {policy:5s} test+regression PASS, log={actual['observation']}")
    print(f"{len(verified)}/9 saved repairs passed the target and extra checks.")
    for name in ("raw", "fixed", "task"):
        group = [r for r in verified if r["policy"] == name]
        total = sum(r["observation"] for r in group)
        initial = sum(r["first"] for r in group)
        reads = sum(r["reads"] for r in group)
        print(
            f"  {name:5s} first={initial} reads={reads} read_tokens={total - initial} total={total}"
        )


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Do not use -O. This verifier relies on assertions.")
    print(
        f"Python {platform.python_version()} / pytest {pytest.__version__} / tiktoken {tiktoken.__version__}"
    )
    check_cart()
    check_pilot()
    check_booking()
    offline()
    booking()
    with tempfile.TemporaryDirectory() as tmp:
        pilot(Path(tmp) / "pilot")
    print("Verified saved evidence. No new model calls.")
