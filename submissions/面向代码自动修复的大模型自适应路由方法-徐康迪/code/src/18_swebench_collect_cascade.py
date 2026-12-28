# ruff: noqa: N999
"""Stage 18: SWE-bench Multi-File Trajectory Collector, Live Clean-Handoff Cascade, & Blind Official Evaluator.

Modes:
  --mode localize       Run leak-free hybrid localization + standalone bug reproduction + baseline P2P snapshot.
  --mode c0             Generate & evaluate Round 0 (C0) multi-file patches on leak-free internal CI.
  --mode collect        Collect multi-round repair trajectories (r=1..T_max) for:
                          * `--track weak_continue`    : Qwen iterative repair starting from Qwen C0
                          * `--track strong_from_base` : DeepSeek clean-base counterfactual trajectory (r=1..T_max)
  --mode live-cascade   Execute end-to-end live Regret-Gated Cascade with Git Clean-Handoff Rollback
                        (`rollback_base_with_notice` vs `keep_weak`).
  --mode eval-official  Post-hoc blind evaluation of all collected candidate patches against official
                        SWE-bench hidden `test_patch` (`FAIL_TO_PASS` & `PASS_TO_PASS`), cached by diff SHA-256.
  --mode all-smoke      Convenience sequential runner: localize -> c0 -> collect(weak & strong) ->
                        live-cascade -> eval-official with hard `--max-spend-usd` cap.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("HF_HOME", str(PROJECT_ROOT / ".cache_d" / "hf"))
os.environ.setdefault("TMP", str(PROJECT_ROOT / ".cache_d" / "tmp"))
os.environ.setdefault("TEMP", str(PROJECT_ROOT / ".cache_d" / "tmp"))

from acr_service.core.router import L2LRRouterArtifact
from src.swebench_acr.features import (
     build_c0_repo_messages,
    build_multifile_repair_messages,
    build_round_diagnostics_and_features,
    extract_feature_vector,
    extract_repo_feature_map,
    has_repo_strict_progress,
    select_best_prior_repo_attempt,
)
from src.swebench_acr.harness import (
    apply_unified_diff,
    ensure_worktree_at_commit,
    evaluate_internal_ci,
    evaluate_official_harness,
    reset_worktree,
)
from src.swebench_acr.localization import (
    build_verbatim_file_context,
    localize_and_build_repro,
)
from src.swebench_acr.patcher import PatchApplyResult, apply_llm_patch_to_worktree
from src.utils import (
    append_jsonl_record,
    call_chat_completion,
    create_openai_client,
    load_jsonl,
    load_model_config,
)

MODEL_PRICING_USD_PER_1M: dict[str, dict[str, float]] = {
    "qwen": {"input": 0.30, "output": 1.50},
    "deepseek": {"input": 1.32, "output": 3.96},
}

DEFAULT_ROUTER_ARTIFACT = (
    PROJECT_ROOT / "acr_service" / "artifacts" / "qwen3-coder-flash__deepseek-v4-pro.json"
)


class BudgetedLLMCaller:
    """Thread-safe OpenAI-compatible caller with real-time USD cost ledger and hard budget cap."""

    def __init__(self, max_spend_usd: float = 1.50, temperature: float = 0.0) -> None:
        self.max_spend_usd = max_spend_usd
        self.temperature = temperature
        self.spent_usd = 0.0
        self.calls_by_alias: dict[str, int] = {}
        self._configs: dict[str, Any] = {}
        self._clients: dict[str, Any] = {}

    def _get_client(self, alias: str) -> tuple[Any, Any]:
        key = alias.strip().lower()
        if key not in self._clients:
            cfg = load_model_config(key)
            self._configs[key] = cfg
            self._clients[key] = create_openai_client(cfg, timeout=150.0)
        return self._configs[key], self._clients[key]

    def compute_cost(self, alias: str, prompt_tokens: int, completion_tokens: int) -> float:
        key = "deepseek" if "deepseek" in alias.lower() else "qwen"
        rates = MODEL_PRICING_USD_PER_1M[key]
        return (prompt_tokens * rates["input"] + completion_tokens * rates["output"]) / 1e6

    def __call__(
        self,
        alias: str,
        messages: list[dict[str, str]],
        max_tokens: int = 6144,
    ) -> dict[str, Any]:
        if self.spent_usd >= self.max_spend_usd:
            raise RuntimeError(
                f"Budget guardrail triggered: cumulative spend ${self.spent_usd:.4f} >= cap ${self.max_spend_usd:.2f}"
            )
        cfg, client = self._get_client(alias)
        res = call_chat_completion(
            client=client,
            model_name=cfg.model_name,
            messages=messages,
            temperature=self.temperature,
            max_tokens=max_tokens,
            thinking=cfg.thinking or "disabled",
        )
        cost = self.compute_cost(alias, res.prompt_tokens, res.completion_tokens)
        self.spent_usd += cost
        self.calls_by_alias[alias] = self.calls_by_alias.get(alias, 0) + 1
        return {
            "raw_response": res.raw_response,
            "prompt_tokens": res.prompt_tokens,
            "completion_tokens": res.completion_tokens,
            "total_tokens": res.total_tokens,
            "reasoning_tokens": res.reasoning_tokens,
            "latency_sec": res.latency_sec,
            "cost_usd": round(cost, 8),
            "model_name": cfg.model_name,
        }


def diff_sha256(diff_text: str) -> str:
    norm = (diff_text or "").replace("\r\n", "\n").strip()
    if not norm:
        return "EMPTY_DIFF"
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:24]


def _predict_router_regret_prob(
    artifact: L2LRRouterArtifact,
    state_rec: dict[str, Any],
    decision_round_idx: int,
    map_repo_frame: bool = True,
) -> tuple[float, dict[str, float]]:
    """Compute router `regret_prob` for either Legacy-17D (with repo frame adaptation) or Repo-23D artifact."""
    fmap = extract_repo_feature_map(state_rec, decision_round_idx)
    if map_repo_frame and "has_task_func_frame" in artifact.feature_names:
        # Map single-function `has_task_func_frame` to repo-level localized frame signal:
        # 1.0 when patch applied cleanly and traceback touches localized/modified repo frames
        in_repo_signal = int(
            int(state_rec.get("patch_apply_failed", 0)) == 0
            and (
                float(state_rec.get("patch_traceback_overlap", 0.0)) > 0.0
                or int(state_rec.get("traceback_depth", 0)) > 0
            )
        )
        fmap["has_task_func_frame"] = float(in_repo_signal)

    vec = extract_feature_vector_from_map(fmap, artifact.feature_names)
    prob = artifact.predict_proba_vector(vec)
    return prob, fmap


def extract_feature_vector_from_map(fmap: dict[str, float], feature_names: list[str]):
    import numpy as np

    return np.array([float(fmap.get(name, 0.0)) for name in feature_names], dtype=float)


def _evaluate_candidate_response(
    task_row: dict[str, Any],
    loc_rec: dict[str, Any],
    base_diff_to_preload: str,
    raw_llm_response: str,
    prev_rec: dict[str, Any] | None,
    round_idx: int,
    model_alias: str,
    model_role: str,
    action: str,
    handoff_mode: str,
    source_round_idx: int,
    reverted_to_best: bool,
    regret_prob: float,
    llm_meta: dict[str, Any],
    worker_tag: str = "run0",
) -> dict[str, Any]:
    """Reset worktree, preload base diff (if continuing), apply LLM edits, run internal CI, and reset."""
    repo = str(task_row["repo"])
    base_commit = str(task_row["base_commit"])
    wt_dir = ensure_worktree_at_commit(repo, base_commit, worker_tag=worker_tag)
    try:
        if base_diff_to_preload.strip():
            ok_pre, err_pre = apply_unified_diff(wt_dir, base_diff_to_preload)
            if not ok_pre:
                reset_worktree(wt_dir, base_commit)

        patch_res: PatchApplyResult = apply_llm_patch_to_worktree(raw_llm_response, wt_dir)
        ci_res = evaluate_internal_ci(
            repo=repo,
            wt_dir=wt_dir,
            repro_code=str(loc_rec.get("repro_code", "")),
            repro_valid=bool(loc_rec.get("repro_valid", False)),
            existing_test_files=list(loc_rec.get("existing_test_files", [])),
            baseline_passed_test_ids=set(loc_rec.get("baseline_passed_test_ids", [])),
            patch_apply_failed=patch_res.patch_apply_failed,
            syntax_error=patch_res.syntax_error,
            patch_error_message=patch_res.error_message,
        )
        patch_meta = patch_res.to_meta_dict()
        diag_prog = build_round_diagnostics_and_features(
            prev_rec=prev_rec,
            internal_passed=ci_res.internal_passed,
            status=ci_res.status,
            raw_error=ci_res.raw_error,
            tests_run=ci_res.total_tests_run,
            failed_tests_count=ci_res.total_failures,
            repro_passed=ci_res.repro_passed,
            p2p_regression_count=ci_res.p2p_regression_count,
            patch_meta=patch_meta,
            git_diff=patch_res.git_diff,
        )
        return {
            "instance_id": str(task_row["instance_id"]),
            "task_id": str(task_row["instance_id"]),
            "repo": repo,
            "round_idx": int(round_idx),
            "model_alias": model_alias,
            "model_name": llm_meta.get("model_name", model_alias),
            "model_role": model_role,
            "action": action,
            "handoff_mode": handoff_mode,
            "source_round_idx": int(source_round_idx),
            "reverted_to_best": bool(reverted_to_best),
            "regret_prob": round(float(regret_prob), 6),
            "passed": int(ci_res.internal_passed),
            "internal_passed": int(ci_res.internal_passed),
            "status": ci_res.status,
            "git_diff": patch_res.git_diff,
            "diff_hash": diff_sha256(patch_res.git_diff),
            "raw_response": raw_llm_response,
            "raw_error": ci_res.raw_error,
            "existing_tests_run": ci_res.existing_tests_run,
            "existing_tests_failed": ci_res.existing_tests_failed,
            "eval_sec": ci_res.eval_sec,
            "prompt_tokens": int(llm_meta.get("prompt_tokens", 0)),
            "completion_tokens": int(llm_meta.get("completion_tokens", 0)),
            "reasoning_tokens": int(llm_meta.get("reasoning_tokens", 0)),
            "total_tokens": int(llm_meta.get("total_tokens", 0)),
            "cost_usd": float(llm_meta.get("cost_usd", 0.0)),
            "latency_sec": float(llm_meta.get("latency_sec", 0.0)),
            "timestamp": datetime.now(UTC).isoformat(),
            **diag_prog,
        }
    finally:
        reset_worktree(wt_dir, base_commit)


def _render_workspace_context_with_diff(
    task_row: dict[str, Any],
    loc_rec: dict[str, Any],
    active_git_diff: str,
    worker_tag: str = "ctx0",
) -> str:
    """Render verbatim file excerpts reflecting `active_git_diff` (or clean `base_commit` if empty)."""
    repo = str(task_row["repo"])
    base_commit = str(task_row["base_commit"])
    wt_dir = ensure_worktree_at_commit(repo, base_commit, worker_tag=worker_tag)
    try:
        if active_git_diff.strip():
            apply_unified_diff(wt_dir, active_git_diff)
        return build_verbatim_file_context(
            wt_dir=wt_dir,
            selected_files=list(loc_rec.get("selected_source_files", [])),
            target_symbols=list(loc_rec.get("target_symbols", [])),
            problem_statement=str(task_row["problem_statement"]),
        )
    finally:
        reset_worktree(wt_dir, base_commit)


# ---------------------------------------------------------------------------
# Pipeline Stage Runners
# ---------------------------------------------------------------------------


def run_localize_stage(
    tasks: list[dict[str, Any]],
    out_dir: Path,
    caller: BudgetedLLMCaller,
    weak_alias: str = "qwen",
) -> dict[str, dict[str, Any]]:
    loc_path = out_dir / "localization.jsonl"
    existing = {str(r["instance_id"]): r for r in (load_jsonl(loc_path) if loc_path.exists() else [])}

    for idx, task in enumerate(tasks, start=1):
        iid = str(task["instance_id"])
        if iid in existing:
            continue
        print(f"[Localize {idx}/{len(tasks)}] {iid} ({task['repo']})...")
        bundle = localize_and_build_repro(
            task_row=task,
            llm_caller=caller,
            weak_model_alias=weak_alias,
            worker_tag="run0",
        )
        rec = bundle.to_dict()
        append_jsonl_record(loc_path, rec)
        existing[iid] = rec
        print(
            f"  -> files={rec['selected_source_files']}, repro_valid={rec['repro_valid']}, "
            f"baseline_p2p={len(rec['baseline_passed_test_ids'])}, cost=${rec['cost_usd']:.4f} "
            f"(cum=${caller.spent_usd:.4f})"
        )
    return existing


def run_c0_stage(
    tasks: list[dict[str, Any]],
    loc_by_id: dict[str, dict[str, Any]],
    out_dir: Path,
    caller: BudgetedLLMCaller,
    c0_alias: str = "qwen",
) -> dict[str, dict[str, Any]]:
    c0_path = out_dir / f"c0_{c0_alias}.jsonl"
    existing = {str(r["instance_id"]): r for r in (load_jsonl(c0_path) if c0_path.exists() else [])}
    role = "strong" if "deepseek" in c0_alias.lower() else "weak"

    for idx, task in enumerate(tasks, start=1):
        iid = str(task["instance_id"])
        if iid in existing:
            continue
        loc_rec = loc_by_id[iid]
        print(f"[C0-{c0_alias} {idx}/{len(tasks)}] {iid}...")
        clean_ctx = _render_workspace_context_with_diff(task, loc_rec, active_git_diff="", worker_tag="run0")
        msgs = build_c0_repo_messages(
            repo=str(task["repo"]),
            problem_statement=str(task["problem_statement"]),
            verbatim_files_context=clean_ctx,
            repro_initial_output=str(loc_rec.get("repro_initial_output", "")),
        )
        llm_res = caller(c0_alias, msgs, max_tokens=6144)
        rec = _evaluate_candidate_response(
            task_row=task,
            loc_rec=loc_rec,
            base_diff_to_preload="",
            raw_llm_response=llm_res["raw_response"],
            prev_rec=None,
            round_idx=0,
            model_alias=c0_alias,
            model_role=role,
            action=f"{role}_c0_generate",
            handoff_mode="none",
            source_round_idx=0,
            reverted_to_best=False,
            regret_prob=0.0,
            llm_meta=llm_res,
            worker_tag="run0",
        )
        append_jsonl_record(c0_path, rec)
        existing[iid] = rec
        print(
            f"  -> status={rec['status']}, internal_pass={rec['internal_passed']}, "
            f"files={rec['modified_files']}, repro={rec['repro_passed']}, reg={rec['p2p_regression_count']}, "
            f"cost=${rec['cost_usd']:.4f} (cum=${caller.spent_usd:.4f})"
        )
    return existing


def _group_rounds_by_task(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for r in records:
        iid = str(r["instance_id"])
        grouped.setdefault(iid, []).append(r)
    for iid in grouped:
        dedup = {int(x["round_idx"]): x for x in grouped[iid]}
        grouped[iid] = [dedup[k] for k in sorted(dedup.keys())]
    return grouped


def run_collect_track(
    tasks: list[dict[str, Any]],
    loc_by_id: dict[str, dict[str, Any]],
    c0_by_id: dict[str, dict[str, Any]],
    out_dir: Path,
    caller: BudgetedLLMCaller,
    track: str,
    max_rounds: int = 4,
) -> dict[str, list[dict[str, Any]]]:
    """Collect `weak_continue` (Qwen R1..4 from Qwen C0) or `strong_from_base` (DeepSeek R1..4 from base_commit)."""
    if track not in {"weak_continue", "strong_from_base"}:
        raise ValueError(f"Unsupported track: {track}")

    traj_path = out_dir / f"traj_{track}.jsonl"
    by_task = _group_rounds_by_task(load_jsonl(traj_path) if traj_path.exists() else [])
    model_alias = "qwen" if track == "weak_continue" else "deepseek"
    model_role = "weak" if track == "weak_continue" else "strong"

    for idx, task in enumerate(tasks, start=1):
        iid = str(task["instance_id"])
        c0_rec = c0_by_id[iid]
        if int(c0_rec["internal_passed"]) == 1:
            continue  # C0 already passed internal CI; 0 repair rounds needed

        loc_rec = loc_by_id[iid]
        done_rounds = by_task.get(iid, [])
        if done_rounds and (
            int(done_rounds[-1]["internal_passed"]) == 1 or int(done_rounds[-1]["round_idx"]) >= max_rounds
        ):
            continue

        start_r = int(done_rounds[-1]["round_idx"]) + 1 if done_rounds else 1
        print(f"[Collect:{track} {idx}/{len(tasks)}] {iid} starting at R{start_r}...")

        for r_idx in range(start_r, max_rounds + 1):
            if track == "weak_continue":
                history = [c0_rec, *done_rounds]
                base_rec, reverted = select_best_prior_repo_attempt(history)
                active_diff = (
                    str(base_rec.get("git_diff", ""))
                    if int(base_rec.get("patch_apply_failed", 0)) == 0 and int(base_rec.get("syntax_error", 0)) == 0
                    else ""
                )
                ctx = _render_workspace_context_with_diff(task, loc_rec, active_diff, worker_tag="run0")
                msgs = build_multifile_repair_messages(
                    repo=str(task["repo"]),
                    problem_statement=str(task["problem_statement"]),
                    current_verbatim_context=ctx,
                    base_git_diff=active_diff,
                    ci_feedback_rec=base_rec,
                    history=history,
                    next_round_idx=r_idx,
                    handoff_mode="none",
                    repro_initial_output=str(loc_rec.get("repro_initial_output", "")),
                )
                prev_for_prog = history[-1]
                src_r = int(base_rec["round_idx"])
            else:
                # Counterfactual clean-base strong trajectory: R1 starts cleanly from base_commit!
                if r_idx == 1:
                    active_diff = ""
                    ctx = _render_workspace_context_with_diff(task, loc_rec, "", worker_tag="run0")
                    msgs = build_c0_repo_messages(
                        repo=str(task["repo"]),
                        problem_statement=str(task["problem_statement"]),
                        verbatim_files_context=ctx,
                        repro_initial_output=str(loc_rec.get("repro_initial_output", "")),
                    )
                    prev_for_prog = c0_rec
                    reverted = True
                    src_r = 0
                else:
                    history = done_rounds
                    base_rec, reverted = select_best_prior_repo_attempt(history)
                    active_diff = (
                        str(base_rec.get("git_diff", ""))
                        if int(base_rec.get("patch_apply_failed", 0)) == 0
                        and int(base_rec.get("syntax_error", 0)) == 0
                        else ""
                    )
                    ctx = _render_workspace_context_with_diff(task, loc_rec, active_diff, worker_tag="run0")
                    msgs = build_multifile_repair_messages(
                        repo=str(task["repo"]),
                        problem_statement=str(task["problem_statement"]),
                        current_verbatim_context=ctx,
                        base_git_diff=active_diff,
                        ci_feedback_rec=base_rec,
                        history=history,
                        next_round_idx=r_idx,
                        handoff_mode="none",
                        repro_initial_output=str(loc_rec.get("repro_initial_output", "")),
                    )
                    prev_for_prog = history[-1]
                    src_r = int(base_rec["round_idx"])

            llm_res = caller(model_alias, msgs, max_tokens=6144)
            rec = _evaluate_candidate_response(
                task_row=task,
                loc_rec=loc_rec,
                base_diff_to_preload=active_diff,
                raw_llm_response=llm_res["raw_response"],
                prev_rec=prev_for_prog,
                round_idx=r_idx,
                model_alias=model_alias,
                model_role=model_role,
                action=f"{track}_r{r_idx}",
                handoff_mode="reset_clean_base" if (track == "strong_from_base" and r_idx == 1) else "none",
                source_round_idx=src_r,
                reverted_to_best=reverted,
                regret_prob=0.0,
                llm_meta=llm_res,
                worker_tag="run0",
            )
            append_jsonl_record(traj_path, rec)
            done_rounds.append(rec)
            by_task[iid] = done_rounds
            print(
                f"  [R{r_idx} {model_alias}] status={rec['status']}, internal_pass={rec['internal_passed']}, "
                f"files={rec['modified_files']}, repro={rec['repro_passed']}, reg={rec['p2p_regression_count']}, "
                f"cost=${rec['cost_usd']:.4f} (cum=${caller.spent_usd:.4f})"
            )
            if int(rec["internal_passed"]) == 1:
                break

    return by_task


def run_live_cascade(
    tasks: list[dict[str, Any]],
    loc_by_id: dict[str, dict[str, Any]],
    c0_by_id: dict[str, dict[str, Any]],
    weak_traj_by_id: dict[str, list[dict[str, Any]]],
    out_dir: Path,
    caller: BudgetedLLMCaller,
    router_artifact_path: Path = DEFAULT_ROUTER_ARTIFACT,
    handoff_policy: str = "rollback_base_with_notice",
    tag: str = "live_cascade_clean_handoff",
    cold_start_disable_stop: bool = False,
    max_rounds: int = 4,
) -> dict[str, list[dict[str, Any]]]:
    """Execute live Regret-Gated Cascade reusing identical deterministic Qwen prefix rounds (`C0` + `R1` probe)."""
    import json

    art_data = json.loads(router_artifact_path.read_text(encoding="utf-8"))
    artifact = L2LRRouterArtifact.from_dict(art_data, path=router_artifact_path)
    tau_esc = float(artifact.tau_escalate)
    tau_stop = 0.0 if cold_start_disable_stop else float(artifact.tau_stop)
    probe_rounds = int(artifact.probe_rounds)

    live_path = out_dir / f"traj_{tag}.jsonl"
    by_task = _group_rounds_by_task(load_jsonl(live_path) if live_path.exists() else [])

    for idx, task in enumerate(tasks, start=1):
        iid = str(task["instance_id"])
        c0_rec = c0_by_id[iid]
        if int(c0_rec["internal_passed"]) == 1:
            continue

        if iid in by_task:
            last_r = by_task[iid][-1]
            if (
                int(last_r["internal_passed"]) == 1
                or last_r["action"] == "early_stop_dualfail"
                or int(last_r["round_idx"]) >= max_rounds
            ):
                continue

        loc_rec = loc_by_id[iid]
        history: list[dict[str, Any]] = [c0_rec]
        prompt_history: list[dict[str, Any]] = [c0_rec]
        done_rounds: list[dict[str, Any]] = []
        escalated = False

        print(f"[LiveCascade:{tag} {idx}/{len(tasks)}] {iid} (policy={handoff_policy})...")
        for r_idx in range(1, max_rounds + 1):
            prob, _ = _predict_router_regret_prob(artifact, history[-1], decision_round_idx=r_idx)

            if escalated:
                action = "strong_continue"
                target_alias = "deepseek"
                role = "strong"
            elif r_idx <= probe_rounds:
                action = "weak_probe"
                target_alias = "qwen"
                role = "weak"
            elif prob >= tau_esc:
                action = "escalate_strong"
                target_alias = "deepseek"
                role = "strong"
            elif tau_stop > 0.0 and prob < tau_stop:
                action = "early_stop_dualfail"
                target_alias = "none"
                role = "none"
            else:
                action = "weak_continue"
                target_alias = "qwen"
                role = "weak"

            if action == "early_stop_dualfail":
                best_prev, _ = select_best_prior_repo_attempt(history)
                stop_rec = {
                    **history[-1],
                    "round_idx": r_idx,
                    "model_alias": "early_stop",
                    "model_name": "early_stop",
                    "model_role": "none",
                    "action": "early_stop_dualfail",
                    "handoff_mode": "none",
                    "regret_prob": round(prob, 6),
                    "passed": 0,
                    "internal_passed": 0,
                    "status": "early_stop_dualfail",
                    "git_diff": str(best_prev.get("git_diff", "")),
                    "diff_hash": diff_sha256(str(best_prev.get("git_diff", ""))),
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "reasoning_tokens": 0,
                    "total_tokens": 0,
                    "cost_usd": 0.0,
                    "latency_sec": 0.0,
                    "eval_sec": 0.0,
                    "timestamp": datetime.now(UTC).isoformat(),
                }
                append_jsonl_record(live_path, stop_rec)
                done_rounds.append(stop_rec)
                print(f"  [R{r_idx}] EARLY STOP (p_regret={prob:.4f} < tau_stop={tau_stop:.4f})")
                break

            # Reuse deterministic weak trajectory prefix when still un-escalated (`temperature=0.0` parity)
            weak_existing = {int(x["round_idx"]): x for x in weak_traj_by_id.get(iid, [])}
            if (not escalated) and role == "weak" and r_idx in weak_existing:
                reused = dict(weak_existing[r_idx])
                reused["action"] = action
                reused["regret_prob"] = round(prob, 6)
                append_jsonl_record(live_path, reused)
                done_rounds.append(reused)
                history.append(reused)
                prompt_history.append(reused)
                print(
                    f"  [R{r_idx} qwen (reused prefix)] action={action}, p_regret={prob:.4f}, "
                    f"internal_pass={reused['internal_passed']}"
                )
                if int(reused["internal_passed"]) == 1:
                    break
                continue

            is_first_esc = action == "escalate_strong"
            if is_first_esc:
                escalated = True
                strict_prog = has_repo_strict_progress(c0_rec, history[-1])
                if strict_prog or handoff_policy == "keep_weak":
                    handoff_mode = "keep_weak"
                    base_rec, reverted = select_best_prior_repo_attempt(history)
                    active_diff = (
                        str(base_rec.get("git_diff", ""))
                        if int(base_rec.get("patch_apply_failed", 0)) == 0
                        and int(base_rec.get("syntax_error", 0)) == 0
                        else ""
                    )
                    ctx = _render_workspace_context_with_diff(task, loc_rec, active_diff, worker_tag="run0")
                    msgs = build_multifile_repair_messages(
                        repo=str(task["repo"]),
                        problem_statement=str(task["problem_statement"]),
                        current_verbatim_context=ctx,
                        base_git_diff=active_diff,
                        ci_feedback_rec=base_rec,
                        history=history,
                        next_round_idx=r_idx,
                        handoff_mode="keep_weak",
                        repro_initial_output=str(loc_rec.get("repro_initial_output", "")),
                    )
                    src_r = int(base_rec["round_idx"])
                else:
                    # Git Clean-Handoff Rollback: git reset --hard back to clean base_commit!
                    handoff_mode = handoff_policy  # `rollback_base_with_notice` or `reset_clean_base`
                    active_diff = ""
                    reverted = True
                    src_r = 0
                    ctx = _render_workspace_context_with_diff(task, loc_rec, "", worker_tag="run0")
                    msgs = build_multifile_repair_messages(
                        repo=str(task["repo"]),
                        problem_statement=str(task["problem_statement"]),
                        current_verbatim_context=ctx,
                        base_git_diff="",
                        ci_feedback_rec=c0_rec,
                        history=history,
                        next_round_idx=r_idx,
                        handoff_mode=handoff_mode,
                        repro_initial_output=str(loc_rec.get("repro_initial_output", "")),
                    )
                    prompt_history = []
            else:
                handoff_mode = "none"
                eff_hist = prompt_history if prompt_history else [history[-1]]
                base_rec, reverted = select_best_prior_repo_attempt(eff_hist)
                active_diff = (
                    str(base_rec.get("git_diff", ""))
                    if int(base_rec.get("patch_apply_failed", 0)) == 0 and int(base_rec.get("syntax_error", 0)) == 0
                    else ""
                )
                ctx = _render_workspace_context_with_diff(task, loc_rec, active_diff, worker_tag="run0")
                msgs = build_multifile_repair_messages(
                    repo=str(task["repo"]),
                    problem_statement=str(task["problem_statement"]),
                    current_verbatim_context=ctx,
                    base_git_diff=active_diff,
                    ci_feedback_rec=base_rec,
                    history=eff_hist,
                    next_round_idx=r_idx,
                    handoff_mode="none",
                    repro_initial_output=str(loc_rec.get("repro_initial_output", "")),
                )
                src_r = int(base_rec["round_idx"])

            llm_res = caller(target_alias, msgs, max_tokens=6144)
            rec = _evaluate_candidate_response(
                task_row=task,
                loc_rec=loc_rec,
                base_diff_to_preload=active_diff,
                raw_llm_response=llm_res["raw_response"],
                prev_rec=history[-1],
                round_idx=r_idx,
                model_alias=target_alias,
                model_role=role,
                action=action,
                handoff_mode=handoff_mode,
                source_round_idx=src_r,
                reverted_to_best=reverted,
                regret_prob=prob,
                llm_meta=llm_res,
                worker_tag="run0",
            )
            append_jsonl_record(live_path, rec)
            done_rounds.append(rec)
            history.append(rec)
            prompt_history.append(rec)
            print(
                f"  [R{r_idx} {target_alias}] action={action}, handoff={handoff_mode}, p={prob:.4f}, "
                f"internal_pass={rec['internal_passed']}, files={rec['modified_files']}, "
                f"cost=${rec['cost_usd']:.4f} (cum=${caller.spent_usd:.4f})"
            )
            if int(rec["internal_passed"]) == 1:
                break

        by_task[iid] = done_rounds
    return by_task


def run_official_blind_eval(tasks: list[dict[str, Any]], out_dir: Path, timeout: float = 120.0) -> dict[str, dict[str, Any]]:
    """Post-hoc blind evaluation of all unique candidate git_diffs against official hidden `test_patch`."""
    cache_path = out_dir / "official_eval_cache.jsonl"
    cache: dict[str, dict[str, Any]] = {}
    if cache_path.exists():
        for rec in load_jsonl(cache_path):
            cache[f"{rec['instance_id']}::{rec['diff_hash']}"] = rec

    task_by_id = {str(t["instance_id"]): t for t in tasks}
    jsonl_files = sorted(out_dir.glob("c0_*.jsonl")) + sorted(out_dir.glob("traj_*.jsonl"))

    unique_candidates: list[tuple[str, str, str]] = []
    seen_keys: set[str] = set()
    for jf in jsonl_files:
        for rec in load_jsonl(jf):
            iid = str(rec["instance_id"])
            if iid not in task_by_id:
                continue
            gdiff = str(rec.get("git_diff", ""))
            dhash = diff_sha256(gdiff)
            key = f"{iid}::{dhash}"
            if key not in seen_keys:
                seen_keys.add(key)
                unique_candidates.append((iid, dhash, gdiff))

    print(f"[OfficialEval] Unique (task, diff) pairs={len(unique_candidates)}, already cached={len(cache)}")
    for idx, (iid, dhash, gdiff) in enumerate(unique_candidates, start=1):
        key = f"{iid}::{dhash}"
        if key in cache:
            continue
        if dhash == "EMPTY_DIFF" or not gdiff.strip():
            res_dict = {
                "instance_id": iid,
                "diff_hash": dhash,
                "resolved": False,
                "patch_applied": False,
                "f2p_passed": 0,
                "f2p_total": 1,
                "p2p_passed": 0,
                "p2p_total": 0,
                "timed_out": False,
                "eval_sec": 0.0,
                "error_summary": "Empty candidate diff.",
            }
        else:
            print(f"  [{idx}/{len(unique_candidates)}] Official blind eval: {iid} ({dhash[:10]})...")
            ev = evaluate_official_harness(
                task_row=task_by_id[iid],
                model_patch=gdiff,
                worker_tag="eval0",
                timeout=timeout,
            )
            res_dict = {"diff_hash": dhash, **ev.to_dict()}
            print(
                f"     -> resolved={ev.resolved} (F2P={ev.f2p_passed}/{ev.f2p_total}, "
                f"P2P={ev.p2p_passed}/{ev.p2p_total}, {ev.eval_sec:.1f}s)"
            )
        append_jsonl_record(cache_path, res_dict)
        cache[key] = res_dict
    return cache


def main() -> None:
    parser = argparse.ArgumentParser(description="SWE-bench Multi-File Trajectory & Live Cascade Runner.")
    parser.add_argument(
        "--mode",
        choices=["localize", "c0", "collect", "live-cascade", "eval-official", "all-smoke"],
        required=True,
    )
    parser.add_argument(
        "--tasks-file",
        type=Path,
        default=PROJECT_ROOT / "data" / "swebench" / "smoke10.jsonl",
    )
    parser.add_argument("--split-name", type=str, default="smoke10")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--track", choices=["weak_continue", "strong_from_base"], default="weak_continue")
    parser.add_argument("--c0-model", type=str, default="qwen")
    parser.add_argument("--router-artifact", type=Path, default=DEFAULT_ROUTER_ARTIFACT)
    parser.add_argument(
        "--handoff-policy",
        choices=["rollback_base_with_notice", "reset_clean_base", "keep_weak"],
        default="rollback_base_with_notice",
    )
    parser.add_argument("--cascade-tag", type=str, default="live_cascade_clean_handoff")
    parser.add_argument("--cold-start-disable-stop", action="store_true")
    parser.add_argument("--max-rounds", type=int, default=4)
    parser.add_argument("--max-spend-usd", type=float, default=1.50)
    args = parser.parse_args()

    tasks = load_jsonl(args.tasks_file)
    if args.limit and args.limit > 0:
        tasks = tasks[: args.limit]
    out_dir = PROJECT_ROOT / "data" / "swebench" / "trajectories" / args.split_name
    out_dir.mkdir(parents=True, exist_ok=True)

    caller = BudgetedLLMCaller(max_spend_usd=args.max_spend_usd, temperature=0.0)

    if args.mode == "localize":
        run_localize_stage(tasks, out_dir, caller)
    elif args.mode == "c0":
        loc = run_localize_stage(tasks, out_dir, caller)
        run_c0_stage(tasks, loc, out_dir, caller, c0_alias=args.c0_model)
    elif args.mode == "collect":
        loc = run_localize_stage(tasks, out_dir, caller)
        c0 = run_c0_stage(tasks, loc, out_dir, caller, c0_alias="qwen")
        run_collect_track(tasks, loc, c0, out_dir, caller, track=args.track, max_rounds=args.max_rounds)
    elif args.mode == "live-cascade":
        loc = run_localize_stage(tasks, out_dir, caller)
        c0 = run_c0_stage(tasks, loc, out_dir, caller, c0_alias="qwen")
        weak_p = out_dir / "traj_weak_continue.jsonl"
        weak_by_id = _group_rounds_by_task(load_jsonl(weak_p) if weak_p.exists() else [])
        run_live_cascade(
            tasks=tasks,
            loc_by_id=loc,
            c0_by_id=c0,
            weak_traj_by_id=weak_by_id,
            out_dir=out_dir,
            caller=caller,
            router_artifact_path=args.router_artifact,
            handoff_policy=args.handoff_policy,
            tag=args.cascade_tag,
            cold_start_disable_stop=args.cold_start_disable_stop,
            max_rounds=args.max_rounds,
        )
    elif args.mode == "eval-official":
        run_official_blind_eval(tasks, out_dir)
    elif args.mode == "all-smoke":
        loc = run_localize_stage(tasks, out_dir, caller)
        c0 = run_c0_stage(tasks, loc, out_dir, caller, c0_alias="qwen")
        weak_by_id = run_collect_track(
            tasks, loc, c0, out_dir, caller, track="weak_continue", max_rounds=args.max_rounds
        )
        run_collect_track(
            tasks, loc, c0, out_dir, caller, track="strong_from_base", max_rounds=args.max_rounds
        )
        run_live_cascade(
            tasks=tasks,
            loc_by_id=loc,
            c0_by_id=c0,
            weak_traj_by_id=weak_by_id,
            out_dir=out_dir,
            caller=caller,
            router_artifact_path=args.router_artifact,
            handoff_policy="rollback_base_with_notice",
            tag="live_cascade_clean_handoff",
            cold_start_disable_stop=args.cold_start_disable_stop,
            max_rounds=args.max_rounds,
        )
        run_official_blind_eval(tasks, out_dir)

    print(
        f"\n[Done] Mode={args.mode} | API Spend=${caller.spent_usd:.4f} / ${args.max_spend_usd:.2f} | "
        f"Calls={caller.calls_by_alias}"
    )


if __name__ == "__main__":
    main()
