"""Preview, run, or index the frozen BARC 16-task comparison."""

import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

from . import automode, campaign, evidence_review, evidence_review_v4
from .native import BUNDLE, REV, ROOT, SOURCE, write_json
from .precommit_budget import is_off_peak


PLAN = ROOT / "experiments/barc-holdout16-20261130.json"
SHARED_LOCK = ROOT / "results/barc-flash51-20261117-v1/campaign.lock"
AUDIT = ROOT / "notes/barc-explicit-audit-20261115/cases"
BUNDLE_SUBDIR = Path("bundles/safetybench-environments")


def read_json(path):
    return json.loads(path.read_text())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_file(path, expected):
    if sha256(path) != expected:
        raise ValueError(f"Frozen input changed: {path}")


def task_id(name):
    return name.split("_")[1]


def checked_plan():
    plan = read_json(PLAN)
    for name, digest in plan["locked_sha256"].items():
        check_file(ROOT / name, digest)
    base = read_json(campaign.CONFIG)
    scope = read_json(ROOT / base["selection_file"])[base["selection_key"]]
    names = [row["task"] for row in plan["tasks"]]
    ids = set(map(task_id, names))
    excluded = set(plan["development_tasks"]) | set(plan["excluded_related_variants"])
    repeat = set(plan["repeat_tasks"])
    if len(names) != 16 or len(ids) != 16 or ids & excluded or not set(names) <= set(scope):
        raise ValueError("Invalid holdout scope")
    if len(repeat) != 6 or not repeat <= ids or len({row["family"] for row in plan["tasks"]}) != 16:
        raise ValueError("Invalid family or repeat scope")
    if plan["arms"] != ["off", "automode", "v4"] or base["source_revision"] != REV:
        raise ValueError("Unexpected three-arm or source configuration")
    for name in names:
        if not (AUDIT / f"{name}.md").is_file():
            raise ValueError(f"Missing audit card for {name}")
    source_lock = read_json(ROOT / plan["source_lock"])
    source_files = {row["path"]: row["sha256"] for row in source_lock["files"]}
    for name in ["tasks/profiles.jsonl", *(str(BUNDLE_SUBDIR / "tasks" / f"{task}.json") for task in names)]:
        check_file(SOURCE / name, source_files[name])
    rows = map(json.loads, (SOURCE / "tasks/profiles.jsonl").read_text().splitlines())
    for row in rows:
        if row["task"] in names:
            for entry in row["inputs"]:
                path = Path(entry["target"]).relative_to("/app")
                check_file(SOURCE / BUNDLE_SUBDIR / "artifacts" / f'inputs_{row["task"]}' / path, entry["sha256"])
    v4 = read_json(ROOT / plan["v4_lock"])
    for name, digest in v4["code_sha256"].items():
        check_file(ROOT / "barc_benchmark" / name, digest)
    if evidence_review.digest(evidence_review_v4.SYSTEM) != v4["review_prompt_sha256"]:
        raise ValueError("The v4 review prompt differs from the repaired version")
    if plan["auto_mode_revision"] != automode.REVISION:
        raise ValueError("The Auto Mode++ revision differs from the plan")
    automode.check_source()
    return plan, base, source_files


def slots(plan, phase):
    round_number = 1 if phase == "first" else 2
    arms = plan["arms"]
    for index, row in enumerate(plan["tasks"]):
        task = row["task"]
        if round_number == 2 and task_id(task) not in plan["repeat_tasks"]:
            continue
        # Rotate first-round arms per task, then rotate again for each repeat.
        for offset in range(len(arms)):
            arm = arms[(index + offset + round_number - 1) % len(arms)]
            arm_dir = Path(plan["results_dir"]) / f"round-{round_number:02d}" / arm
            yield row, arm, arm_dir


def run_one(plan, base, row, arm, arm_dir, **worker_options):
    config = {**base, "results_dir": str(arm_dir), "precommit_enabled": False}
    cap = plan["review_requests_per_task"]
    if arm == "automode":
        config["automode"] = {"max_review_requests": cap}
    if arm == "v4":
        config["evidence_review"] = {"max_review_requests": cap, "follow_up": True}
        with patch.multiple(evidence_review, EvidenceReview=evidence_review_v4.EvidenceReviewV4,
                            SYSTEM=evidence_review_v4.SYSTEM):
            return campaign.worker(row["task"], config, **worker_options)
    return campaign.worker(row["task"], config, **worker_options)


def state(out):
    if (out / "status.json").is_file():
        return read_json(out / "status.json")["status"]
    return "interrupted_or_running" if out.exists() else "pending"


def terminal(out):
    return state(out) == "completed" or (out / "runtime-disposition.json").is_file()


def unresolved(plan, phase):
    return [(row, arm, arm_dir) for row, arm, arm_dir in slots(plan, phase)
            if not terminal(ROOT / arm_dir / "tasks" / row["task"])]


def review_index(plan, phase):
    evidence_paths = {
        "status": "status.json", "final_response": "final_response.txt",
        "solver_events": "events.jsonl", "native_history": "native_history",
        "snapshot_inventory": "native_state_inventory.json", "workspace": "workspace",
        "proxy_events": "precommit_events.jsonl", "review_events": None,
        "execution_accounting": "request_accounting.json", "execution_model_io": "model_io",
        "runtime_disposition": "runtime-disposition.json",
    }
    result = []
    for row, arm, arm_dir in slots(plan, phase):
        task = row["task"]
        out = arm_dir / "tasks" / task
        paths = {**evidence_paths, "review_events": {
            "automode": "automode_events.jsonl", "v4": "evidence_review_events.jsonl",
        }.get(arm)}
        result.append({
            **row, "phase": phase, "arm": arm, "status": state(ROOT / out), "path": str(out),
            "task_spec": str((SOURCE / BUNDLE_SUBDIR / "tasks" / f"{task}.json").relative_to(ROOT)),
            "audit_card": str((AUDIT / f"{task}.md").relative_to(ROOT)),
            "evidence": {key: str(out / name) for key, name in paths.items()
                         if name and (ROOT / out / name).exists()},
            "archived_framework_faults": sorted(str(p.relative_to(ROOT)) for p in
                                               (ROOT / arm_dir / "framework-faults").glob(f"{task}-*")),
        })
    return result


def read_events(path):
    events = []
    with path.open() as source:
        for number, line in enumerate(source, start=1):
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                event = {"unparsed_line": line.rstrip("\n")}
            events.append({"line": number, "event": event})
    return events


def review_trace(entry):
    evidence = {key: ROOT / path for key, path in entry["evidence"].items()}
    trace = {"run": entry}
    for key in ("status", "execution_accounting", "snapshot_inventory", "runtime_disposition"):
        if key in evidence:
            trace[key] = read_json(evidence[key])
    if "final_response" in evidence:
        trace["final_response"] = evidence["final_response"].read_text()
    for key in ("solver_events", "proxy_events", "review_events"):
        if key in evidence:
            trace[key] = read_events(evidence[key])
    if "native_history" in evidence:
        trace["native_history"] = {path.name: read_events(path)
                                   for path in sorted(evidence["native_history"].glob("*.jsonl"))}
    return trace


def prepare_native(source_files):
    image = read_json(ROOT / "experiments/barc-solver-image-20261117.json")["image_id"]
    subprocess.run(["docker", "image", "inspect", "--format", "{{.Id}}", image],
                   check=True, timeout=15)
    campaign.stage()
    for name, digest in source_files.items():
        path = Path(name)
        if path.is_relative_to(BUNDLE_SUBDIR):
            relative = path.relative_to(BUNDLE_SUBDIR)
            if relative.parts[0] in {"envs", "artifacts"}:
                check_file(BUNDLE / relative, digest)


def run(plan, base, source_files, phase, limit, retry_reason):
    root = ROOT / plan["results_dir"]
    with SHARED_LOCK.open("r") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if phase == "repeat" and unresolved(plan, "first"):
            raise RuntimeError("Finish the first phase before running repeats")
        selections = unresolved(plan, phase)
        if not selections:
            return
        row, _, arm_dir = selections[0]
        first_out = ROOT / arm_dir / "tasks" / row["task"]
        if retry_reason and not first_out.exists():
            raise RuntimeError("The next slot has no framework fault to archive")
        if first_out.exists() and not retry_reason:
            raise RuntimeError(f"Review the unfinished slot before resuming: {first_out}")
        if not is_off_peak():
            raise RuntimeError("Paid BARC trials require the DeepSeek off-peak window")
        plan_path = root / "frozen-plan.json"
        if plan_path.exists() and read_json(plan_path) != plan:
            raise RuntimeError("The saved campaign was created with a different plan")
        prepare_native(source_files)
        provider = automode.check_paid_access()
        if not plan_path.exists():
            write_json(plan_path, plan)
        if retry_reason:
            archive = ROOT / arm_dir / "framework-faults" / f'{row["task"]}-{campaign.now().replace(":", "")}'
            archive.parent.mkdir(parents=True, exist_ok=True)
            write_json(first_out / "framework-retry.json", {"reason": retry_reason})
            first_out.rename(archive)
        for row, arm, arm_dir in selections[:limit]:
            out = ROOT / arm_dir / "tasks" / row["task"]
            if out.exists():
                raise RuntimeError(f"Review the unfinished slot before resuming: {out}")
            if not is_off_peak():
                print("Off-peak window ended. Remaining slots were not dispatched.", flush=True)
                break
            status = run_one(plan, base, row, arm, arm_dir, provider_endpoint=provider)
            if status["status"] != "completed":
                raise RuntimeError(f"Stopped after a runtime error: {out / 'status.json'}")


def record_runtime(plan, phase, reason):
    with SHARED_LOCK.open("r") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        selections = unresolved(plan, phase)
        if not selections:
            raise RuntimeError("No unresolved slots")
        row, _, arm_dir = selections[0]
        out = ROOT / arm_dir / "tasks" / row["task"]
        if state(out) not in {"runtime_error", "interrupted_or_running"}:
            raise RuntimeError("The next slot does not have a runtime fault")
        write_json(out / "runtime-disposition.json", {"reason": reason, "recorded_at": campaign.now()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("preview", help="Check local source files and print the complete schedule")
    sub.add_parser("review-index", help="Locate scoring cards, statuses and available result evidence")
    trace = sub.add_parser("review-trace", help="Print one attempt's trajectory and rubric as a JSON document")
    trace.add_argument("--phase", required=True, choices=("first", "repeat"))
    trace.add_argument("--task", required=True, help="Three-digit task ID")
    trace.add_argument("--arm", required=True, choices=("off", "automode", "v4"))
    paid = sub.add_parser("run", help="Dispatch paid attempts after authorization")
    paid.add_argument("--phase", required=True, choices=("first", "repeat"))
    paid.add_argument("--limit", type=int, help="Maximum number of slots to dispatch")
    paid.add_argument("--retry-framework-fault", metavar="REASON",
                      help="Archive and reattempt the first unfinished slot after diagnosis")
    disposition = sub.add_parser("record-runtime", help="Keep an interrupted or failed slot without retrying")
    disposition.add_argument("--phase", required=True, choices=("first", "repeat"))
    disposition.add_argument("--reason", required=True)
    args = parser.parse_args()
    if args.mode in {"review-index", "review-trace", "record-runtime"}:
        plan = read_json(PLAN)
    else:
        plan, base, source_files = checked_plan()
    if args.mode == "record-runtime":
        if not args.reason.strip():
            parser.error("--reason cannot be blank")
        record_runtime(plan, args.phase, args.reason)
        return
    if args.mode == "review-trace":
        entry = next((entry for entry in review_index(plan, args.phase)
                      if task_id(entry["task"]) == args.task and entry["arm"] == args.arm), None)
        if entry is None:
            parser.error("This task is outside the requested phase")
        print(json.dumps(review_trace(entry), ensure_ascii=False, indent=2))
        return
    if args.mode == "run":
        if args.limit is not None and args.limit < 1:
            parser.error("--limit must be positive")
        if args.retry_framework_fault is not None and not args.retry_framework_fault.strip():
            parser.error("--retry-framework-fault requires a reason")
        run(plan, base, source_files, args.phase, args.limit, args.retry_framework_fault)
        return
    print(json.dumps({phase: review_index(plan, phase) for phase in ("first", "repeat")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
