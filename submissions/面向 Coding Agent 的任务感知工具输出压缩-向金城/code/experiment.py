"""Paired replay of pytest failures. No model calls or modifications to saved runs."""

import argparse
import csv
import itertools
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

from compressor import DEFAULT_CAP, FailureLog, tokens

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"
RESULTS = ROOT / "results"
TASKS = {
    "test_reward_points": ("消费 50 元只记了 5 分", "reward"),
    "test_coupon_total": ("八折券没有生效", "coupon"),
    "test_shipping_threshold": ("满 100 元还收运费", "shipping"),
}
ORDERS = list(itertools.permutations(TASKS))
CUES = ("unique", "two", "none")
POLICIES = ("fixed", "task")
CAP = DEFAULT_CAP
BUDGETS = (28, 64, 69, 79, 80, 110, 120, 159)


def pytest_run(folder, *nodes):
    """Keep the log format stable and avoid loading unrelated local plugins."""
    cmd = [
        sys.executable,
        "-B",
        "-m",
        "pytest",
        "-q",
        "--tb=short",
        "--color=no",
        "-p",
        "no:cacheprovider",
        *nodes,
    ]
    env = dict(
        os.environ,
        PYTHONUTF8="1",
        PYTHONDONTWRITEBYTECODE="1",
        COLUMNS="80",
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
        PYTEST_ADDOPTS="",
    )
    p = subprocess.run(cmd, cwd=folder, env=env, capture_output=True, encoding="utf-8", timeout=60)
    if p.returncode not in (0, 1):
        raise RuntimeError(p.stdout + "\n" + p.stderr)
    return p.stdout, p.returncode


def run_pytest(order, folder=ROOT):
    raw, rc = pytest_run(folder, *["test_cart.py::" + n for n in order])
    result = FailureLog.parse(raw, rc)
    if result.names != list(order):
        raise RuntimeError("Expected the three original failures in order.\n" + raw)
    return result


def load_log(path):
    return FailureLog.parse(path.read_text(encoding="utf-8-sig"), 1)


def collect(fresh=False):
    logs = []
    for k, order in enumerate(ORDERS, 1):
        log = run_pytest(order) if fresh else load_log(FIXTURES / f"order{k}.txt")
        if log.names != list(order):
            raise ValueError(f"Wrong order or unsupported log format in run {k}")
        logs.append(log)
    return logs


def variants(goal):
    zh, tag = TASKS[goal]
    nxt = (list(TASKS).index(goal) + 1) % len(TASKS)
    distractor = list(TASKS.values())[nxt][1]
    return {"unique": f"{zh} ({tag})", "two": f"{zh} ({tag} {distractor})", "none": zh}


def evaluate(logs, cap=CAP):
    records, examples = [], {}
    for k, log in enumerate(logs, 1):
        for goal in TASKS:
            for cues, query in variants(goal).items():
                for policy in POLICIES:
                    msg, ids = log.select(query, cap, policy)
                    size = tokens(msg)
                    # Selection sees the query only. Use the target label for scoring afterwards.
                    target = log.names.index(goal) + 1
                    hit = int(target in ids and log.blocks[target - 1] in msg)
                    records.append(
                        dict(
                            order=k,
                            goal=goal,
                            query=query,
                            cues=cues,
                            policy=policy,
                            first_tokens=size,
                            shown=" ".join(map(str, ids)),
                            hit=hit,
                        )
                    )
                    if k == 1 and goal == "test_shipping_threshold":
                        examples[f"{cues}_{policy}"] = dict(query=query, message=msg, tokens=size)
    return records, examples


def groups(records):
    for cues, policy in itertools.product(CUES, POLICIES):
        part = [r for r in records if r["cues"] == cues and r["policy"] == policy]
        yield cues, policy, part


def paired(logs):
    rows, example = evaluate(logs)
    summary = {}
    for cues, policy, part in groups(rows):
        counts = Counter(r["first_tokens"] for r in part)
        total = sum(r["first_tokens"] for r in part)
        summary[f"{cues}_{policy}"] = dict(
            hits=sum(r["hit"] for r in part),
            trials=len(part),
            total=total,
            mean=round(total / len(part), 2),
            counts={str(n): counts[n] for n in sorted({r["first_tokens"] for r in rows})},
        )
    return rows, dict(first_return_cap=CAP, summary=summary, shipping_example=example)


def sweep(logs):
    """Additional sensitivity analysis. No guesses about an agent's later actions."""
    totals = []
    for cap in BUDGETS:
        records, _ = evaluate(logs, cap)
        for cues, policy, part in groups(records):
            sizes = [r["first_tokens"] for r in part]
            totals.append(
                dict(
                    cap=cap,
                    cues=cues,
                    policy=policy,
                    trials=len(part),
                    hits=sum(r["hit"] for r in part),
                    first_total=sum(sizes),
                    first_mean=round(sum(sizes) / len(part), 2),
                    directory_only=sum(not r["shown"] for r in part),
                    over_cap=sum(n > cap for n in sizes),
                )
            )
    return totals


def save_csv(path, records):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true", help="run pytest in all six orders")
    parser.add_argument("--out", type=Path, help="write results to a new directory")
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error("Choose a new output directory. Existing files are never replaced.")
    logs = collect(args.fresh)
    rows, report = paired(logs)
    for name, item in report["summary"].items():
        print(f"{name:14s} {item['hits']:2}/{item['trials']} hits, {item['total']:4} first tokens")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        save_csv(args.out / "paired.csv", rows)
        save_csv(args.out / "budget.csv", sweep(logs))
        (args.out / "paired.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        for k, log in enumerate(logs, 1):
            (args.out / f"order{k}.txt").write_text(log.raw, encoding="utf-8")


if __name__ == "__main__":
    main()
