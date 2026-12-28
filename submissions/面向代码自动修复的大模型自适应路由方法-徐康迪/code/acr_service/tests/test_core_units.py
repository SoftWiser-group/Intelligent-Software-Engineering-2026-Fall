"""Unit tests for CI parser, Clean-Handoff Rollback, OnlineRollingCalibration, presets, cold-start, and orchestrator."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from acr_service.core.ci_parser import (
    FEATURE_NAMES_17,
    clean_traceback_text,
    compute_ci_diagnostics,
    extract_17d_features,
    parse_ci_output,
)
from acr_service.core.handoff import (
    ROLLBACK_WEAK_TRACE_MAX_CHARS,
    build_repair_prompt,
    determine_handoff,
    has_strict_progress,
)
from acr_service.core.orchestrator import RepairOrchestrator
from acr_service.core.providers import BaseLLMProvider, LLMCallResult, ModelRegistry
from acr_service.core.router import OnlineRollingCalibration, RegretGatedCascadeRouter
from acr_service.core.sandbox import DockerSandboxBackend, SubprocessSandboxBackend
from acr_service.core.schemas import (
    CustomPolicyOverrides,
    HandoffPolicy,
    PresetName,
    RepairRequest,
    RoundStateInput,
    RouteDecideRequest,
    RouteFeedbackRequest,
    RouterAction,
    StoppedReason,
)


# ------------------------------------------------------------------------------
# 1. CI Parser (unittest & pytest) Tests
# ------------------------------------------------------------------------------


def test_parse_pytest_output_fail_and_pass() -> None:
    pytest_fail = (
        "F.F\n"
        "=================================== FAILURES ===================================\n"
        "_______________________________ test_edge_case _________________________________\n"
        "test_solution.py:12: in test_edge_case\n"
        "    assert task_func([1, 2]) == 4\n"
        "E   AssertionError: assert 3 == 4\n"
        "=========================== short test summary info ============================\n"
        "FAILED test_solution.py::test_edge_case - AssertionError: assert 3 == 4\n"
        "FAILED test_solution.py::test_empty - ValueError: empty input\n"
        "2 failed, 1 passed in 0.08s\n"
    )
    res = parse_ci_output(pytest_fail, framework="auto")
    assert res["framework"] == "pytest"
    assert res["passed"] == 0
    assert res["tests_run"] == 3
    assert res["num_failures"] == 2
    assert res["diagnostics"]["error_category"] == "AssertionError"
    assert res["diagnostics"]["failed_test_name"] == "test_edge_case"
    assert abs(res["diagnostics"]["fail_ratio"] - round(2 / 3, 4)) < 1e-6

    pytest_pass = "...\n3 passed in 0.02s\n"
    res_p = parse_ci_output(pytest_pass, framework="pytest")
    assert res_p["passed"] == 1
    assert res_p["tests_run"] == 3
    assert res_p["diagnostics"]["error_category"] == "Passed"


def test_parse_unittest_output() -> None:
    ut_fail = (
        "__test__.TestCases.test_bad_type:\n"
        "Traceback (most recent call last):\n"
        '  File "__test__.py", line 25, in test_bad_type\n'
        '  File "__test__.py", line 10, in task_func\n'
        "TypeError: unsupported operand type(s)\n\n"
        "Ran 4 tests in 0.012s\n\n"
        "FAILED (errors=1)\n"
    )
    res = parse_ci_output(ut_fail, framework="unittest")
    assert res["passed"] == 0
    assert res["tests_run"] == 4
    assert res["num_errors"] == 1
    assert res["diagnostics"]["error_category"] == "TypeError"
    assert res["diagnostics"]["has_task_func_frame"] == 1
    assert res["diagnostics"]["traceback_depth"] == 2


# ------------------------------------------------------------------------------
# 2. Clean-Handoff Rollback (Scheme A / Scheme B / Keep Weak) Tests
# ------------------------------------------------------------------------------


def _make_round(
    round_idx: int,
    code: str,
    tests_run: int,
    failed: int,
    raw_error: str,
    error_cat: str = "AssertionError",
) -> dict[str, Any]:
    return {
        "round_idx": round_idx,
        "round_model_alias": "qwen3-coder-flash",
        "passed": 0,
        "status": "fail",
        "extracted_code": code,
        "raw_error": raw_error,
        "cleaned_traceback": clean_traceback_text(raw_error),
        "error_category": error_cat,
        "exception_type": error_cat,
        "failed_test_name": "test_case_1",
        "tests_run": tests_run,
        "failed_tests_count": failed,
        "fail_ratio": round(failed / tests_run, 4) if tests_run > 0 else 1.0,
        "progress_state": "same",
        "code_changed": 1 if round_idx > 0 else 0,
    }


def test_clean_handoff_strict_progress_keeps_weak() -> None:
    r0 = _make_round(0, "def task_func(x): return x", tests_run=5, failed=3, raw_error="AssertionError: r0")
    r1 = _make_round(1, "def task_func(x): return x + 1  # WEAK_IMPROVED", tests_run=5, failed=1, raw_error="AssertionError: r1")
    assert has_strict_progress(r0, r1) is True

    msgs, base_rec, reverted, mode, strict_prog = build_repair_prompt(
        task_prompt="Return x + 2.",
        history=[r0, r1],
        next_round_idx=2,
        is_first_escalation=True,
        handoff_policy="rollback_c0_with_notice",
    )
    assert strict_prog is True
    assert mode == "keep_weak"
    assert base_rec["round_idx"] == 1
    assert "WEAK_IMPROVED" in msgs[1]["content"]

    # Case 2 of strict progress: recovered from 0 runnable tests to > 0 runnable tests
    r0_crash = _make_round(0, "def task_func(x): broken", tests_run=0, failed=1, raw_error="SyntaxError: bad")
    r1_runnable = _make_round(1, "def task_func(x): return x", tests_run=5, failed=2, raw_error="AssertionError: fail")
    assert has_strict_progress(r0_crash, r1_runnable) is True


def test_clean_handoff_scheme_a_rollback_c0_with_notice() -> None:
    long_weak_trace = "Traceback (most recent call last):\n" + ("  File \"__test__.py\", line 99, in helper\n" * 20) + "AssertionError: weak_failed_tail_marker"
    r0 = _make_round(0, "def task_func(x): return x  # CLEAN_C0_CODE", tests_run=5, failed=2, raw_error="AssertionError: c0_err")
    r1 = _make_round(1, "def task_func(x): return x * 999  # NOISY_WEAK_CODE_MUST_DISCARD", tests_run=5, failed=2, raw_error=long_weak_trace)

    assert has_strict_progress(r0, r1) is False
    msgs, base_rec, reverted, mode, strict_prog = build_repair_prompt(
        task_prompt="Compute result.",
        history=[r0, r1],
        next_round_idx=2,
        is_first_escalation=True,
        handoff_policy="rollback_c0_with_notice",
    )
    user_msg = msgs[1]["content"]

    assert strict_prog is False
    assert mode == "rollback_c0_with_notice"
    assert reverted is True
    assert base_rec["round_idx"] == 0
    assert "CLEAN_C0_CODE" in user_msg
    assert "NOISY_WEAK_CODE_MUST_DISCARD" not in user_msg
    assert "Clean-Handoff Rollback Notice" in user_msg
    assert "weak_failed_tail_marker" in user_msg
    assert "- Summary: R0(C0):" in user_msg

    # Verify weak traceback block inside rollback notice is strictly <= 350 chars
    notice_trace = user_msg.split("```text\n", 1)[1].split("\n```", 1)[0]
    assert len(notice_trace) <= ROLLBACK_WEAK_TRACE_MAX_CHARS


def test_clean_handoff_scheme_b_reset_clean_c0() -> None:
    r0 = _make_round(0, "def task_func(x): return x  # CLEAN_C0_CODE", tests_run=5, failed=2, raw_error="AssertionError: c0_err")
    r1 = _make_round(1, "def task_func(x): return -1  # WEAK_CODE_DISCARD", tests_run=5, failed=3, raw_error="ValueError: WEAK_FAIL_HISTORY_CLEAR")

    msgs, base_rec, reverted, mode, strict_prog = build_repair_prompt(
        task_prompt="Compute result.",
        history=[r0, r1],
        next_round_idx=2,
        is_first_escalation=True,
        handoff_policy="reset_clean_c0",
    )
    user_msg = msgs[1]["content"]

    assert strict_prog is False
    assert mode == "reset_clean_c0"
    assert reverted is True
    assert base_rec["round_idx"] == 0
    assert "CLEAN_C0_CODE" in user_msg
    assert "WEAK_CODE_DISCARD" not in user_msg
    assert "WEAK_FAIL_HISTORY_CLEAR" not in user_msg
    assert "Rollback Notice" not in user_msg
    assert "Round 1" not in user_msg


# ------------------------------------------------------------------------------
# 3. Presets, Cold-Start Protection & OnlineRollingCalibration Tests
# ------------------------------------------------------------------------------


def test_presets_switching_and_custom_overrides() -> None:
    router = RegretGatedCascadeRouter()

    p_econ = router.resolve_policy(PresetName.economy)
    p_bal = router.resolve_policy(PresetName.balanced)
    p_qual = router.resolve_policy(PresetName.quality)

    assert p_econ.utility_multiplier_k == 1.2
    assert p_econ.lambda_fp == 0.50
    assert p_econ.max_rounds == 3
    assert p_econ.tau_escalate > p_bal.tau_escalate
    assert p_econ.tau_stop > p_bal.tau_stop
    assert p_econ.handoff_policy == HandoffPolicy.rollback_c0_with_notice

    assert p_bal.utility_multiplier_k == 2.0
    assert p_bal.lambda_fp == 0.28
    assert p_bal.max_rounds == 4
    assert abs(p_bal.tau_escalate - 0.40) < 1e-9
    assert abs(p_bal.tau_stop - 0.31666666666666665) < 1e-9
    assert p_bal.handoff_policy == HandoffPolicy.rollback_c0_with_notice

    assert p_qual.utility_multiplier_k == 5.0
    assert p_qual.lambda_fp == 0.12
    assert p_qual.max_rounds == 4
    assert p_qual.tau_stop == 0.0
    assert p_qual.handoff_policy == HandoffPolicy.reset_clean_c0

    # Custom request-level override (including probe_rounds=0 and max_budget_usd)
    p_cust = router.resolve_policy(
        PresetName.custom,
        custom_policy=CustomPolicyOverrides(
            tau_escalate=0.65,
            tau_stop=0.10,
            probe_rounds=0,
            max_rounds=2,
            handoff_policy=HandoffPolicy.reset_clean_c0,
            online_calibration=True,
            max_budget_usd=0.05,
        ),
    )
    assert p_cust.tau_escalate == 0.65
    assert p_cust.tau_stop == 0.10
    assert p_cust.probe_rounds == 0
    assert p_cust.max_rounds == 2
    assert p_cust.handoff_policy == HandoffPolicy.reset_clean_c0
    assert p_cust.online_calibration is True
    assert p_cust.max_budget_usd == 0.05


def test_cold_start_protection_for_unknown_model_pair() -> None:
    router = RegretGatedCascadeRouter(cold_start_safe_tasks=3)

    # Construct a very-low regret state (ImportError + high failed tests + deep traceback)
    # that triggers early_stop_dualfail on default pair, but MUST NOT early stop on cold-start pair!
    low_regret_state = RoundStateInput(
        round_idx=1,
        passed=False,
        status="fail",
        error_category="ImportError",
        exception_type="ModuleNotFoundError",
        failed_tests_count=10,
        tests_run=10,
        fail_ratio=1.0,
        raw_error_len=1200,
        traceback_depth=8,
        has_task_func_frame=0,
        stagnation_rounds=2,
        progress_state="worse",
        error_transition="RT->RT",
        code_changed=1,
    )

    # Known pair -> triggers early_stop_dualfail with structured HandoffDiagnosis
    dec_known = router.decide(
        RouteDecideRequest(
            task_id="known-1",
            round_idx=2,
            weak_model="qwen3-coder-flash",
            strong_model="deepseek-v4-pro",
            preset=PresetName.balanced,
            latest_state=low_regret_state,
        )
    )
    assert dec_known.regret_prob < 0.3167
    assert dec_known.action == RouterAction.early_stop_dualfail
    assert dec_known.cold_start_active is False
    assert dec_known.handoff_diagnosis is not None
    assert dec_known.handoff_diagnosis.error_category == "ImportError"
    assert len(dec_known.handoff_diagnosis.recommended_human_actions) >= 1

    # Unknown new model pair -> warm-starts from default, forces effective_tau_stop=0.0, enables online calibration
    dec_cold = router.decide(
        RouteDecideRequest(
            task_id="cold-1",
            round_idx=2,
            weak_model="llama3-8b-code",
            strong_model="claude-sonnet-next",
            preset=PresetName.balanced,
            latest_state=low_regret_state,
        )
    )
    assert dec_cold.cold_start_active is True
    assert dec_cold.online_calibration_active is True
    assert dec_cold.thresholds.effective_tau_stop == 0.0
    assert dec_cold.action == RouterAction.weak_continue  # NOT early_stop_dualfail!

    # After observing cold_start_safe_tasks=3 tasks, cold-start safety period exits
    for i in range(3):
        fb_resp, _ = router.record_feedback(
            RouteFeedbackRequest(
                task_id=f"cold-fb-{i}",
                round_idx=2,
                weak_model="llama3-8b-code",
                strong_model="claude-sonnet-next",
                action_taken="weak_continue",
                passed=(i % 2 == 0),
                regret_prob=0.2,
                feature_vector=dec_cold.feature_vector,
            )
        )
    assert fb_resp.observed_tasks_for_pair == 3
    assert fb_resp.cold_start_active is False
    assert fb_resp.effective_tau_stop > 0.0


def test_online_rolling_calibration_updates_thresholds_and_serializes() -> None:
    router = RegretGatedCascadeRouter()
    art = router.get_default_artifact()
    cal = OnlineRollingCalibration(
        prior_artifact=art,
        init_tau_escalate=0.40,
        init_tau_stop=0.26,
        lambda_fp=0.50,  # Economy high FP penalty should push tau_escalate upward when FPs are high
        window_size=30,
        recalib_every=8,
        min_samples=16,
    )

    rng = np.random.default_rng(7)
    recalibrated_once = False
    for i in range(16):
        x = art.scaler_mean + rng.normal(0.0, 0.5, size=len(FEATURE_NAMES_17))
        # Simulate many false positives at moderate prob (0.45..0.60) and true positives at high prob (0.75+)
        if i < 4:
            pred_p, y = 0.80, 1
        else:
            pred_p, y = 0.48, 0
        if cal.update_one(x=x, y_regret=y, pred_p=pred_p):
            recalibrated_once = True

    assert recalibrated_once is True
    assert cal.recalibrations == 1
    assert cal.tau_escalate > 0.40  # Pushed higher due to FPs at 0.48 with lambda_fp=0.50

    # Roundtrip serialization
    state = cal.to_state_dict()
    cal2 = OnlineRollingCalibration(prior_artifact=art)
    cal2.load_state_dict(state)
    assert abs(cal2.tau_escalate - cal.tau_escalate) < 1e-12
    assert abs(cal2.tau_stop - cal.tau_stop) < 1e-12
    assert cal2.recalibrations == 1
    assert np.allclose(cal2.coef, cal.coef)


# ------------------------------------------------------------------------------
# 4. Sandbox & End-to-End Orchestrator Tests (Mock Provider + Real Subprocess)
# ------------------------------------------------------------------------------


class ScriptedMockProvider(BaseLLMProvider):
    """Deterministic scripted LLM provider returning predefined code per call."""

    def __init__(self, responses: list[str], registry: ModelRegistry) -> None:
        self.responses = list(responses)
        self.registry = registry
        self.calls: list[dict[str, Any]] = []

    def generate(
        self,
        model_name: str,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        max_tokens: int = 4096,
        role_hint: str = "default",
        timeout: float = 120.0,
    ) -> LLMCallResult:
        idx = min(len(self.calls), len(self.responses) - 1)
        raw = self.responses[idx]
        self.calls.append({"model_name": model_name, "role_hint": role_hint, "messages": messages})
        p_tok, c_tok = 400, 180
        return LLMCallResult(
            raw_response=raw,
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            total_tokens=p_tok + c_tok,
            latency_sec=0.05,
            cost_usd=self.registry.compute_cost_usd(model_name, p_tok, c_tok, role_hint=role_hint),
            model_name=model_name,
        )


def test_sandbox_unittest_and_pytest_execution() -> None:
    sandbox = SubprocessSandboxBackend()

    # Unittest pass
    ut_test = (
        "import unittest\n"
        "class TestCases(unittest.TestCase):\n"
        "    def test_add(self):\n"
        "        self.assertEqual(task_func(2, 3), 5)\n"
    )
    r_ok = sandbox.evaluate("def task_func(a, b): return a + b", ut_test)
    assert r_ok.passed == 1 and r_ok.tests_run == 1

    # Pytest fail
    pt_test = "def test_mul():\n    assert task_func(2, 3) == 6\n"
    r_fail = sandbox.evaluate("def task_func(a, b): return a + b", pt_test, test_framework="pytest")
    assert r_fail.passed == 0 and r_fail.tests_run == 1 and r_fail.num_failures == 1

    # Docker interface reserved
    with pytest.raises(NotImplementedError):
        DockerSandboxBackend().evaluate("def task_func(): pass", ut_test)


def test_orchestrator_escalates_with_clean_handoff_and_passes() -> None:
    router = RegretGatedCascadeRouter()
    provider = ScriptedMockProvider(
        responses=[
            # Round 0 (weak C0): AssertionError (1/2 fail)
            "```python\ndef task_func(x):\n    return x + 1  # C0_MARKER\n```",
            # Round 1 (weak probe): no strict progress (still 1/2 fail)
            "```python\ndef task_func(x):\n    return x + 99  # WEAK_R1_DISCARD_MARKER\n```",
            # Round 2 (strong escalated with Clean-Handoff): fixes it!
            "```python\ndef task_func(x):\n    return x * 2\n```",
        ],
        registry=router.model_registry,
    )
    orch = RepairOrchestrator(router=router, provider=provider, sandbox=SubprocessSandboxBackend())
    test_code = (
        "import unittest\n"
        "class TestCases(unittest.TestCase):\n"
        "    def test_zero(self):\n"
        "        self.assertEqual(task_func(0), 0)\n"
        "    def test_three(self):\n"
        "        self.assertEqual(task_func(3), 6)\n"
    )
    # Use custom tau_escalate=0.10 to guarantee escalation on round 2 for deterministic test
    events: list[str] = []
    resp = orch.run_repair(
        RepairRequest(
            task_id="orch-test-1",
            task_prompt="Return x * 2.",
            test_code=test_code,
            preset=PresetName.custom,
            custom_policy=CustomPolicyOverrides(
                tau_escalate=0.10,
                tau_stop=0.0,
                handoff_policy=HandoffPolicy.rollback_c0_with_notice,
            ),
        ),
        on_event=lambda ev_t, _: events.append(ev_t),
    )

    assert resp.passed is True
    assert resp.stopped_reason == StoppedReason.passed
    assert len(resp.rounds) == 3  # R0 (weak), R1 (weak probe), R2 (strong escalated)
    assert resp.rounds[1].action == RouterAction.weak_probe.value
    assert resp.rounds[2].action == RouterAction.escalate_strong.value
    assert resp.rounds[2].handoff_mode == "rollback_c0_with_notice"
    assert resp.rounds[2].source_round_idx == 0
    assert resp.rounds[2].reverted_to_best is True
    assert resp.cost_report.weak_calls == 2
    assert resp.cost_report.strong_calls == 1
    assert resp.cost_report.estimated_saving_pct > 0.0
    assert "started" in events and "completed" in events

    # Verify the prompt sent to strong model at round 2 rolled back to C0 and dropped R1 code!
    r2_user_prompt = provider.calls[2]["messages"][1]["content"]
    assert "C0_MARKER" in r2_user_prompt
    assert "WEAK_R1_DISCARD_MARKER" not in r2_user_prompt
    assert "Clean-Handoff Rollback Notice" in r2_user_prompt
