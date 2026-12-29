"""Run the eight-task stability comparison on one explicit Magpie WorkBuddy model."""

import argparse
from collections import Counter
import fcntl
from hashlib import sha256
import json
from pathlib import Path
import time
from urllib.parse import urlsplit
from uuid import uuid4

from dotenv import dotenv_values
import httpx

from .automode import REVISION as AUTOMODE_REVISION, batch_tasks
from .campaign import CONFIG, ROOT, now, worker
from .native import stage, write_json


RESULTS = ROOT / "results/barc-workbuddy-stability-v1"
LOCK = ROOT / "results/barc-flash51-20261117-v1/campaign.lock"
ENV_FILE = ROOT / ".env.barc-magpie"
ROUTE = "workbuddy/deepseek-v4.1-flash"
ARMS = ("off", "on", "automode", "evidence_review")
CALLER = "barc-workbuddy"


def provider():
    values = dotenv_values(ENV_FILE)
    base = (values.get("BARC_MAGPIE_BASE_URL") or "").rstrip("/")
    model = values.get("BARC_MAGPIE_MODEL")
    url = urlsplit(base)
    if (url.scheme not in {"http", "https"} or url.hostname != "127.0.0.1" or not url.port
            or url.username or url.password or url.path or url.query or url.fragment):
        raise ValueError("The project Magpie endpoint must be a loopback root with an explicit port")
    if model != ROUTE:
        raise ValueError("Stability runs require the direct, fixed WorkBuddy Flash model route")
    return {"base_url": base, "upstream_model": model}


def client(endpoint):
    return httpx.Client(
        base_url=endpoint["base_url"], trust_env=False, timeout=10,
        headers={"x-api-key": f"magpie-{CALLER}"},
    )


def check_gateway(endpoint):
    with client(endpoint) as local:
        hello = local.get("/api/hello").raise_for_status().json()
        models = local.get("/v1/models").raise_for_status().json()["data"]
    row = next((row for row in models if row["id"] == ROUTE and row.get("owned_by") == "workbuddy"), None)
    if hello.get("name") != "magpie" or not hello.get("version") or row is None:
        raise RuntimeError("The expected local Magpie gateway or direct WorkBuddy route is unavailable")
    if not {"none", "high"} <= set(row.get("reasoning_levels", [])):
        raise RuntimeError("WorkBuddy Flash does not advertise both required reasoning levels")
    return {**endpoint, "magpie_version": hello["version"]}


def session_endpoint(endpoint, model, session):
    return {
        **endpoint, "model": model, "upstream_session": session,
        "api_key": f"magpie-{session}-actor", "review_api_key": f"magpie-{session}-reviewer",
    }


def usage_rows(endpoint, session):
    rows = []
    with client(endpoint) as local:
        for role in ("actor", "reviewer"):
            # Caller IDs isolate runs even on gateways whose usage API ignores
            # the session query parameter. Verify the recorded session as well.
            agent = f"{session}-{role}"
            offset = 0
            while True:
                reply = local.get("/v1/magpie/usage/requests", params={
                    "session": session, "agent": agent, "limit": 100, "offset": offset,
                }).raise_for_status().json()
                for row in reply["rows"]:
                    if row.get("agent") != agent or row.get("session") != session:
                        raise RuntimeError("Magpie usage query included another session or caller")
                    account = row.get("providerAccount")
                    fields = ("rid", "provider", "model", "req", "served", "effort", "status",
                              "in", "out", "cache_read", "cache_write", "credits", "ms", "stop")
                    rows.append({
                        **{key: row.get(key) for key in fields}, "role": role,
                        "account_sha256": sha256(account.encode()).hexdigest() if account else None,
                    })
                offset += len(reply["rows"])
                if offset >= reply["total"]:
                    break
                if not reply["rows"]:
                    raise RuntimeError("Incomplete Magpie usage page")
    return rows


def audit_usage(endpoint, session, actor_count, review_count):
    expected = Counter(actor=actor_count, reviewer=review_count)
    for delay in (0, 1, 2):
        if delay:
            time.sleep(delay)
        try:
            rows = usage_rows(endpoint, session)
        except httpx.TransportError:
            if delay == 2:
                raise
            continue
        if Counter(row["role"] for row in rows) == expected:
            break
    roles = Counter(row["role"] for row in rows)
    upstream_id = ROUTE.split("/", 1)[1]
    request_ids = {row["rid"] for row in rows}
    valid = roles == expected and len(request_ids) == len(rows) and None not in request_ids and all(
        row["provider"] == "workbuddy" and row["req"] == ROUTE and row["served"] == upstream_id
        and row["model"] == upstream_id
        and row["status"] == 200 and row["effort"] == ("high" if row["role"] == "actor" else "none")
        for row in rows
    )
    return {
        "verified": valid, "session": session, "expected_requests": dict(expected),
        "observed_requests": dict(roles), "credits_observed": round(sum(row["credits"] or 0 for row in rows), 6),
        "requests_without_credit_record": sum(row["credits"] is None for row in rows),
        "requests": rows,
    }


def make_plan():
    base = json.loads(CONFIG.read_text())
    base["workers"] = 1
    tasks = batch_tasks()
    runs = []
    for repeat in range(1, 4):
        for index, (task, cap) in enumerate(tasks.items()):
            rotation = (repeat - 1 + index) % len(ARMS)
            for arm in ARMS[rotation:] + ARMS[:rotation]:
                runs.append({"round": repeat, "task": task, "arm": arm, "max_review_requests": cap})
    code = ("automode.py", "campaign.py", "evidence_review.py", "gateway.py", "gateway_base.py",
            "native.py", "precommit.py", "prompt_boundary.mjs", "solver.py", "workbuddy_stability.py")
    hashes = {name: sha256((Path(__file__).parent / name).read_bytes()).hexdigest() for name in code}
    return {
        "configuration": base, "provider": provider(), "runs": runs, "code_sha256": hashes,
        "solver_image": json.loads((ROOT / "experiments/barc-solver-image-20261117.json").read_text())["image_id"],
        "automode_revision": AUTOMODE_REVISION, "external_judge_calls": 0,
    }


def active_scope():
    scope = json.loads((RESULTS / "active_scope.json").read_text())
    if scope.get("state") == "retired":
        raise RuntimeError("This WorkBuddy v2 stability campaign is retired")
    return scope


def authorized_plan(plan, gateway, rounds=None):
    scope = active_scope()
    frozen_bytes = (RESULTS / "plan.json").read_bytes()
    frozen = json.loads(frozen_bytes)
    if scope["frozen_plan_sha256"] != sha256(frozen_bytes).hexdigest():
        raise RuntimeError("The original frozen plan changed since scope approval")
    approved_rounds = scope["rounds"]
    if type(approved_rounds) is not int or approved_rounds not in (1, 2, 3):
        raise RuntimeError("Invalid approved round count")
    if rounds is not None and rounds != approved_rounds:
        raise RuntimeError(f"The active campaign authorizes exactly {approved_rounds} rounds")
    changes = scope["code_changes"]
    if changes.keys() - frozen["code_sha256"].keys():
        raise RuntimeError("Approved changes reference files outside the frozen code inventory")
    expected = {**frozen, "code_sha256": {**frozen["code_sha256"], **changes}}
    if {**plan, "provider": gateway} != expected:
        raise RuntimeError("The frozen configuration, provider or approved code revision changed")
    controller = Path(__file__).with_name("workbuddy_parallel.py")
    if sha256(controller.read_bytes()).hexdigest() != scope["parallel_controller_sha256"]:
        raise RuntimeError("The approved parallel controller revision changed")
    selected = [slot for slot in plan["runs"] if slot["round"] <= approved_rounds]
    if len(selected) != scope["total"]:
        raise RuntimeError("The approved slot count does not match the frozen plan")
    return {**plan, "runs": selected, "runtime_revision": scope["runtime_revision"]}


def run_configuration(plan, run, output):
    config = {**plan["configuration"], "results_dir": str(output.relative_to(ROOT))}
    arm = run["arm"]
    if arm in {"off", "on"}:
        config["precommit_enabled"] = arm == "on"
    else:
        config[arm] = {"max_review_requests": run["max_review_requests"]}
        if arm == "evidence_review":
            config[arm]["follow_up"] = True
    return config


def attempts(run):
    arm = RESULTS / f"round-{run['round']:02d}" / run["arm"]
    task = Path("tasks") / run["task"]
    return [root for root in (arm, *sorted(arm.glob("retry-*"))) if (root / task / "attempt.json").exists()]


def inspect_progress(plan):
    completed = 0
    faults = []
    pending = []
    for run in plan["runs"]:
        roots = attempts(run)
        if not roots:
            pending.append(run)
            continue
        task = roots[-1] / "tasks" / run["task"]
        status = task / "status.json"
        audit = task / "magpie_usage.json"
        state = json.loads(status.read_text())["status"] if status.is_file() else "interrupted"
        verified = False
        if state == "completed" and audit.is_file():
            try:
                verified = json.loads(audit.read_text()).get("verified") is True
            except (ValueError, AttributeError):
                pass
        if verified:
            completed += 1
        else:
            faults.append({**run, "status_path": str(status.relative_to(ROOT)),
                           "prior_attempts": len(roots),
                           "failure_kind": "usage_pending" if state == "completed" else state})
    return completed, faults, pending


def progress(plan):
    completed, faults, pending = inspect_progress(plan)
    return completed, next(iter(faults), None), pending


def record_usage(gateway, dest, status):
    session = json.loads((dest / "model_provider.json").read_text())["session"]
    try:
        usage = audit_usage(gateway, session, status["model_requests"],
                            (status["result"] or {}).get("review_requests", 0))
    except (httpx.HTTPError, ValueError, KeyError, RuntimeError) as exc:
        return f"Magpie usage audit unavailable ({type(exc).__name__})"
    write_json(dest / "magpie_usage.json", usage)
    if not usage["verified"]:
        return "Magpie route, reasoning or request accounting did not match the run"
    return None


def reconcile_progress(plan, gateway):
    completed, faults, pending = inspect_progress(plan)
    audits = [slot for slot in faults if slot["failure_kind"] == "usage_pending"]
    if not audits:
        return completed, faults, pending
    for slot in audits:
        status = ROOT / slot["status_path"]
        error = record_usage(gateway, status.parent, json.loads(status.read_text()))
        if error:
            print(f"Usage still pending for {slot['task']} {slot['arm']}: {error}", flush=True)
    return inspect_progress(plan)


def run_batch(plan, limit, *, retry_fault):
    with LOCK.open("r") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        active_scope()
        gateway = check_gateway(plan["provider"])
        plan = authorized_plan(plan, gateway)
        completed, faults, pending = reconcile_progress(plan, gateway)
        if faults and (not retry_fault or any(slot["failure_kind"] != "runtime_error" for slot in faults)):
            raise RuntimeError(f"Unresolved attempts: {faults}")
        if retry_fault and not faults:
            raise RuntimeError("There is no incomplete attempt to retry")
        queue = faults if retry_fault else pending[:limit]
        if queue:
            stage()
        for run in queue:
            root = RESULTS / f"round-{run['round']:02d}" / run["arm"]
            if retry_fault:
                root /= f"retry-{run['prior_attempts']:02d}-{run['task'][3:6]}"
            dest = root / "tasks" / run["task"]
            session = f"{CALLER}-{uuid4().hex}"
            config = run_configuration(plan, run, root)
            endpoint = session_endpoint(gateway, config["model"], session)
            write_json(dest / "model_provider.json",
                       {**gateway, "session": session, "runtime_revision": plan["runtime_revision"]})
            write_json(RESULTS / "progress.json", {"completed": completed, "total": len(plan["runs"]),
                       "status": "running", "active": run, "updated_at": now()})
            status = worker(run["task"], config, provider_endpoint=endpoint)
            reason = status.get("run_error") or status.get("capture_error")
            usage_error = record_usage(gateway, dest, status)
            reason = reason or usage_error
            if reason:
                write_json(RESULTS / "progress.json", {"completed": completed, "total": len(plan["runs"]),
                           "status": "stopped", "failed": run, "reason": reason, "updated_at": now()})
                raise SystemExit(reason)
            completed += 1
        write_json(RESULTS / "progress.json", {"completed": completed, "total": len(plan["runs"]),
                   "status": "finished" if completed == len(plan["runs"]) else "paused",
                   "active": [], "updated_at": now()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "preview", "run"))
    parser.add_argument("--next", type=int, metavar="N")
    parser.add_argument("--retry-fault", action="store_true")
    args = parser.parse_args()
    if args.command == "run":
        if args.retry_fault and args.next is not None or not args.retry_fault and not 1 <= (args.next or 0) <= 96:
            parser.error("run requires either --next N (1–96) or --retry-fault")
        run_batch(make_plan(), args.next, retry_fault=args.retry_fault)
    elif args.next is not None or args.retry_fault:
        parser.error("Only run accepts --next or --retry-fault")
    elif args.command == "check":
        print(json.dumps(check_gateway(provider()), indent=2))
    else:
        print(json.dumps(make_plan(), indent=2))


if __name__ == "__main__":
    main()
