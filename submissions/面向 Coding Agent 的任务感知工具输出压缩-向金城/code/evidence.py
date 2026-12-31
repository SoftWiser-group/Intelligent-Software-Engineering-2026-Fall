"""Check the archived measurements using only the Python standard library."""

from collections import Counter
import csv
from itertools import product
import json
import sys

from agent_pilot import RUNS
from booking_study import CONDITIONS, METHODS, NODES, summarize
from experiment import BUDGETS, CAP, CUES, POLICIES, RESULTS, TASKS


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_csv(name):
    with (RESULTS / "offline" / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def check_matrix(rows, keys, dimensions, name):
    """Check the Cartesian product, including missing and duplicate combinations."""
    actual = Counter(tuple(r[k] for k in keys) for r in rows)
    expected = Counter(product(*dimensions))
    require(actual == expected, f"{name}: missing or duplicate combinations")


def check_cart():
    rows = read_csv("paired.csv")
    grid = read_csv("budget.csv")
    report = load(RESULTS / "offline" / "paired.json")
    require(report["first_return_cap"] == CAP, "Wrong cap in paired.json")
    check_matrix(
        rows, ("order", "goal", "cues", "policy"), ("123456", TASKS, CUES, POLICIES), "paired.csv"
    )
    check_matrix(grid, ("cap", "cues", "policy"), (map(str, BUDGETS), CUES, POLICIES), "budget.csv")
    for r in grid:
        require(int(r["trials"]) == 18 and 0 <= int(r["hits"]) <= 18, f"Bad counts: {r}")
        require(round(int(r["first_total"]) / 18, 2) == float(r["first_mean"]), f"Bad mean: {r}")
    for cues, policy in product(CUES, POLICIES):
        subset = [r for r in rows if (r["cues"], r["policy"]) == (cues, policy)]
        summary = report["summary"][f"{cues}_{policy}"]
        sizes = Counter(r["first_tokens"] for r in subset)
        hits = sum(int(r["hit"]) for r in subset)
        total = sum(int(r["first_tokens"]) for r in subset)
        require(
            all(r["hit"] in ("0", "1") and int(r["first_tokens"]) <= CAP for r in subset),
            f"Invalid hit or size: {cues} {policy}",
        )
        require(
            (hits, total, len(subset), round(total / 18, 2), sizes)
            == (
                summary["hits"],
                summary["total"],
                summary["trials"],
                summary["mean"],
                Counter(summary["counts"]),
            ),
            f"paired.json mismatch: {cues} {policy}",
        )
        point = next(
            r for r in grid if (r["cap"], r["cues"], r["policy"]) == (str(CAP), cues, policy)
        )
        require(
            (int(point["hits"]), int(point["first_total"])) == (hits, total),
            f"budget.csv mismatch at {CAP}: {cues} {policy}",
        )
    return report["summary"], grid


def check_pilot():
    sessions = load(RESULTS / "pilot" / "sessions.json")
    results = load(RESULTS / "pilot" / "results.json")
    require(
        set(sessions) == set(RUNS)
        and len(results) == len(RUNS)
        and {r["run"] for r in results} == set(RUNS),
        "Pilot IDs differ",
    )
    totals = {p: dict(first=0, read=0, calls=0, passed=0) for p in ("raw", "fixed", "task")}
    for r in results:
        run = r["run"]
        goal, policy = RUNS[run]
        events = sessions[run]["events"]
        require((goal, policy) == (r["target"], r["policy"]), f"{run}: incorrect label")
        require(
            len(events) >= 2
            and events[0]["command"] == "test"
            and events[-1]["command"] == "check"
            and events[-1]["message"] == r["checked"]
            and all(e["command"].startswith("read ") for e in events[1:-1]),
            f"{run}: invalid test/read/check sequence",
        )
        first = events[0]["tokens"]
        read = sum(e["tokens"] for e in events[1:-1])
        require(
            (first, len(events) - 2, first + read, 1)
            == (r["first"], r["reads"], r["observation"], r["checks"]),
            f"{run}: cost mismatch",
        )
        g = totals[policy]
        g["first"] += first
        g["read"] += read
        g["calls"] += len(events) - 2
        g["passed"] += int(r["checked"] == "PASS" and r["regression"] is True)
    return totals


def check_booking():
    rows = read_csv("booking.csv")
    check_matrix(
        rows,
        ("order", "goal", "condition", "method"),
        ("1234", NODES, CONDITIONS, METHODS),
        "booking.csv",
    )
    for r in rows:
        for key in ("hit", "cap", "first_tokens", "simulated_read", "simulated_total"):
            r[key] = int(r[key])
        require(
            r["hit"] == int(r["shown"] == r["target_id"])
            and 0 < r["first_tokens"] <= r["cap"]
            and r["first_tokens"] + r["simulated_read"] == r["simulated_total"]
            and (r["simulated_read"] == 0) == bool(r["hit"]),
            f"Booking row mismatch: {r}",
        )
    return list(summarize(rows))


def main():
    cart, grid = check_cart()
    pilot = check_pilot()
    booking = check_booking()
    print("Archive only: no pytest execution, tokenizer or model calls.")
    print(f"Cart: 108 selections, {len(grid)} budget summaries. First hits / 18:")
    for cues in CUES:
        print(f"  {cues:8s}", *(f"{p}={cart[cues + '_' + p]['hits']}" for p in POLICIES))
    print("Pilot: 9 saved sessions. First + reads = log tokens:")
    for name, row in pilot.items():
        print(
            f"  {name:5s} {row['first']} + {row['read']} = {row['first'] + row['read']}"
            f"  ({row['calls']} reads, {row['passed']}/3 passed)"
        )
    print("Booking supplement: 192 selections. First hits / 16:")
    for cond in CONDITIONS:
        print(
            f"  {cond:11s}",
            *(f"{r['method']}={r['hits']}" for r in booking if r["condition"] == cond),
        )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as exc:
        sys.exit(f"Archive check failed: {exc}")
