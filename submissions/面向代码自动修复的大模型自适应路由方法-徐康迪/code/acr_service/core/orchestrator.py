"""Multi-round CI repair state machine orchestrating sandbox, router, Clean-Handoff, and providers."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from acr_service.core.ci_parser import compute_ci_diagnostics, compute_progress_features
from acr_service.core.handoff import build_c0_generation_messages, build_repair_prompt
from acr_service.core.providers import BaseLLMProvider, ModelRegistry, extract_python_code
from acr_service.core.router import RegretGatedCascadeRouter, build_handoff_diagnosis
from acr_service.core.sandbox import SandboxBackend, SubprocessSandboxBackend
from acr_service.core.schemas import (
    CIDiagnostics,
    CostReport,
    HandoffDiagnosis,
    ProgressFeatures,
    RepairRequest,
    RepairResponse,
    RoundRecord,
    RouterAction,
    StoppedReason,
)

EventCallback = Callable[[str, dict[str, Any]], None]


def _estimate_full_strong_usd(
    rounds: list[RoundRecord],
    strong_model: str,
    model_registry: ModelRegistry,
) -> float:
    """Estimate equivalent Full-Strong (Strong C0 + Strong repair) cost for savings accounting."""
    est = 0.0
    for rec in rounds:
        if rec.model_role == "none":
            continue
        if rec.model_role == "strong":
            est += float(rec.cost_usd)
        else:
            est += model_registry.compute_cost_usd(
                strong_model,
                prompt_tokens=rec.prompt_tokens,
                completion_tokens=rec.completion_tokens,
                role_hint="strong",
            )
    # If task was early-stopped after weak probe, a Full-Strong pipeline would have also spent
    # at least the remaining repair rounds (approximated using the last non-empty round's token footprint).
    if rounds and rounds[-1].action == RouterAction.early_stop_dualfail.value:
        last_real = next((r for r in reversed(rounds) if r.model_role != "none"), None)
        if last_real is not None:
            est += model_registry.compute_cost_usd(
                strong_model,
                prompt_tokens=max(800, last_real.prompt_tokens),
                completion_tokens=max(400, last_real.completion_tokens),
                role_hint="strong",
            )
    return round(est, 8)


class RepairOrchestrator:
    """End-to-end Weak-Start Regret-Gated Cascade multi-round repair orchestrator."""

    def __init__(
        self,
        router: RegretGatedCascadeRouter,
        provider: BaseLLMProvider,
        sandbox: SandboxBackend | None = None,
        model_registry: ModelRegistry | None = None,
    ) -> None:
        self.router = router
        self.provider = provider
        self.sandbox = sandbox or SubprocessSandboxBackend()
        self.model_registry = model_registry or router.model_registry

    def run_repair(
        self,
        request: RepairRequest,
        on_event: EventCallback | None = None,
    ) -> RepairResponse:
        """Execute full managed repair loop with optional live event callbacks (for SSE)."""
        task_id = request.task_id or f"task_{uuid.uuid4().hex[:10]}"
        w_model, s_model, model_pair = self.router.resolve_pair(request.weak_model, request.strong_model)
        policy = self.router.resolve_policy(
            preset=request.preset,
            custom_policy=request.custom_policy,
            model_pair=model_pair,
        )

        def _emit(event_type: str, payload: dict[str, Any]) -> None:
            if on_event is not None:
                on_event(event_type, payload)

        _emit(
            "started",
            {
                "task_id": task_id,
                "model_pair": model_pair,
                "weak_model": w_model,
                "strong_model": s_model,
                "preset": policy.preset.value,
                "max_rounds": policy.max_rounds,
                "handoff_policy": policy.handoff_policy.value,
            },
        )

        rounds: list[RoundRecord] = []
        history_dicts: list[dict[str, Any]] = []
        # Separate prompt history used after `reset_clean_c0` so discarded weak attempts stay cleared
        prompt_history: list[dict[str, Any]] = []

        # ------------------------------------------------------------------
        # Round 0: Generate C0 with weak model (or take over caller's initial_code)
        # ------------------------------------------------------------------
        if request.initial_code is not None and request.initial_code.strip():
            c0_code = request.initial_code.strip()
            c0_ptok = c0_ctok = c0_rtok = c0_ttok = 0
            c0_cost = 0.0
            c0_lat = 0.0
            c0_action = "initial_code_takeover"
        else:
            c0_msgs = build_c0_generation_messages(request.task_prompt)
            c0_res = self.provider.generate(
                model_name=w_model,
                messages=c0_msgs,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                role_hint="weak",
            )
            c0_code = extract_python_code(c0_res.raw_response, entry_point=request.entry_point)
            c0_ptok = c0_res.prompt_tokens
            c0_ctok = c0_res.completion_tokens
            c0_rtok = c0_res.reasoning_tokens
            c0_ttok = c0_res.total_tokens
            c0_cost = c0_res.cost_usd
            c0_lat = c0_res.latency_sec
            c0_action = "weak_c0_generate"

        ev0 = self.sandbox.evaluate(
            candidate_code=c0_code,
            test_code=request.test_code,
            timeout=request.eval_timeout_sec,
            test_framework=request.test_framework,
        )
        diag0 = compute_ci_diagnostics(
            passed=ev0.passed,
            status=ev0.status,
            raw_error=ev0.error,
            tests_run=ev0.tests_run,
            num_failures=ev0.num_failures,
            num_errors=ev0.num_errors,
        )
        prog0 = compute_progress_features(
            prev_rec=None,
            curr_diag=diag0,
            curr_passed=ev0.passed,
            curr_code=c0_code,
        )
        r0_dict: dict[str, Any] = {
            "round_idx": 0,
            "round_model_alias": w_model,
            "model_name": w_model,
            "model_role": "weak",
            "passed": int(ev0.passed),
            "status": ev0.status,
            "extracted_code": c0_code,
            "code": c0_code,
            "raw_error": ev0.error,
            **diag0,
            **prog0,
        }
        r0_rec = RoundRecord(
            round_idx=0,
            model_role="weak",
            model_name=w_model,
            action=c0_action,
            regret_prob=0.0,
            passed=bool(ev0.passed == 1),
            status=ev0.status,
            code=c0_code,
            raw_error=ev0.error,
            diagnostics=CIDiagnostics(**diag0),
            progress=ProgressFeatures(**prog0),
            handoff_mode="none",
            source_round_idx=0,
            reverted_to_best=False,
            prompt_tokens=c0_ptok,
            completion_tokens=c0_ctok,
            reasoning_tokens=c0_rtok,
            total_tokens=c0_ttok,
            cost_usd=c0_cost,
            latency_sec=c0_lat,
            eval_sec=ev0.eval_sec,
        )
        rounds.append(r0_rec)
        history_dicts.append(r0_dict)
        prompt_history.append(r0_dict)

        _emit("round_completed", r0_rec.model_dump())

        if ev0.passed == 1:
            resp = self._finalize_response(
                task_id=task_id,
                passed=True,
                final_code=c0_code,
                stopped_reason=StoppedReason.passed_c0,
                preset=policy.preset,
                model_pair=model_pair,
                weak_model=w_model,
                strong_model=s_model,
                handoff_diagnosis=None,
                rounds=rounds,
            )
            _emit("completed", resp.model_dump())
            return resp

        # ------------------------------------------------------------------
        # Rounds 1 .. max_rounds: Regret-Gated Cascade Multi-Round Loop
        # ------------------------------------------------------------------
        escalated_to_strong = False
        cumulative_usd = c0_cost
        final_code = c0_code
        stopped_reason = StoppedReason.max_rounds_reached
        handoff_diag: HandoffDiagnosis | None = None
        passed_final = False

        for r_idx in range(1, policy.max_rounds + 1):
            if policy.max_budget_usd is not None and cumulative_usd >= policy.max_budget_usd:
                stopped_reason = StoppedReason.budget_exceeded
                break

            decision = self.router.decide_from_history(
                task_id=task_id,
                history=history_dicts,
                round_idx=r_idx,
                escalated_to_strong=escalated_to_strong,
                weak_model=w_model,
                strong_model=s_model,
                preset=request.preset,
                custom_policy=request.custom_policy,
            )
            _emit("routing_decision", decision.model_dump())

            if decision.action == RouterAction.early_stop_dualfail:
                handoff_diag = decision.handoff_diagnosis or build_handoff_diagnosis(
                    task_id=task_id,
                    stopped_at_round=r_idx,
                    regret_prob=decision.regret_prob,
                    tau_stop=decision.thresholds.effective_tau_stop,
                    history=history_dicts,
                )
                prev_d = history_dicts[-1]
                stop_rec = RoundRecord(
                    round_idx=r_idx,
                    model_role="none",
                    model_name="early_stop",
                    action=RouterAction.early_stop_dualfail.value,
                    regret_prob=decision.regret_prob,
                    passed=False,
                    status="early_stop_dualfail",
                    code=str(prev_d.get("extracted_code", "")),
                    raw_error=str(prev_d.get("raw_error", "")),
                    diagnostics=CIDiagnostics(
                        **{k: prev_d[k] for k in CIDiagnostics.model_fields if k in prev_d}
                    ),
                    progress=ProgressFeatures(
                        prev_failed_tests_count=int(prev_d.get("failed_tests_count", 0)),
                        delta_failed_tests=0,
                        progress_state="same",
                        stagnation_rounds=int(prev_d.get("stagnation_rounds", 0)) + 1,
                        error_transition=str(prev_d.get("error_transition", "Init->RT")),
                        code_changed=0,
                    ),
                    handoff_mode="none",
                    source_round_idx=int(prev_d.get("round_idx", r_idx - 1)),
                    reverted_to_best=False,
                )
                rounds.append(stop_rec)
                stopped_reason = StoppedReason.early_stop_dualfail
                _emit("early_stop", handoff_diag.model_dump())
                break

            is_first_escalation = decision.action == RouterAction.escalate_strong
            if is_first_escalation:
                escalated_to_strong = True

            chosen_role = "strong" if decision.target_model == s_model else "weak"
            messages, base_rec, reverted, actual_handoff, _ = build_repair_prompt(
                task_prompt=request.task_prompt,
                history=history_dicts if is_first_escalation else prompt_history,
                next_round_idx=r_idx,
                is_first_escalation=is_first_escalation,
                handoff_policy=policy.handoff_policy.value,
            )

            # If Scheme B (`reset_clean_c0`) fired on escalation, reset prompt_history to clean C0
            if is_first_escalation and actual_handoff == "reset_clean_c0":
                prompt_history = [history_dicts[0]]
            elif is_first_escalation and actual_handoff == "rollback_c0_with_notice":
                # Keep C0 as the clean base for subsequent strong-model rounds too
                prompt_history = [history_dicts[0]]

            llm_res = self.provider.generate(
                model_name=decision.target_model,
                messages=messages,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                role_hint=chosen_role,
            )
            code = extract_python_code(llm_res.raw_response, entry_point=request.entry_point)
            ev = self.sandbox.evaluate(
                candidate_code=code,
                test_code=request.test_code,
                timeout=request.eval_timeout_sec,
                test_framework=request.test_framework,
            )
            diag = compute_ci_diagnostics(
                passed=ev.passed,
                status=ev.status,
                raw_error=ev.error,
                tests_run=ev.tests_run,
                num_failures=ev.num_failures,
                num_errors=ev.num_errors,
            )
            prog = compute_progress_features(
                prev_rec=history_dicts[-1],
                curr_diag=diag,
                curr_passed=ev.passed,
                curr_code=code,
                source_code=str(base_rec.get("extracted_code", "")),
            )

            r_dict: dict[str, Any] = {
                "round_idx": r_idx,
                "round_model_alias": decision.target_model,
                "model_name": decision.target_model,
                "model_role": chosen_role,
                "passed": int(ev.passed),
                "status": ev.status,
                "extracted_code": code,
                "code": code,
                "raw_error": ev.error,
                **diag,
                **prog,
            }
            r_rec = RoundRecord(
                round_idx=r_idx,
                model_role=chosen_role,  # type: ignore[arg-type]
                model_name=decision.target_model,
                action=decision.action.value,
                regret_prob=decision.regret_prob,
                passed=bool(ev.passed == 1),
                status=ev.status,
                code=code,
                raw_error=ev.error,
                diagnostics=CIDiagnostics(**diag),
                progress=ProgressFeatures(**prog),
                handoff_mode=actual_handoff,
                source_round_idx=int(base_rec.get("round_idx", 0)),
                reverted_to_best=bool(reverted),
                prompt_tokens=llm_res.prompt_tokens,
                completion_tokens=llm_res.completion_tokens,
                reasoning_tokens=llm_res.reasoning_tokens,
                total_tokens=llm_res.total_tokens,
                cost_usd=llm_res.cost_usd,
                latency_sec=llm_res.latency_sec,
                eval_sec=ev.eval_sec,
                timestamp=datetime.now(UTC).isoformat(),
            )

            rounds.append(r_rec)
            history_dicts.append(r_dict)
            prompt_history.append(r_dict)
            cumulative_usd += llm_res.cost_usd
            final_code = code

            _emit("round_completed", r_rec.model_dump())

            if ev.passed == 1:
                passed_final = True
                stopped_reason = StoppedReason.passed
                break

        resp = self._finalize_response(
            task_id=task_id,
            passed=passed_final,
            final_code=final_code,
            stopped_reason=stopped_reason,
            preset=policy.preset,
            model_pair=model_pair,
            weak_model=w_model,
            strong_model=s_model,
            handoff_diagnosis=handoff_diag,
            rounds=rounds,
        )
        _emit("completed", resp.model_dump())
        return resp

    def _finalize_response(
        self,
        task_id: str,
        passed: bool,
        final_code: str,
        stopped_reason: StoppedReason,
        preset: Any,
        model_pair: str,
        weak_model: str,
        strong_model: str,
        handoff_diagnosis: HandoffDiagnosis | None,
        rounds: list[RoundRecord],
    ) -> RepairResponse:
        c0_usd = rounds[0].cost_usd if rounds else 0.0
        repair_usd = sum(r.cost_usd for r in rounds[1:])
        weak_usd = sum(r.cost_usd for r in rounds if r.model_role == "weak")
        strong_usd = sum(r.cost_usd for r in rounds if r.model_role == "strong")
        total_usd = weak_usd + strong_usd
        est_fs_usd = _estimate_full_strong_usd(rounds, strong_model, self.model_registry)
        saving_usd = max(0.0, est_fs_usd - total_usd)
        saving_pct = round(100.0 * saving_usd / est_fs_usd, 2) if est_fs_usd > 1e-12 else 0.0

        cost_report = CostReport(
            total_usd=round(total_usd, 8),
            c0_usd=round(c0_usd, 8),
            repair_usd=round(repair_usd, 8),
            weak_usd=round(weak_usd, 8),
            strong_usd=round(strong_usd, 8),
            estimated_full_strong_usd=round(est_fs_usd, 8),
            estimated_saving_usd=round(saving_usd, 8),
            estimated_saving_pct=saving_pct,
            total_tokens=sum(r.total_tokens for r in rounds),
            prompt_tokens=sum(r.prompt_tokens for r in rounds),
            completion_tokens=sum(r.completion_tokens for r in rounds),
            weak_calls=sum(1 for r in rounds if r.model_role == "weak" and r.action != "initial_code_takeover"),
            strong_calls=sum(1 for r in rounds if r.model_role == "strong"),
            total_latency_sec=round(sum(r.latency_sec + r.eval_sec for r in rounds), 4),
        )

        return RepairResponse(
            task_id=task_id,
            passed=passed,
            final_code=final_code,
            stopped_reason=stopped_reason,
            preset=preset,
            model_pair=model_pair,
            weak_model=weak_model,
            strong_model=strong_model,
            handoff_diagnosis=handoff_diagnosis,
            cost_report=cost_report,
            rounds=rounds,
        )
