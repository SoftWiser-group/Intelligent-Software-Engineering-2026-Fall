"""Post-presentation stress test on a separate two-file booking example."""

import argparse
import json
from itertools import permutations
from pathlib import Path

from compressor import FailureLog, tokens
from experiment import ROOT, load_log, save_csv, pytest_run

CASE = ROOT / "booking"
CAP = 90
CONDITIONS = ("unique", "shared", "none", "misleading")
METHODS = ("fixed", "task", "task_or_fixed")
NODES = {
    "test_booking_start": "test_booking.py",
    "test_booking_capacity": "test_booking.py",
    "test_cancel_fee": "test_cancel.py",
    "test_cancel_refund": "test_cancel.py",
}


def collect_booking(fresh=False):
    """Rotate each target through every position once, not all 24 permutations."""
    names = list(NODES)
    logs = []
    for i in range(len(names)):
        order = names[i:] + names[:i]
        if fresh:
            raw, rc = pytest_run(CASE, *(NODES[n] + "::" + n for n in order))
            log = FailureLog.parse(raw, rc)
        else:
            log = load_log(CASE / f"order{i + 1}.txt")
        if log.names != order:
            raise ValueError(f"Booking order {i + 1} did not match the expected nodes.\n{log.raw}")
        logs.append(log)
    return logs


def detail_limits(logs):
    singles, pairs = [], []
    for log in logs:
        ids = range(1, len(log.names) + 1)
        singles.extend(tokens(log.show([i])) for i in ids)
        pairs.extend(tokens(log.show([i, j])) for i, j in permutations(ids, 2))
    return max(singles), min(pairs)


def evaluate_booking(logs):
    prompts = json.loads((CASE / "queries.json").read_text(encoding="utf-8"))
    largest, smallest_pair = detail_limits(logs)
    if not largest <= CAP < smallest_pair:
        raise ValueError("The selected budget must allow any one detail and no pair.")
    rows = []
    for order, log in enumerate(logs, 1):
        for goal in NODES:
            for condition in CONDITIONS:
                query = prompts[goal][condition]
                for method in METHODS:
                    choice = log.decide(query, CAP, method)
                    first = tokens(choice.message)
                    if len(choice.selected) > 1 or first > CAP:
                        raise ValueError("The one-detail budget was violated.")
                    # The target label enters only here. The simulated recovery below
                    # is an optimistic cost scenario, never an observed agent action.
                    target = log.names.index(goal) + 1
                    hit = int(
                        target in choice.selected and log.blocks[target - 1] in choice.message
                    )
                    extra = 0 if hit else tokens(log.read(target))
                    rows.append(
                        dict(
                            order=order,
                            goal=goal,
                            condition=condition,
                            query=query,
                            method=method,
                            cap=CAP,
                            reason=choice.reason,
                            shown=choice.selected[0] if choice.selected else "",
                            target_id=target,
                            hit=hit,
                            first_tokens=first,
                            simulated_read=extra,
                            simulated_total=first + extra,
                        )
                    )
    return rows


def summarize(rows):
    for condition in CONDITIONS:
        for method in METHODS:
            part = [r for r in rows if r["condition"] == condition and r["method"] == method]
            yield dict(
                condition=condition,
                method=method,
                cases=len(part),
                hits=sum(r["hit"] for r in part),
                first=sum(r["first_tokens"] for r in part),
                simulated_total=sum(r["simulated_total"] for r in part),
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true", help="run four real pytest orders")
    parser.add_argument("--out", type=Path, help="export logs and results to a new folder")
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error("Output directory already exists. Choose a new path.")
    logs = collect_booking(args.fresh)
    rows = evaluate_booking(logs)
    print(f"Budget={CAP}, max one / min two={detail_limits(logs)}")
    print("condition   method           hits   first   simulated_total")
    for r in summarize(rows):
        print(
            f"{r['condition']:11s} {r['method']:14s} {r['hits']:2}/{r['cases']} "
            f"{r['first']:7} {r['simulated_total']:10}"
        )
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        save_csv(args.out / "booking.csv", rows)
        for i, log in enumerate(logs, 1):
            (args.out / f"order{i}.txt").write_text(log.raw, encoding="utf-8")


if __name__ == "__main__":
    main()
