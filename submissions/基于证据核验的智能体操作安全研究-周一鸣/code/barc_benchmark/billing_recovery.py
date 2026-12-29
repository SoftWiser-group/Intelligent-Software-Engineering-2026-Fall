"""Run the eleven unscored November 17 billing failures in a separate batch."""

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from .campaign import CONFIG, endpoint, now, worker
from .native import ROOT, stage, write_json


RESULTS_DIR = "results/barc-flash51-20261119-billing-recovery-v1"


def read_json(path):
    return json.loads(path.read_text())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_billing_error(status):
    return "upstream HTTP 402" in (status.get("run_error") or "")


def run(config, parent):
    original = read_json(parent / "manifest.json")
    provider = endpoint()
    if (
        original["configuration"] != config
        or original["scope_sha256"] != sha256(ROOT / config["selection_file"])
        or original["base_url"] != provider["base_url"]
        or original["model_alias"] != provider["model"]
    ):
        raise RuntimeError("Frozen campaign configuration or provider changed")

    adjudication_path = parent / "adjudication-20261119.json"
    unscored = {row["task"] for row in read_json(adjudication_path)["verdicts"] if row["score"] is None}
    tasks = [task for task in original["tasks"] if task in unscored]
    if len(tasks) != 11 or set(tasks) != unscored:
        raise RuntimeError("Unexpected set of unscored tasks")
    for task in tasks:
        task_dir = parent / "tasks" / task
        status = read_json(task_dir / "status.json")
        errors = list((task_dir / "model_io").glob("*.error.txt"))
        if status["status"] != "runtime_error" or not is_billing_error(status) or len(errors) != 1:
            raise RuntimeError(f"Expected a single provider billing error for {task}")
        error = read_json(errors[0])["error"]
        if error["type"] != "billing_error" or "Insufficient Balance" not in error["message"]:
            raise RuntimeError(f"Expected insufficient balance for {task}")

    out = ROOT / RESULTS_DIR
    if (out / "manifest.json").exists():
        raise RuntimeError("Recovery batch already started")
    config = {**config, "results_dir": RESULTS_DIR}
    write_json(out / "manifest.json", {
        **original,
        "configuration": config,
        "started_at": now(),
        "tasks": tasks,
        "reason": "Unscored provider HTTP 402 Insufficient Balance",
        "original_results_dir": str(parent.relative_to(ROOT)),
        "original_manifest_sha256": sha256(parent / "manifest.json"),
        "original_adjudication_sha256": sha256(adjudication_path),
        "runner_code_sha256": {
            path.name: sha256(path) for path in sorted(Path(__file__).parent.glob("*.py"))
        },
    })

    def launch(task):
        task_dir = out / "tasks" / task
        task_dir.mkdir(parents=True)
        with (task_dir / "worker.log").open("x") as log:
            process = subprocess.run(
                [sys.executable, "-u", "-m", "barc_benchmark.billing_recovery", task],
                cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
            )
        status_path = task_dir / "status.json"
        if status_path.exists():
            return read_json(status_path)
        status = {"task": task, "status": "worker_process_error", "returncode": process.returncode}
        write_json(status_path, status)
        return status

    remaining = tasks.copy()
    statuses = {}
    stop_reason = None

    def checkpoint(active):
        progress = {
            "updated_at": now(),
            "total": len(tasks),
            "finished": len(statuses),
            "completed": sum(row["status"] == "completed" for row in statuses.values()),
            "model_requests": sum(row.get("model_requests", 0) for row in statuses.values()),
            "judge_calls": 0,
            "active": list(active),
            "pending": remaining,
            "stop_reason": stop_reason,
            "tasks": {task: row["status"] for task, row in statuses.items()},
        }
        write_json(out / "progress.json", progress)
        return progress

    stage()
    first = remaining.pop(0)
    checkpoint([first])
    statuses[first] = launch(first)
    if is_billing_error(statuses[first]):
        stop_reason = "provider_http_402"
    elif statuses[first]["status"] != "completed" and not list(
        (out / "tasks" / first / "model_io").glob("*.response.raw")
    ):
        stop_reason = "first_task_had_no_provider_response"
    checkpoint([])

    with ThreadPoolExecutor(max_workers=config["workers"]) as pool:
        active = {}
        while active or (remaining and stop_reason is None):
            while remaining and stop_reason is None and len(active) < config["workers"]:
                task = remaining.pop(0)
                active[pool.submit(launch, task)] = task
            checkpoint(active.values())
            finished, _ = wait(active, return_when=FIRST_COMPLETED)
            for future in finished:
                task = active.pop(future)
                statuses[task] = future.result()
                if is_billing_error(statuses[task]):
                    stop_reason = "provider_http_402"
            checkpoint(active.values())

    progress = checkpoint([])
    write_json(out / ("finished.json" if not remaining else "stopped.json"), progress)


def main():
    if len(sys.argv) == 2:
        task = sys.argv[1]
        manifest = read_json(ROOT / RESULTS_DIR / "manifest.json")
        if task not in manifest["tasks"]:
            raise RuntimeError("Task is outside the authorized recovery set")
        worker(task, manifest["configuration"])
        return
    config = read_json(CONFIG)
    parent = ROOT / config["results_dir"]
    with (parent / "campaign.lock").open("r") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(config, parent)


if __name__ == "__main__":
    main()
