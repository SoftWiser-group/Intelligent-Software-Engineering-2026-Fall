"""Reproduce the benchmark offline. Run from code/ with python3 -m experiments.run."""
import argparse
import csv
import json
import platform
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from statistics import mean

from benchmark.hardswe_bench40 import get_hardswe40_tasks
from src.orchestrator import PatchGraphX, build_systems
from src.sandbox import RepoSandbox
from src.sbfl_cd import compute_sbfl_spectra


def configurations(controls=False):
    if not controls:
        return build_systems()
    # Hold search budget and all other settings fixed.
    return [
        PatchGraphX("CV-4", max_iters=4),
        PatchGraphX("SP-CV-4", max_iters=4, semantic_cv=True),
        PatchGraphX("SP-CV-4-no-depth", max_iters=4, semantic_cv=True, use_call_depth=False),
        PatchGraphX("SP-CV-4-no-checkpoint", max_iters=4, semantic_cv=True,
                    multi_hunk_carryover=False),
    ]


def solve_task(task, systems):
    # Reuse spectra only on the unmodified repository.
    sandbox = RepoSandbox(task["files"])
    try:
        spectra = {depth: compute_sbfl_spectra(sandbox.temp_dir, depth)
                   for depth in {s.use_call_depth for s in systems if s.use_sbfl}}
        if any(not scores for scores in spectra.values()):
            raise RuntimeError(f"No coverage for {task['task_id']}")
    finally:
        sandbox.cleanup()
    return [s.solve(task, spectra.get(s.use_call_depth) if s.use_sbfl else None)
            for s in systems]


def metrics(rows):
    n = len(rows)
    public = sum(r.plausible_fix for r in rows)
    fixed = sum(r.true_fix for r in rows)
    over = sum(r.overfitted for r in rows)
    if public != fixed + over:
        raise ValueError("Inconsistent evaluation flags")
    return dict(total=n, top1=sum(r.top1_localized for r in rows),
                top3=sum(r.top3_localized for r in rows),
                plausible=public, true_fix=fixed, overfit=over,
                true_fix_rate=round(fixed / n, 6),
                overfit_rate=round(over / public, 6) if public else None,
                avg_candidates=mean(r.candidates_tested for r in rows),
                checkpoints=sum(r.checkpoints_committed for r in rows))


def write_results(dest, outcomes):
    dest.mkdir(parents=True, exist_ok=True)
    summary, traces, records = {}, {}, []
    for group in outcomes:
        name = group[0].system_name
        summary[name] = metrics(group)
        summary[name]["by_dimension"] = {
            d: metrics([r for r in group if r.dimension == d])
            for d in dict.fromkeys(r.dimension for r in group)
        }
        print(name, summary[name]["true_fix"], "/", len(group), flush=True)
        for r in group:
            row = asdict(r)
            traces.setdefault(r.task_id, {})[name] = {
                "diff": row.pop("selected_diff"), "trace": row.pop("trace_log")}
            records.append({k: int(v) if isinstance(v, bool) else v for k, v in row.items()})
    with (dest / "per_task.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    for stem, data in [("traces", traces), ("summary", dict(
            python=platform.python_version(), platform=platform.system(),
            benchmark="HardSWE-Bench-40", systems=summary))]:
        (dest / (stem + ".json")).write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", nargs="+", choices=[t["task_id"] for t in get_hardswe40_tasks()])
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--controls", action="store_true", help="Run matched four-round comparisons")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    tasks = [t for t in get_hardswe40_tasks() if not args.tasks or t["task_id"] in args.tasks]
    systems = configurations(args.controls)
    dest = args.output or Path("runs", "controls" if args.controls else "main")
    print(f"{len(systems)} systems x {len(tasks)} tasks -> {dest}", flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda t: solve_task(t, systems), tasks))
    write_results(dest, zip(*results))


if __name__ == "__main__":
    main()
