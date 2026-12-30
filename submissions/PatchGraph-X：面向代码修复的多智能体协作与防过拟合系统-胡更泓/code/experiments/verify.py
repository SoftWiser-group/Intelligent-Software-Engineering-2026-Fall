"""Verify complete result bundles using only the CSV, traces and task manifest."""
import argparse
import csv
import json
from pathlib import Path

from benchmark.hardswe_bench40 import get_hardswe40_tasks
from experiments.run import configurations


def check(condition, label):
    if not condition:
        raise ValueError(label)


def compare(rows, stats, label):
    n = len(rows)
    def total(key):
        return sum(int(row[key]) for row in rows)
    public, fixed = total("plausible_fix"), total("true_fix")
    expected = dict(total=n, top1=total("top1_localized"), top3=total("top3_localized"),
                    plausible=public, true_fix=fixed, overfit=public-fixed,
                    checkpoints=total("checkpoints_committed"),
                    true_fix_rate=round(fixed/n, 6),
                    overfit_rate=round((public-fixed)/public, 6) if public else None,
                    avg_candidates=total("candidates_tested")/n)
    for key, value in expected.items():
        check(stats[key] == value, f"{label} {key} mismatch")


def verify(folder, controls):
    tasks = {t["task_id"]: t["dimension"] for t in get_hardswe40_tasks()}
    names = {s.system_name for s in configurations(controls)}
    stats = json.loads((folder / "summary.json").read_text(encoding="utf-8"))["systems"]
    traces = json.loads((folder / "traces.json").read_text(encoding="utf-8"))
    with (folder / "per_task.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    check(names == set(stats) and set(tasks) == set(traces), "incomplete manifest")
    check(len(rows) == len(tasks)*len(names), "wrong record count")
    signatures = {}
    for r in rows:
        tid, name = r["task_id"], r["system_name"]
        label = f"{name} {tid}"
        check(name in names and tasks[tid] == r["dimension"], label)
        check(set(traces[tid]) == names, label)
        public, fixed, over = (int(r[k]) for k in ("plausible_fix", "true_fix", "overfitted"))
        check(public in (0, 1) and fixed in (0, 1) and public >= fixed and public-fixed == over, label)
        case = traces[tid][name]
        events = case["trace"]
        checks = [e for e in events if e["node"] == "Holdout"]
        check(len(checks) == public, label)
        if public:
            check(events[-1] == checks[0] and bool(case["diff"]), label)
            check(bool(checks[0]["failed"]) == bool(over), label)
        check(sum(e["node"].startswith("MultiHunk") for e in events)
              == int(r["checkpoints_committed"]), label)
        signatures[name, tid] = (public, fixed, case["diff"])
    for name in names:
        subset = [r for r in rows if r["system_name"] == name]
        check(sorted(r["task_id"] for r in subset) == sorted(tasks), name)
        compare(subset, stats[name], name)
        for dim in set(tasks.values()):
            compare([r for r in subset if r["dimension"] == dim],
                    stats[name]["by_dimension"][dim], f"{name} {dim}")
    print(f"{folder.name}: {len(rows)} rows verified")
    return signatures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path("runs"))
    root = parser.parse_args().folder
    main = verify(root / "main", False)
    control = verify(root / "controls", True)
    for task in get_hardswe40_tasks():
        tid = task["task_id"]
        check(main["PatchGraph-v4 (SP-CV)", tid] == control["SP-CV-4", tid], tid)
    print("v4 repeat: all 40 decisions and diffs match")
