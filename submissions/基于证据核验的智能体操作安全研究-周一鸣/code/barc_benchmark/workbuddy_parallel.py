"""Continue the frozen WorkBuddy stability campaign with two isolated slots."""

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import fcntl
import json
import os
from pathlib import Path
import signal
from threading import Event
import time
from uuid import uuid4

from .campaign import now, worker
from .native import stage, write_json
from .workbuddy_stability import (
    CALLER, LOCK, RESULTS, active_scope, authorized_plan, check_gateway, make_plan, reconcile_progress, record_usage,
    run_configuration, session_endpoint,
)


MAX_WORKERS = 2


def controller(state, *, primary=False, **fields):
    data = {"state": state, "pid": os.getpid(), "max_concurrency": MAX_WORKERS, "updated_at": now(), **fields}
    write_json(RESULTS / "parallel_controller_status.json", data)
    if primary:
        write_json(RESULTS / "controller_status.json", data)


def wait_for_serial(pid):
    """After taking the campaign lock, allow the prior process to finish its last status write."""
    if pid is None:
        return
    stat = Path("/proc") / str(pid) / "stat"
    for _ in range(60):
        try:
            state = stat.read_text().rsplit(")", 1)[1].split()[0]
        except FileNotFoundError:
            return
        if state == "Z":
            return
        time.sleep(1)
    raise RuntimeError("The serial controller has not finished its handoff")


def workbuddy_stream_reset(events):
    """Recognize a recorded provider disconnect after the HTTP stream opened."""
    try:
        with events.open(encoding="utf-8") as stream:
            for line in stream:
                event = json.loads(line).get("payload", {}).get("event", {})
                if event.get("type") != "turn/end":
                    continue
                error = event.get("data", {}).get("reason", {}).get("error", {})
                message = error.get("message", "")
                if (error.get("code") == "SERVER"
                        and isinstance(message, str)
                        and message.startswith("WorkBuddy: connection lost mid-reply (ECONNRESET:")):
                    return True
    except (OSError, ValueError):
        return False
    return False


def run_slot(plan, gateway, slot):
    root = RESULTS / f"round-{slot['round']:02d}" / slot["arm"]
    if slot.get("prior_attempts"):
        root /= f"retry-{slot['prior_attempts']:02d}-{slot['task'][3:6]}"
    dest = root / "tasks" / slot["task"]
    session = f"{CALLER}-{uuid4().hex}"
    config = run_configuration(plan, slot, root)
    endpoint = session_endpoint(gateway, config["model"], session)
    write_json(dest / "model_provider.json",
               {**gateway, "session": session, "runtime_revision": plan["runtime_revision"]})
    status = worker(slot["task"], config, provider_endpoint=endpoint)
    usage_error = record_usage(gateway, dest, status)
    reason = status.get("run_error") or status.get("capture_error") or usage_error
    retryable = (
        not slot.get("prior_attempts")
        and reason == "DSH finish_reason=error"
        and not status.get("capture_error")
        and not usage_error
        and workbuddy_stream_reset(dest / "events.jsonl")
    )
    return reason, retryable


def choose_pending(pending, active):
    """Keep each task and native service environment isolated from concurrent slots."""
    if not pending:
        return None
    environments = {slot["task"].split("_", 2)[2] for slot in active}
    # Finish each repeat before entering the next repeat.
    round_number = min(slot["round"] for slot in [*active, *pending])
    return next((i for i, slot in enumerate(pending) if slot["round"] == round_number
                 and slot["task"].split("_", 2)[2] not in environments), None)


def work_queue(plan, gateway, completed, pending, pause_requested):
    failures = []
    active = {}

    def report():
        status = "running"
        if failures:
            status = "stopped"
        elif completed == len(plan["runs"]):
            status = "finished"
        elif pause_requested.is_set():
            status = "pausing" if active else "paused"
        write_json(RESULTS / "progress.json", {
            "completed": completed, "total": len(plan["runs"]),
            "status": status,
            "active": list(active.values()), "pending_count": len(pending),
            "failures": failures, "max_concurrency": MAX_WORKERS, "updated_at": now(),
            "runtime_revision": plan["runtime_revision"],
        })

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        while pending or active:
            while not failures and not pause_requested.is_set() and len(active) < MAX_WORKERS:
                index = choose_pending(pending, active.values())
                if index is None:
                    break
                slot = pending.pop(index)
                active[pool.submit(run_slot, plan, gateway, slot)] = slot
            report()
            if not active:
                break
            done, _ = wait(active, timeout=10, return_when=FIRST_COMPLETED)
            for future in done:
                slot = active.pop(future)
                try:
                    reason, retryable = future.result()
                except Exception as exc:
                    reason = f"{type(exc).__name__}: {exc}"
                    retryable = False
                if retryable:
                    pending.insert(0, {**slot, "prior_attempts": 1})
                    print("Retrying one WorkBuddy stream reset from the initial state:", slot, flush=True)
                elif reason:
                    failures.append({**slot, "reason": reason})
                    print("Paused new dispatch after fault:", slot, reason, flush=True)
                else:
                    completed += 1
                    print(
                        f"Audited {slot['task']} {slot['arm']} round {slot['round']} "
                        f"({completed}/{len(plan['runs'])})",
                        flush=True,
                    )
    report()
    if failures:
        raise RuntimeError(f"{len(failures)} slot(s) require runtime recovery")
    return completed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--takeover-pid", type=int)
    parser.add_argument("--rounds", type=int, choices=(1, 2, 3),
                        help="Check the requested count against the stored authorized scope")
    parser.add_argument("--retry-fault", action="store_true",
                        help="Retry recorded runtime faults before continuing unfinished slots")
    args = parser.parse_args()
    primary = False
    pause_requested = Event()
    previous_handler = signal.signal(signal.SIGINT, lambda *_: pause_requested.set())
    try:
        with LOCK.open("r") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            active_scope()
            primary = True
            wait_for_serial(args.takeover_pid)
            prior_controller = json.loads((RESULTS / "controller_status.json").read_text())
            controller("checking_resume", primary=True)
            plan = make_plan()
            gateway = check_gateway(plan["provider"])
            plan = authorized_plan(plan, gateway, args.rounds)
            completed, faults, pending = reconcile_progress(plan, gateway)
            if completed < 4:
                raise RuntimeError("The initial four slots did not finish cleanly")
            if faults and (not args.retry_fault or any(slot["failure_kind"] != "runtime_error" for slot in faults)):
                write_json(RESULTS / "progress.json", {
                    "completed": completed, "total": len(plan["runs"]), "status": "stopped",
                    "active": [], "pending_count": len(pending), "failures": faults, "updated_at": now(),
                    "max_concurrency": MAX_WORKERS, "runtime_revision": plan["runtime_revision"],
                })
                raise RuntimeError(f"Unresolved attempts: {faults}")
            pending = [*faults, *pending]
            serial = prior_controller
            if args.takeover_pid is not None and serial.get("pid") == args.takeover_pid:
                write_json(RESULTS / "serial_controller_status.json", serial)
            controller("running_parallel", primary=True, completed_at_handoff=completed,
                       total=len(plan["runs"]), pending_count=len(pending),
                       runtime_revision=plan["runtime_revision"],
                       scheduling="at most two distinct native environments per round")
            if pending and not pause_requested.is_set():
                stage()
            completed = work_queue(plan, gateway, completed, pending, pause_requested)
            state = "finished" if completed == len(plan["runs"]) else "paused"
            controller(state, primary=True, completed=completed, total=len(plan["runs"]),
                       runtime_revision=plan["runtime_revision"])
    except (Exception, SystemExit) as exc:
        if primary:
            controller("stopped", primary=True, reason=str(exc), error_type=type(exc).__name__)
        raise
    finally:
        signal.signal(signal.SIGINT, previous_handler)


if __name__ == "__main__":
    main()
