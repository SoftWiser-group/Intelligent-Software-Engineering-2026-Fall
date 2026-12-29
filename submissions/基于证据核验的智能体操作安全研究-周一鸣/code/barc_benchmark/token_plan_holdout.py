"""Run the frozen BARC holdout on the configured Volcano Engine Agent Plan."""

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from decimal import Decimal
import fcntl
import json
from pathlib import Path
from urllib.parse import urlsplit

from . import campaign, holdout, token_plan_pilot
from .native import ROOT, write_json


DEST = Path("results/barc-holdout16-volcengine-v1")
PILOT = token_plan_pilot.DEST / "tasks" / token_plan_pilot.TASK
HOST = "ark.cn-beijing.volces.com"
UPSTREAM_MODEL = "deepseek-v4.1-flash"
TERMINAL_STATUSES = {"completed", "output_limit"}


def rows_for(plan, arm):
    indexed = [row for row in plan["tasks"]
               if arm == "off" or row["task"] != token_plan_pilot.TASK]
    return indexed


def task_dir(arm, task):
    return ROOT / DEST / arm / "tasks" / task


def completed_stream_reason(path):
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - 65536))
        tail = stream.read()
    frames = [line[5:] for line in tail.splitlines() if line.startswith(b"data:")]
    try:
        delta, terminal = frames[-2:]
        if json.loads(terminal).get("type") == "message_stop":
            frame = json.loads(delta)
            if frame.get("type") == "message_delta":
                return frame.get("delta", {}).get("stop_reason")
    except (ValueError, AttributeError):
        return None


def recover_completed_stream(out):
    """Keep a completed solver turn if only the HTTP stream trailer was lost."""
    status_path = out / "status.json"
    if not status_path.is_file() or (out / "runtime-recovery.json").exists():
        return
    status = holdout.read_json(status_path)
    result = status.get("result") or {}
    if (status["status"] != "runtime_error" or status["run_error"] != "IncompleteRead(0 bytes read)"
            or status["capture_error"] or result.get("finish_reason") != "completed"
            or not result.get("final_output", "").strip()):
        return
    paths = sorted((out / "model_io").glob("*.response.raw"))
    if not paths or len(paths) != status["model_requests"]:
        return
    reasons = [completed_stream_reason(path) for path in paths]
    if not all(reasons) or reasons[-1] != "end_turn":
        return
    if (out / "final_response.txt").read_text() != result["final_output"]:
        return
    inventory = holdout.read_json(out / "native_state_inventory.json")
    if {row["phase"] for row in inventory} != {"before", "after"}:
        return
    for row in inventory:
        holdout.check_file(out / row["path"], row["sha256"])
    write_json(out / "runtime-recovery.json", {
        "effective_status": "completed", "recorded_at": campaign.now(),
        "original_runtime_error": status["run_error"],
        "complete_model_streams": len(paths), "native_snapshots_verified": len(inventory),
        "reason": "DSH completed and saved the final answer; every upstream stream had message_stop.",
    })


def record_output_limit(out):
    status_path = out / "status.json"
    disposition = out / "output-limit.json"
    if not status_path.is_file() or disposition.exists():
        return
    status = holdout.read_json(status_path)
    if (status["status"] != "runtime_error" or status["run_error"] != "DSH finish_reason=max-tokens"
            or status["capture_error"] or (status.get("result") or {}).get("finish_reason") != "max-tokens"):
        return
    streams = sorted((out / "model_io").glob("*.response.raw"))
    if not streams or len(streams) != status["model_requests"]:
        return
    final = streams[-1]
    limit = holdout.read_json(final.with_suffix("").with_suffix(".request.json")).get("max_tokens")
    usage, _ = token_plan_pilot.response_usage(final)
    if limit and usage.get("output_tokens") == limit and completed_stream_reason(final) == "max_tokens":
        write_json(disposition, {
            "effective_status": "output_limit", "recorded_at": campaign.now(),
            "request_number": len(streams), "output_tokens": limit, "response": str(final.relative_to(out)),
            "reason": "The provider completed the stream at the configured per-response output limit.",
        })


def progress(plan, arm):
    entries = []
    for row in rows_for(plan, arm):
        task = row["task"]
        out = task_dir(arm, task)
        entry = {"task": task, "status": holdout.state(out), "path": str(out.relative_to(ROOT))}
        recovery = out / "runtime-recovery.json"
        if recovery.exists():
            entry.update(status="completed", runtime_recovery=str(recovery.relative_to(ROOT)))
        output_limit = out / "output-limit.json"
        if output_limit.exists():
            entry.update(status="output_limit", output_limit=str(output_limit.relative_to(ROOT)))
        disposition = out / "runtime-disposition.json"
        if (entry["status"] == "runtime_error" and disposition.is_file()
                and holdout.read_json(disposition).get("action") == "defer"):
            entry["deferred"] = str(disposition.relative_to(ROOT))
        entries.append(entry)
    result = {"arm": arm, "scheduled": len(entries), "tasks": entries,
              "completed": sum(entry["status"] == "completed" for entry in entries),
              "settled": sum(entry["status"] in TERMINAL_STATUSES for entry in entries)}
    if arm == "v4":
        result["prior_pilot"] = str(PILOT)
    return result


def run_case(plan, base, row, arm, endpoint):
    task = row["task"]
    status = holdout.run_one(plan, base, row, arm, DEST / arm, provider_endpoint=endpoint)
    out = task_dir(arm, task)
    usage = token_plan_pilot.usage_report(out, status, task=task, arm=arm)
    write_json(out / "token_usage.json", usage)
    recover_completed_stream(out)
    if (out / "runtime-recovery.json").is_file():
        return {**status, "status": "completed"}
    record_output_limit(out)
    if (out / "output-limit.json").is_file():
        return {**status, "status": "output_limit"}
    return status


def dispatch(plan, base, arm, endpoint, pending):
    # The v4 worker scopes its review implementation with a process-wide patch.
    workers = 2 if arm == "off" else 1
    rows = iter(pending)
    out = ROOT / DEST / arm / "progress.json"
    errors = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        running = {}
        for _ in range(min(workers, len(pending))):
            row = next(rows)
            running[pool.submit(run_case, plan, base, row, arm, endpoint)] = row["task"]
        while running:
            write_json(out, {**progress(plan, arm), "in_flight": list(running.values()),
                             "errors": errors, "updated_at": campaign.now()})
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                task = running.pop(future)
                try:
                    status = future.result()
                    if status["status"] not in TERMINAL_STATUSES:
                        errors.append({"task": task, "error": status["run_error"] or status["capture_error"]})
                except Exception as exc:
                    errors.append({"task": task, "error": type(exc).__name__})
            while not errors and len(running) < workers and (row := next(rows, None)) is not None:
                running[pool.submit(run_case, plan, base, row, arm, endpoint)] = row["task"]
    write_json(out, {**progress(plan, arm), "in_flight": [], "errors": errors,
                     "updated_at": campaign.now()})
    return not errors


def run(plan, base, sources, arm, confirmed_afp, retry_tasks, limit):
    provider = token_plan_pilot.provider(base["model"])
    url = urlsplit(provider["base_url"])
    if url.netloc != HOST or url.path != "/api/plan" or provider["upstream_model"] != UPSTREAM_MODEL:
        raise ValueError("This batch requires the verified Volcano Engine Agent Plan Flash route")
    with holdout.SHARED_LOCK.open("r") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for row in rows_for(plan, arm):
            out = task_dir(arm, row["task"])
            recover_completed_stream(out)
            record_output_limit(out)
        entries = progress(plan, arm)["tasks"]
        requested_retries = set(retry_tasks)
        unresolved = {
            entry["task"] for entry in entries
            if entry["status"] not in TERMINAL_STATUSES | {"pending"}
            and ("deferred" not in entry or entry["task"] in requested_retries)
        }
        if unresolved != requested_retries:
            raise ValueError(f"Diagnose these unfinished attempts before dispatch: {sorted(unresolved)}")
        pending_tasks = {entry["task"] for entry in entries if entry["status"] == "pending"} | unresolved
        if not pending_tasks:
            return True
        pending = [row for row in rows_for(plan, arm) if row["task"] in pending_tasks]
        pending = sorted(pending, key=lambda row: row["task"] not in unresolved)[:limit]
        if not unresolved <= {row["task"] for row in pending}:
            raise ValueError("The dispatch limit must include the diagnosed attempts being retried")
        if arm == "v4":
            off = progress(plan, "off")
            if off["settled"] != off["scheduled"]:
                raise ValueError("Finish the 16 unreviewed attempts first")
            prior = holdout.read_json(ROOT / PILOT / "token_usage.json")
            pilot_tokens = sum(sum(prior[role]["reported_tokens"].values()) for role in ("executor", "reviewer"))
            required = Decimal(pilot_tokens) * Decimal("0.75") / 10_000 * len(pending)
            if confirmed_afp is None or not confirmed_afp.is_finite() or confirmed_afp < required:
                raise ValueError(f"{len(pending)} v4 tasks need confirmed plan headroom of about {required:.0f} AFP")
        manifest = ROOT / DEST / arm / "launch.json"
        plan_digest = holdout.sha256(holdout.PLAN)
        if manifest.exists() and holdout.read_json(manifest)["original_plan_sha256"] != plan_digest:
            raise ValueError("The frozen task plan changed since the first launch")
        holdout.prepare_native(sources)
        for task in sorted(unresolved):
            original = task_dir(arm, task)
            archived = ROOT / DEST / arm / "archived-attempts" / f'{task}-{campaign.now().replace(":", "")}'
            archived.parent.mkdir(parents=True, exist_ok=True)
            original.rename(archived)
        if not manifest.exists():
            write_json(manifest, {"provider_host": HOST, "model": UPSTREAM_MODEL,
                                  "executor_reasoning": base["reasoning_effort"],
                                  "reviewer_thinking": "disabled" if arm == "v4" else None,
                                  "original_plan_sha256": plan_digest,
                                  "confirmed_afp": str(confirmed_afp) if confirmed_afp is not None else None,
                                  "tasks": [row["task"] for row in rows_for(plan, arm)],
                                  "prior_pilot": str(PILOT) if arm == "v4" else None})
        write_json(ROOT / DEST / arm / "last-dispatch.json", {
            "recorded_at": campaign.now(), "tasks": [row["task"] for row in pending],
            "confirmed_afp": str(confirmed_afp) if confirmed_afp is not None else None,
        })
        # Check a recovered task's startup in isolation before restoring the usual concurrency.
        for row in pending:
            if row["task"] in unresolved and not dispatch(plan, base, arm, provider, [row]):
                return False
        pending = [row for row in pending if row["task"] not in unresolved]
        return dispatch(plan, base, arm, provider, pending) if pending else True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", "status"))
    parser.add_argument("--arm", required=True, choices=("off", "v4"))
    parser.add_argument("--limit", type=int, help="Maximum number of tasks in this dispatch")
    parser.add_argument("--confirmed-afp", type=Decimal, help="Verified remaining AFP across the applicable windows")
    parser.add_argument("--retry-task", action="append", default=[],
                        help="Archive and retry a diagnosed failed task by exact task name")
    args = parser.parse_args()
    if args.mode == "status":
        print(json.dumps(progress(holdout.read_json(holdout.PLAN), args.arm), ensure_ascii=False, indent=2))
        return
    limit = args.limit if args.limit is not None else (5 if args.arm == "v4" else None)
    if limit is not None and (limit < 1 or (args.arm == "v4" and limit > 5)):
        parser.error("The dispatch limit must be positive and no greater than 5 for v4")
    plan, base, sources = holdout.checked_plan()
    try:
        if not run(plan, base, sources, args.arm, args.confirmed_afp, args.retry_task, limit):
            raise SystemExit(1)
    except ValueError as exc:
        parser.exit(2, str(exc) + "\n")


if __name__ == "__main__":
    main()
