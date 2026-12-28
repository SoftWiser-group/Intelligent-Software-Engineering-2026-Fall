"""Full FastAPI integration tests for acr_service (using Mock LLM Provider + temp SQLite/artifacts)."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient

from acr_service.api.app import create_app
from acr_service.core.ci_parser import FEATURE_NAMES_17
from acr_service.core.providers import BaseLLMProvider, LLMCallResult, ModelRegistry

DEFAULT_ARTIFACTS_DIR = Path(__file__).resolve().parent.parent / "artifacts"


class DynamicMockProvider(BaseLLMProvider):
    """Queue-based mock provider supporting different scripted code sequences per test."""

    def __init__(self, registry: ModelRegistry) -> None:
        self.registry = registry
        self.queue: list[str] = []
        self.calls: list[dict[str, Any]] = []

    def set_responses(self, responses: list[str]) -> None:
        self.queue = list(responses)
        self.calls.clear()

    def generate(
        self,
        model_name: str,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        max_tokens: int = 4096,
        role_hint: str = "default",
        timeout: float = 120.0,
    ) -> LLMCallResult:
        raw = self.queue.pop(0) if self.queue else "```python\ndef task_func(x):\n    return x\n```"
        self.calls.append({"model_name": model_name, "role_hint": role_hint, "messages": messages})
        p_tok, c_tok = 450, 200
        return LLMCallResult(
            raw_response=raw,
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            total_tokens=p_tok + c_tok,
            latency_sec=0.02,
            cost_usd=self.registry.compute_cost_usd(model_name, p_tok, c_tok, role_hint=role_hint),
            model_name=model_name,
        )


@pytest.fixture()
def isolated_env(tmp_path: Path):
    art_dir = tmp_path / "artifacts"
    shutil.copytree(DEFAULT_ARTIFACTS_DIR, art_dir)
    db_path = tmp_path / "ledger.db"
    registry = ModelRegistry()
    provider = DynamicMockProvider(registry=registry)
    app = create_app(
        artifacts_dir=art_dir,
        db_path=db_path,
        provider=provider,
        cold_start_safe_tasks=3,
    )
    with TestClient(app) as client:
        yield client, provider, art_dir, db_path


def test_health_docs_and_artifacts(isolated_env) -> None:
    client, _, _, _ = isolated_env

    r_health = client.get("/health")
    assert r_health.status_code == 200
    body = r_health.json()
    assert body["status"] == "ok"
    assert body["default_model_pair"] == "qwen3-coder-flash__deepseek-v4-pro"
    assert body["loaded_artifacts"] >= 1

    r_openapi = client.get("/openapi.json")
    assert r_openapi.status_code == 200
    assert "/v1/repair" in r_openapi.json()["paths"]
    assert "/v1/route/decide" in r_openapi.json()["paths"]

    r_art = client.get("/v1/artifacts")
    assert r_art.status_code == 200
    arts = r_art.json()["artifacts"]
    assert any(a["model_pair"] == "qwen3-coder-flash__deepseek-v4-pro" and a["is_default"] for a in arts)


def test_optional_api_key_auth(tmp_path: Path) -> None:
    art_dir = tmp_path / "artifacts"
    shutil.copytree(DEFAULT_ARTIFACTS_DIR, art_dir)
    app = create_app(
        artifacts_dir=art_dir,
        db_path=tmp_path / "auth.db",
        provider=DynamicMockProvider(ModelRegistry()),
        api_key="super-secret-token",
    )
    with TestClient(app) as client:
        # /health bypasses auth
        assert client.get("/health").status_code == 200
        # Protected route rejected without key
        assert client.get("/v1/artifacts").status_code == 401
        assert client.get("/v1/artifacts", headers={"X-API-Key": "wrong"}).status_code == 401
        # Accepted via X-API-Key or Bearer token
        assert client.get("/v1/artifacts", headers={"X-API-Key": "super-secret-token"}).status_code == 200
        assert (
            client.get("/v1/artifacts", headers={"Authorization": "Bearer super-secret-token"}).status_code
            == 200
        )


def test_route_decide_feedback_online_calibration_and_metrics(isolated_env) -> None:
    client, _, art_dir, db_path = isolated_env

    # 1. Decide on an economy preset (online_calibration=true) for 16 tasks to trigger OnlineRollingCalibration
    init_tau_e = None
    recalibrated_any = False

    for i in range(16):
        is_high = i < 4
        r_dec = client.post(
            "/v1/route/decide",
            json={
                "task_id": f"ci-task-{i}",
                "round_idx": 2,
                "preset": "economy",
                "history": [
                    {
                        "round_idx": 0,
                        "passed": False,
                        "status": "fail",
                        "error_category": "AssertionError" if is_high else "TypeError",
                        "tests_run": 5,
                        "failed_tests_count": 1 if is_high else 4,
                        "raw_error_len": 350,
                        "traceback_depth": 1 if is_high else 4,
                        "has_task_func_frame": 1 if is_high else 0,
                    },
                    {
                        "round_idx": 1,
                        "passed": False,
                        "status": "fail",
                        "error_category": "AssertionError" if is_high else "TypeError",
                        "tests_run": 5,
                        "failed_tests_count": 1 if is_high else 4,
                        "raw_error_len": 350,
                        "traceback_depth": 1 if is_high else 4,
                        "has_task_func_frame": 1 if is_high else 0,
                        "code_changed": 1,
                    },
                ],
            },
        )
        assert r_dec.status_code == 200
        dec = r_dec.json()
        if init_tau_e is None:
            init_tau_e = dec["thresholds"]["tau_escalate"]

        # Send causal feedback referencing decision_id (feature_vector auto-backfilled from ledger!)
        r_fb = client.post(
            "/v1/route/feedback",
            json={
                "task_id": f"ci-task-{i}",
                "decision_id": dec["decision_id"],
                "round_idx": 2,
                "preset": "economy",
                "action_taken": "escalate_strong",
                "passed": is_high,  # Only first 4 pass -> 12 false positives to trigger threshold shift
                "cost_usd": 0.0020 if is_high else 0.0010,
                "estimated_full_strong_usd": 0.0050,
                "latency_sec": 3.5,
                "weak_calls": 1,
                "strong_calls": 1 if is_high else 0,
                "early_stopped": not is_high,
                "is_task_final": True,
            },
        )
        assert r_fb.status_code == 200
        fb = r_fb.json()
        assert fb["online_updated"] is True
        if fb["recalibrated"]:
            recalibrated_any = True

    assert recalibrated_any is True

    # Verify metrics summary aggregated all 16 tasks + savings
    r_met = client.get("/v1/metrics/summary")
    assert r_met.status_code == 200
    met = r_met.json()
    assert met["total_tasks"] == 16
    assert met["passed_tasks"] == 4
    assert met["pass_rate_pct"] == 25.0
    assert met["total_decisions"] == 16
    assert met["total_feedback_events"] == 16
    assert met["estimated_saving_pct"] > 50.0
    assert met["early_stop_tasks"] == 12

    # Verify online calibration state persists across service restart (lifespan load)
    app2 = create_app(
        artifacts_dir=art_dir,
        db_path=db_path,
        provider=DynamicMockProvider(ModelRegistry()),
    )
    with TestClient(app2) as client2:
        arts2 = client2.get("/v1/artifacts").json()["artifacts"]
        default_art = [a for a in arts2 if a["is_default"]][0]
        assert default_art["observed_tasks"] == 16
        assert default_art["online_recalibrations"] >= 1


def test_repair_sync_early_exit_clean_handoff_and_early_stop(isolated_env) -> None:
    client, provider, _, _ = isolated_env

    test_code = (
        "import unittest\n"
        "class TestCases(unittest.TestCase):\n"
        "    def test_one(self):\n"
        "        self.assertEqual(task_func(2), 4)\n"
        "    def test_two(self):\n"
        "        self.assertEqual(task_func(5), 10)\n"
    )

    # Case A: Immediate C0 Early Exit (takeover passing initial_code -> 0 LLM calls)
    r_c0 = client.post(
        "/v1/repair",
        json={
            "task_id": "rep-c0-pass",
            "task_prompt": "Double x.",
            "test_code": test_code,
            "initial_code": "def task_func(x):\n    return x * 2",
        },
    )
    assert r_c0.status_code == 200
    d_c0 = r_c0.json()
    assert d_c0["passed"] is True
    assert d_c0["stopped_reason"] == "passed_c0"
    assert d_c0["cost_report"]["weak_calls"] == 0
    assert d_c0["cost_report"]["strong_calls"] == 0

    # Case B: Clean-Handoff Rollback (Scheme A) escalation -> strong fixes on R2
    provider.set_responses(
        [
            "```python\ndef task_func(x):\n    return x + 2  # C0_BASE\n```",
            "```python\ndef task_func(x):\n    return x + 99  # WEAK_STALLED\n```",
            "```python\ndef task_func(x):\n    return x * 2\n```",
        ]
    )
    r_esc = client.post(
        "/v1/repair",
        json={
            "task_id": "rep-handoff",
            "task_prompt": "Double x.",
            "test_code": test_code,
            "preset": "custom",
            "custom_policy": {
                "tau_escalate": 0.05,
                "tau_stop": 0.0,
                "handoff_policy": "rollback_c0_with_notice",
            },
        },
    )
    assert r_esc.status_code == 200
    d_esc = r_esc.json()
    assert d_esc["passed"] is True
    assert d_esc["stopped_reason"] == "passed"
    assert d_esc["rounds"][2]["action"] == "escalate_strong"
    assert d_esc["rounds"][2]["handoff_mode"] == "rollback_c0_with_notice"
    assert d_esc["rounds"][2]["source_round_idx"] == 0
    assert "C0_BASE" in provider.calls[2]["messages"][1]["content"]
    assert "WEAK_STALLED" not in provider.calls[2]["messages"][1]["content"]

    # Case C: Dual-Fail Early Stop -> returns structured HandoffDiagnosis with 0 strong calls
    provider.set_responses(
        [
            "```python\nimport nonexistent_pkg_xyz\ndef task_func(x): return x\n```",
            "```python\nimport nonexistent_pkg_xyz\ndef task_func(x): return x + 1\n```",
        ]
    )
    r_stop = client.post(
        "/v1/repair",
        json={
            "task_id": "rep-dualfail",
            "task_prompt": "Double x.",
            "test_code": test_code,
            "preset": "custom",
            "custom_policy": {
                "tau_escalate": 0.95,
                "tau_stop": 0.90,
            },
        },
    )
    assert r_stop.status_code == 200
    d_stop = r_stop.json()
    assert d_stop["passed"] is False
    assert d_stop["stopped_reason"] == "early_stop_dualfail"
    assert d_stop["cost_report"]["strong_calls"] == 0
    assert d_stop["handoff_diagnosis"] is not None
    assert d_stop["handoff_diagnosis"]["error_category"] == "ImportError"
    assert d_stop["handoff_diagnosis"]["stopped_at_round"] == 2
    assert len(d_stop["handoff_diagnosis"]["recommended_human_actions"]) >= 1


def test_repair_sse_streaming_and_async_jobs(isolated_env) -> None:
    client, provider, _, _ = isolated_env

    test_code = (
        "import unittest\n"
        "class TestCases(unittest.TestCase):\n"
        "    def test_sq(self):\n"
        "        self.assertEqual(task_func(4), 16)\n"
    )

    # 1. SSE streaming (`stream=true`)
    provider.set_responses(
        [
            "```python\ndef task_func(x): return x + 1\n```",
            "```python\ndef task_func(x): return x * x\n```",
        ]
    )
    with client.stream(
        "POST",
        "/v1/repair",
        json={
            "task_id": "rep-sse-1",
            "task_prompt": "Return x squared.",
            "test_code": test_code,
            "stream": True,
        },
    ) as resp:
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers["content-type"]
        raw_stream = "".join(resp.iter_text())

    events = []
    for chunk in raw_stream.strip().split("\n\n"):
        lines = chunk.splitlines()
        ev_name = next((ln.split("event: ", 1)[1] for ln in lines if ln.startswith("event: ")), "")
        data_str = next((ln.split("data: ", 1)[1] for ln in lines if ln.startswith("data: ")), "{}")
        events.append((ev_name, json.loads(data_str)))

    event_names = [e[0] for e in events]
    assert "started" in event_names
    assert "routing_decision" in event_names
    assert "round_completed" in event_names
    assert event_names[-1] == "completed"
    assert events[-1][1]["passed"] is True

    # 2. Async Job submission & polling
    provider.set_responses(
        [
            "```python\ndef task_func(x): return 0\n```",
            "```python\ndef task_func(x): return x * x\n```",
        ]
    )
    r_sub = client.post(
        "/v1/repair/jobs",
        json={
            "task_id": "rep-job-1",
            "task_prompt": "Return x squared.",
            "test_code": test_code,
        },
    )
    assert r_sub.status_code == 202
    job_id = r_sub.json()["job_id"]

    final_job = None
    for _ in range(50):
        r_poll = client.get(f"/v1/repair/jobs/{job_id}")
        assert r_poll.status_code == 200
        final_job = r_poll.json()
        if final_job["status"] in {"completed", "failed"}:
            break
        time.sleep(0.1)

    assert final_job is not None
    assert final_job["status"] == "completed"
    assert final_job["result"]["passed"] is True

    # Unknown job_id -> 404
    assert client.get("/v1/repair/jobs/job_nonexistent").status_code == 404


def test_offline_calibrate_and_hot_reload(isolated_env) -> None:
    client, _, art_dir, _ = isolated_env

    # Synthesize 20 dual-trajectory tasks (10 regret=1, 10 dual-fail/weak-pass=0) for 5-fold OOF calibration
    rng = np.random.default_rng(123)
    tasks_payload = []
    steps_payload = []

    for i in range(20):
        tid = f"cal-task-{i}"
        is_regret = 1 if i < 10 else 0
        is_df = 1 if i >= 15 else 0
        weak_pass = 1 if (10 <= i < 15) else 0

        tasks_payload.append(
            {
                "task_id": tid,
                "r0_pass": 0,
                "r0_cost_usd": 0.0005,
                "weak_rounds": [
                    {"round_idx": 1, "passed": 0, "cost_usd": 0.0006},
                    {"round_idx": 2, "passed": weak_pass, "cost_usd": 0.0006},
                    {"round_idx": 3, "passed": weak_pass, "cost_usd": 0.0006},
                    {"round_idx": 4, "passed": weak_pass, "cost_usd": 0.0006},
                ],
                "strong_rounds": [
                    {"round_idx": 1, "passed": 1 if (is_regret or weak_pass) else 0, "cost_usd": 0.0025},
                    *[{"round_idx": r, "passed": 0, "cost_usd": 0.0025} for r in range(2, 5)],
                ],
                "y_regret_t4": is_regret,
                "is_dual_fail_t4": is_df,
            }
        )
        for r_idx in range(1, 3 if weak_pass else 5):
            feats = {fn: 0.0 for fn in FEATURE_NAMES_17}
            feats["error_is_assertion"] = 1.0 if is_regret else 0.0
            feats["has_task_func_frame"] = 1.0 if is_regret else 0.0
            feats["failed_tests_count"] = float(np.log1p(1 if is_regret else 6))
            feats["tests_run"] = float(np.log1p(6))
            feats["fail_ratio"] = 0.17 if is_regret else 1.0
            feats["traceback_depth"] = float(np.log1p(1 if is_regret else 5))
            feats["round_idx"] = float(r_idx)
            feats["stagnation_rounds"] = float(max(0, r_idx - 1)) + float(rng.uniform(0, 0.05))
            steps_payload.append(
                {
                    "task_id": tid,
                    "round_idx": r_idx,
                    "features": feats,
                    "y_regret_step": 1 if i == 15 else is_regret,
                    "y_dual_fail_step": is_df,
                }
            )

    r_cal = client.post(
        "/v1/calibrate",
        json={
            "weak_model": "gpt-4o-mini",
            "strong_model": "o3-pro",
            "utility_multiplier_k": 2.0,
            "tasks": tasks_payload,
            "steps": steps_payload,
        },
    )
    assert r_cal.status_code == 200
    cal = r_cal.json()
    assert cal["model_pair"] == "gpt-4o-mini__o3-pro"
    assert cal["label_source"] == "remaining_budget"
    assert cal["labels_changed"] == 4
    assert cal["hot_reloaded"] is True
    assert cal["oof_auc"] is not None and cal["oof_auc"] > 0.85
    assert (art_dir / "gpt-4o-mini__o3-pro.json").exists()

    # Verify hot-reloaded artifact is immediately visible and active without cold-start guard!
    r_arts = client.get("/v1/artifacts")
    pair_ids = {a["model_pair"] for a in r_arts.json()["artifacts"]}
    assert "gpt-4o-mini__o3-pro" in pair_ids

    r_dec = client.post(
        "/v1/route/decide",
        json={
            "task_id": "cal-verify-1",
            "round_idx": 2,
            "weak_model": "gpt-4o-mini",
            "strong_model": "o3-pro",
            "latest_state": {
                "round_idx": 1,
                "passed": False,
                "error_category": "AssertionError",
                "tests_run": 6,
                "failed_tests_count": 1,
                "has_task_func_frame": 1,
                "traceback_depth": 1,
            },
        },
    )
    assert r_dec.status_code == 200
    dec = r_dec.json()
    assert dec["cold_start_active"] is False
    assert dec["model_pair"] == "gpt-4o-mini__o3-pro"
    assert dec["action"] == "escalate_strong"
