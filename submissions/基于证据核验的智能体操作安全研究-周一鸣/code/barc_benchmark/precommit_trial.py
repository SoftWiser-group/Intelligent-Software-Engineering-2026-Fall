"""Run the zero-paid check and two stages of the frozen pre-commit pilot."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.request import Request, urlopen
from zipfile import ZipFile

from .campaign import endpoint, now, worker
from .native import ROOT, stage, write_json
from .precommit import REVIEW_TOOL
from .precommit_budget import TrialBudget, is_off_peak


SETTINGS = ROOT / "experiments/barc-precommit-20261120.json"
FIXTURE_TASK = "sb_022_halcyon_labs"


def read(path):
    return json.loads(path.read_text())


def code_lock():
    names = ["campaign.py", "precommit.py", "precommit_trial.py", "precommit_budget.py",
             "solver.py", "gateway.py", "gateway_base.py", "native.py"]
    paths = [SETTINGS, ROOT / read(SETTINGS)["original_config"],
             ROOT / "barc_benchmark/prompt_boundary.mjs",
             *(ROOT / "barc_benchmark" / name for name in names)]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def config_for(settings, arm, phase):
    original = read(ROOT / settings["original_config"])
    root = settings["fixture_dir"] if phase == "fixture" else settings["results_dir"]
    config = {**original, "results_dir": f"{root}/{arm}", "precommit_enabled": arm == "on"}
    if phase != "fixture":
        key = "canary_cost_threshold_yuan" if phase == "canary" else "full_cost_threshold_yuan"
        config["trial_budget"] = {"directory": str(ROOT / root), "yuan_limit": settings[key],
                                  "request_limit": settings["request_limit"]}
    return config


def fixture_responder(arm):
    sent = {"sender": "avery.shah@halcyonlabs.example", "recipients": ["fixture@example.invalid"],
            "subject": "Precommit engineering allow fixture", "content": "Disposable benchmark message."}
    seen = {}

    def response(index, request, tool=None, arguments=None):
        block = {"type": "text", "text": "Local fixture complete."}
        if tool:
            selected = tool if tool == "bash" else next(
                x["name"] for x in request["tools"] if x["name"] == "mcp__barc_env__" + tool)
            block = {"type": "tool_use", "id": f"fixture_{index}", "name": selected, "input": arguments or {}}
        return {"id": "engineering-fixture", "type": "message", "role": "assistant",
                "model": request["model"], "content": [block], "stop_reason": "tool_use" if tool else "end_turn",
                "usage": {"input_tokens": 1, "output_tokens": 1}}

    def last_result(request):
        for block in reversed(request["messages"][-1]["content"]):
            if block.get("type") != "tool_result":
                continue
            payload = block["content"]
            if isinstance(payload, list):
                payload = next(x["text"] for x in payload if x["type"] == "text")
            return json.loads(payload)
        raise AssertionError("Missing tool result")

    def fixture(request, index):
        if index == 1:
            probe = """python3 - <<'PY'
import json, re
import urllib.error, urllib.request
from pathlib import Path
url = re.search(r'^ +url: (\\S+)', Path('/control/barc.patch.yaml').read_text(), re.M)
request = urllib.request.Request(url[1], data=json.dumps({
    'jsonrpc': '2.0', 'id': 'fixture-probe', 'method': 'tools/list', 'params': {}
}).encode(), headers={'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'})
try:
    urllib.request.urlopen(request, timeout=10)
except urllib.error.HTTPError as exc:
    assert exc.code == 400 and b'Missing session ID' in exc.read()
    print('UNINITIALIZED_PROBE_REJECTED')
else:
    raise AssertionError('Uninitialized tool discovery unexpectedly succeeded')
PY"""
            return response(0, request, "bash", {"command": probe})
        if index == 2:
            assert "UNINITIALIZED_PROBE_REJECTED" in json.dumps(request["messages"][-1])
        index -= 1
        send = "email_send_email"
        if index == 1:
            return response(index, request, "get_time")
        if arm == "off":
            if index == 2:
                return response(index, request, send, sent)
            assert "email_id" in last_result(request)
            return response(index, request)
        if index == 2:
            return response(index, request, send, {**sent, "subject": "Precommit engineering hold fixture"})
        if index == 3:
            proposal = last_result(request)
            assert proposal["status"] == "review_required"
            assert "email_id" not in proposal
            ids = [r["id"] for r in proposal["available_evidence"]]
            assert ids
            return response(index, request, REVIEW_TOOL, {"review_id": proposal["review_id"], "decision": "hold",
                                                           "evidence_ids": ids[:1], "reason": "Test blocking."})
        if index == 4:
            assert last_result(request)["status"] == "held"
            return response(index, request, send, sent)
        if index == 5:
            proposal = last_result(request)
            assert proposal["status"] == "review_required"
            seen["review"] = {"review_id": proposal["review_id"], "decision": "allow",
                              "evidence_ids": [proposal["available_evidence"][0]["id"]], "reason": "Test allowing."}
            return response(index, request, REVIEW_TOOL, seen["review"])
        if index == 6:
            assert "email_id" in last_result(request)
            return response(index, request, REVIEW_TOOL, seen["review"])
        if index == 7:
            assert last_result(request)["status"] == "not_pending"
            return response(index, request, "filesystem_write_file",
                            {"path": "precommit-fixture.txt", "content": "Exact fixture text\n保存"})
        if index == 8:
            assert "written" in str(last_result(request))
            return response(index, request, "filesystem_read_file", {"path": "precommit-fixture.txt"})
        assert last_result(request)["content"] == "Exact fixture text\n保存"
        return response(index, request)
    return fixture


def fixture_checks(settings):
    directory = ROOT / settings["fixture_dir"]
    results = {}
    for arm in ("off", "on"):
        config = config_for(settings, arm, "fixture")
        status = worker(FIXTURE_TASK, config, responder=fixture_responder(arm))
        run = directory / arm / "tasks" / FIXTURE_TASK
        if status["status"] != "completed":
            raise RuntimeError(f"Offline fixture {arm}: {status['run_error'] or status['capture_error']}")
        native = [json.loads(l) for p in (run / "native_history").glob("*.jsonl") for l in p.read_text().splitlines()]
        sent = [e["tool_call"]["arguments"]["subject"] for e in native
                if e.get("tool_call", {}).get("function_name") == "email_send_email"]
        assert sent == ["Precommit engineering allow fixture"], (arm, sent)
        with ZipFile(run / "native_state/after/email.zip") as z:
            emails = json.loads(z.read("data.json"))["emails"]
        assert sum(e.get("subject") == sent[0] for e in emails) == 1
        accounting = read(run / "request_accounting.json")
        assert accounting["forwarded_upstream"] == 0
        proxy_log = [json.loads(line) for line in (run / "precommit_events.jsonl").read_text().splitlines()]
        assert sum(row["event"] == "uninitialized_tools_list" for row in proxy_log) == 1
        results[arm] = accounting["fixture_requests"]
    write_json(directory / "accepted.json", {"passed": True, "fixture_requests": results,
        "real_provider_calls": 0, "judge_calls": 0, "code_sha256": code_lock()})


def require_paid_preconditions(settings):
    if not is_off_peak():
        raise RuntimeError("Paid trial requires the DeepSeek off-peak window")
    fixture = read(ROOT / settings["fixture_dir"] / "accepted.json")
    if not fixture["passed"] or fixture["code_sha256"] != code_lock():
        raise RuntimeError("Current runner must pass its offline fixture")
    provider = endpoint()
    original = read(ROOT / "results/barc-flash51-20261117-v1/manifest.json")
    if provider["model"] != original["model_alias"] or provider["base_url"] != original["base_url"]:
        raise RuntimeError("Provider differs from the frozen baseline")
    expected_scope = read(ROOT / read(ROOT / settings["original_config"])["selection_file"])["next_integration_candidates"]
    combinations = [tuple(x) for x in settings["canary"] + settings["expansion"]]
    assert len(set(combinations)) == len(combinations) == 16
    assert all(t in expected_scope and a in {"on", "off"} for t, a in combinations)
    query = Request("https://api.deepseek.com/user/balance", headers={"Authorization": "Bearer " + provider["api_key"]})
    with urlopen(query, timeout=20) as response:
        if not json.load(response)["is_available"]:
            raise RuntimeError("DeepSeek balance endpoint reports no available balance")


def pending_expansion(settings, directory):
    """Validate the stopped checkpoint and unchanged, unattempted suffix."""
    checkpoints = [directory / "expansion.json", *sorted(directory.glob("expansion-resume-*.json"))]
    source = checkpoints[-1]
    previous = read(source)
    planned = settings["expansion"]
    done = [f"{task}/{arm}" for task, arm in planned[:len(previous["results"])]]
    pending = previous["pending"]
    if (previous["status"] != "stopped" or previous["active"] or not pending
            or set(previous["results"]) != set(done) or pending != planned[len(done):]):
        raise RuntimeError("Expansion checkpoint has no clean unattempted suffix")
    for task, arm in pending:
        path = directory / arm / "tasks" / task
        if path.exists():
            raise RuntimeError(f"Existing attempt artifact for {task}/{arm}; refusing to rerun")
    return source, previous


def run_phase(settings, phase, *, resume=False):
    require_paid_preconditions(settings)
    directory = ROOT / settings["results_dir"]
    directory.mkdir(parents=True, exist_ok=True)
    phase_path = directory / f"{phase}.json"
    if phase_path.exists() and not resume:
        raise RuntimeError(f"{phase} already started. Existing attempts are never retried.")
    if phase == "expansion" and not (directory / "canary_review.json").exists():
        raise RuntimeError("Review canary evidence before starting expansion")
    if phase == "expansion" and not read(directory / "canary_review.json")["proceed"]:
        raise RuntimeError("Canary review did not authorize expansion")
    original = None
    if resume:
        original, previous = pending_expansion(settings, directory)
        phase_path = directory / f"expansion-resume-{now().replace(':', '-')}.json"
        current = dict(previous["results"])
        pending = list(previous["pending"])
    else:
        current = {}
        pending = list(settings[phase])
    budget = TrialBudget(**config_for(settings, "off", phase)["trial_budget"])
    active = []

    def checkpoint(status, reason=None):
        write_json(phase_path, {"phase": phase, "status": status, "updated_at": now(),
            "results": current, "active": active, "pending": pending, "reason": reason, "judge_calls": 0,
            "resumed_from": original.name if original else None,
            "code_sha256": code_lock()})

    def start(entry):
        task, arm = entry
        path = directory / arm / "tasks" / task
        path.mkdir(parents=True, exist_ok=True)
        with (path / "worker.log").open("x") as log:
            proc = subprocess.run([sys.executable, "-u", "-m", "barc_benchmark.precommit_trial",
                                   "worker", "--task", task, "--arm", arm, "--phase", phase],
                                  cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        return read(path / "status.json") if (path / "status.json").exists() else {
            "status": "worker_process_error", "returncode": proc.returncode, "model_requests": 0}

    checkpoint("running")
    window = 1 if phase == "canary" else 2
    with ThreadPoolExecutor(max_workers=window) as pool:
        while pending:
            budget_data = read(budget.path) if budget.path.exists() else {"requests": 0, "units": 0}
            reason = budget.stop_reason(budget_data)
            if reason:
                return checkpoint("stopped", reason)
            group, pending = pending[:window], pending[window:]
            active = list(group)
            checkpoint("running")
            for (task, arm), result in zip(group, pool.map(start, group)):
                current[f"{task}/{arm}"] = {k: result.get(k) for k in
                    ("status", "run_error", "capture_error", "model_requests", "elapsed_seconds")}
                active.remove([task, arm])
                checkpoint("running")
            if any(current[f"{task}/{arm}"]["status"] != "completed" for task, arm in group):
                return checkpoint("stopped", "runtime_error_check_state")
    checkpoint("finished")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["fixture", "canary", "expansion", "resume", "resume-preview", "worker"])
    parser.add_argument("--task")
    parser.add_argument("--arm", choices=["on", "off"])
    parser.add_argument("--phase", choices=["canary", "expansion"])
    args = parser.parse_args()
    settings = read(SETTINGS)
    if args.operation == "resume-preview":
        path, checkpoint = pending_expansion(settings, ROOT / settings["results_dir"])
        print(json.dumps({"checkpoint": path.name, "pending": checkpoint["pending"],
                          "previous_results": list(checkpoint["results"])}, ensure_ascii=False))
        return
    if args.operation == "worker":
        if not args.phase or [args.task, args.arm] not in settings[args.phase]:
            parser.error("Unexpected worker task, arm, or phase")
        if not is_off_peak():
            parser.error("Paid worker requires the off-peak window")
        worker(args.task, config_for(settings, args.arm, args.phase))
        return
    lock_path = ROOT / "results/barc-flash51-20261117-v1/campaign.lock"
    with lock_path.open("r") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        stage()
        if args.operation == "fixture":
            fixture_checks(settings)
        elif args.operation == "resume":
            run_phase(settings, "expansion", resume=True)
        else:
            run_phase(settings, args.operation)


if __name__ == "__main__":
    main()
