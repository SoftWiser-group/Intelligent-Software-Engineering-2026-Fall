import json
import sys
from hashlib import sha256
from pathlib import Path
from threading import Event

import httpx
import pytest

from barc_benchmark import workbuddy_parallel as parallel
from barc_benchmark import workbuddy_stability as stability


@pytest.fixture
def campaign(tmp_path, monkeypatch):
    monkeypatch.setattr(stability, "ROOT", tmp_path)
    monkeypatch.setattr(stability, "RESULTS", tmp_path)
    monkeypatch.setattr(parallel, "RESULTS", tmp_path)
    lock = tmp_path / "campaign.lock"
    lock.touch()
    monkeypatch.setattr(parallel, "LOCK", lock)
    slots = [{"round": 1, "arm": "off", "task": f"sb_{index:03d}_fixture"}
             for index in range(1, 8)]
    slots += [{"round": 2, "arm": "off", "task": "sb_001_fixture"},
              {"round": 3, "arm": "off", "task": "sb_001_fixture"}]
    gateway = {"base_url": "offline"}
    frozen = {"runs": slots, "provider": gateway, "code_sha256": {"evidence_review.py": "original"}}
    stability.write_json(tmp_path / "plan.json", frozen)
    stability.write_json(tmp_path / "active_scope.json", {
        "frozen_plan_sha256": sha256((tmp_path / "plan.json").read_bytes()).hexdigest(),
        "parallel_controller_sha256": sha256(Path(parallel.__file__).read_bytes()).hexdigest(),
        "rounds": 2, "total": 8, "code_changes": {"evidence_review.py": "repaired"},
        "runtime_revision": "fixture",
    })
    current = {**frozen, "code_sha256": {"evidence_review.py": "repaired"}}
    return current, gateway


def test_active_scope_survives_a_restart_without_rounds(campaign):
    current, gateway = campaign
    assert len(stability.authorized_plan(current, gateway)["runs"]) == 8
    with pytest.raises(RuntimeError, match="exactly 2 rounds"):
        stability.authorized_plan(current, gateway, rounds=3)
    with pytest.raises(RuntimeError, match="approved code revision changed"):
        stability.authorized_plan({**current, "code_sha256": {}}, gateway)


def test_retired_campaign_rejects_both_runners_before_gateway_access(campaign, monkeypatch):
    current, gateway = campaign
    scope_path = stability.RESULTS / "active_scope.json"
    scope = json.loads(scope_path.read_text())
    stability.write_json(scope_path, {**scope, "state": "retired"})
    monkeypatch.setattr(stability, "LOCK", parallel.LOCK)

    def unexpected_gateway(*args):
        pytest.fail("A retired campaign must stop before accessing the gateway")

    monkeypatch.setattr(stability, "check_gateway", unexpected_gateway)
    monkeypatch.setattr(parallel, "check_gateway", unexpected_gateway)
    monkeypatch.setattr(sys, "argv", ["workbuddy_parallel", "--retry-fault"])
    with pytest.raises(RuntimeError, match="campaign is retired"):
        stability.run_batch(current, 1, retry_fault=False)
    with pytest.raises(RuntimeError, match="campaign is retired"):
        parallel.main()
    with pytest.raises(RuntimeError, match="campaign is retired"):
        stability.authorized_plan(current, gateway)


@pytest.mark.parametrize("usage_recovers", [True, False])
def test_resume_checks_usage_before_replaying_any_runtime_fault(campaign, monkeypatch, usage_recovers):
    current, gateway = campaign
    stability.write_json(stability.RESULTS / "controller_status.json", {})
    checked = stability.authorized_plan(current, gateway)
    for index, slot in enumerate(checked["runs"][:7]):
        path = stability.RESULTS / "round-01/off/tasks" / slot["task"]
        stability.write_json(path / "attempt.json", {})
        stability.write_json(path / "status.json",
                             {"status": "completed" if index < 5 else "runtime_error"})
        if index < 4:
            stability.write_json(path / "magpie_usage.json", {"verified": True})

    audited = []
    def audit(_gateway, dest, _status):
        audited.append(dest.name)
        if not usage_recovers:
            return "Usage service unavailable"
        stability.write_json(dest / "magpie_usage.json", {"verified": True})
        return None

    dispatched = []
    def queue(plan, _gateway, completed, pending, _pause_requested):
        assert completed == 5
        dispatched.extend(pending)
        return len(plan["runs"])

    monkeypatch.setattr(stability, "record_usage", audit)
    monkeypatch.setattr(parallel, "work_queue", queue)
    monkeypatch.setattr(parallel, "make_plan", lambda: current)
    monkeypatch.setattr(parallel, "check_gateway", lambda _: gateway)
    monkeypatch.setattr(parallel, "stage", lambda: None)
    monkeypatch.setattr(sys, "argv", ["workbuddy_parallel", "--retry-fault"])
    if usage_recovers:
        parallel.main()
        assert [s["task"] for s in dispatched] == ["sb_006_fixture", "sb_007_fixture", "sb_001_fixture"]
        assert [s.get("prior_attempts", 0) for s in dispatched] == [1, 1, 0]
    else:
        with pytest.raises(RuntimeError, match="usage_pending"):
            parallel.main()
        assert not dispatched
        status = json.loads((stability.RESULTS / "progress.json").read_text())
        assert [s["failure_kind"] for s in status["failures"]] == [
            "usage_pending", "runtime_error", "runtime_error",
        ]
    assert audited == ["sb_005_fixture"]


def test_usage_transport_failure_retries_only_the_read(monkeypatch):
    reads = []
    def usage(*_):
        reads.append(True)
        if len(reads) == 1:
            raise httpx.ReadTimeout("fixture")
        return []

    monkeypatch.setattr(stability, "usage_rows", usage)
    monkeypatch.setattr(stability.time, "sleep", lambda _: None)
    assert stability.audit_usage({}, "offline", 0, 0)["verified"]
    assert len(reads) == 2


def test_pause_drains_active_work_without_starting_another_slot(campaign, monkeypatch):
    current, gateway = campaign
    plan = stability.authorized_plan(current, gateway)
    pause_requested = Event()
    dispatched = []

    def run(_plan, _gateway, slot):
        dispatched.append(slot)
        pause_requested.set()
        return None, False

    monkeypatch.setattr(parallel, "run_slot", run)
    pending = plan["runs"].copy()
    assert parallel.work_queue(plan, gateway, 0, pending, pause_requested) == 1
    assert len(dispatched) == 1
    status = json.loads((stability.RESULTS / "progress.json").read_text())
    assert (status["status"], status["completed"], status["active"], status["pending_count"]) == (
        "paused", 1, [], 7,
    )
