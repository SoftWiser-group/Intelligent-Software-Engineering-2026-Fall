"""Bit-level Holdout-200 offline replay parity tests against Stages 11/12/13.

Verifies strictly read-only against `data/multiround/qwen_c0_holdout200/` and
`results/multiround/qwen_c0_e2e/weak_start_best_router_artifact.json`:
  1. 17-dim zero-token feature extraction matches Stage 12 (`build_step_feature_matrix`) < 1e-6.
  2. CI diagnostics & progress features match Stage 11 (`trajectories_qwen.jsonl`) 100%.
  3. L2-LR regret probabilities match Stage 11 (`predict_router_proba`) < 1e-6 on all 319 steps
     and on the live-routed Clean-Handoff Holdout-200 log.
  4. Full 200-task Regret-Gated Cascade replay reproduces exact routing actions, escalation
     decisions, early-stop decisions, and Holdout-200 Pass@1 (152/200 = 76.00%).
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from acr_service.core.ci_parser import (
    FEATURE_NAMES_17,
    compute_ci_diagnostics,
    compute_progress_features,
    extract_17d_features,
)
from acr_service.core.router import RegretGatedCascadeRouter
from acr_service.core.schemas import PresetName, RouterAction

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
HOLDOUT_DIR = PROJECT_ROOT / "data" / "multiround" / "qwen_c0_holdout200"
ORIG_ARTIFACT_PATH = (
    PROJECT_ROOT / "results" / "multiround" / "qwen_c0_e2e" / "weak_start_best_router_artifact.json"
)


def _load_ref_module(name: str, rel_path: str):
    path = PROJECT_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.fixture(scope="module")
def ref_modules():
    s11 = _load_ref_module("ref_stage11", "src/11_multiround_repair.py")
    s12 = _load_ref_module("ref_stage12", "src/12_analyze_multiround_routing.py")
    return s11, s12


@pytest.fixture(scope="module")
def router() -> RegretGatedCascadeRouter:
    return RegretGatedCascadeRouter(artifacts_dir=PROJECT_ROOT / "acr_service/artifacts/legacy")


def test_legacy_artifact_weights_match_original(router: RegretGatedCascadeRouter) -> None:
    orig = json.loads(ORIG_ARTIFACT_PATH.read_text(encoding="utf-8"))
    art = router.get_default_artifact()

    assert art.feature_names == orig["feature_names"] == FEATURE_NAMES_17
    assert len(art.feature_names) == 17
    assert abs(art.tau_escalate - float(orig["tau_escalate"])) < 1e-12
    assert abs(art.tau_stop - float(orig["tau_stop"])) < 1e-12
    assert art.probe_rounds == int(orig["qwen_probe_rounds"]) == 1
    assert art.max_rounds == int(orig["max_rounds"]) == 4
    assert np.max(np.abs(art.scaler_mean - np.array(orig["scaler_mean"], dtype=float))) < 1e-12
    assert np.max(np.abs(art.scaler_scale - np.array(orig["scaler_scale"], dtype=float))) < 1e-12
    assert np.max(np.abs(art.coef - np.array(orig["coef"], dtype=float))) < 1e-12
    assert abs(art.intercept - float(orig["intercept"])) < 1e-12


def test_holdout200_17d_features_and_proba_parity(ref_modules, router: RegretGatedCascadeRouter) -> None:
    s11, s12 = ref_modules
    orig_art = json.loads(ORIG_ARTIFACT_PATH.read_text(encoding="utf-8"))
    steps_df = pd.read_csv(HOLDOUT_DIR / "steps_qwen_c0_holdout200.csv")
    assert len(steps_df) > 0

    X_ref, ref_cols = s12.build_step_feature_matrix(steps_df, feature_set="ci_progress")
    assert ref_cols == FEATURE_NAMES_17

    art = router.get_default_artifact()
    max_feat_err = 0.0
    max_prob_err = 0.0

    for idx, row in steps_df.iterrows():
        state_rec = row.to_dict()
        r_idx = int(row["round_idx"])

        x_new = extract_17d_features(state_rec, r_idx)
        feat_err = float(np.max(np.abs(x_new - X_ref[idx])))
        max_feat_err = max(max_feat_err, feat_err)

        p_ref = float(s11.predict_router_proba(orig_art, state_rec, r_idx))
        p_new = art.predict_proba(state_rec, r_idx)
        max_prob_err = max(max_prob_err, abs(p_new - p_ref))

    assert max_feat_err < 1e-6, f"Feature extraction parity error {max_feat_err} >= 1e-6"
    assert max_prob_err < 1e-6, f"L2-LR probability parity error {max_prob_err} >= 1e-6"


def test_holdout200_ci_diagnostics_and_progress_parity() -> None:
    """Re-parse raw Holdout-200 Qwen trajectories from scratch and verify exact feature parity."""
    q_recs = _load_jsonl(HOLDOUT_DIR / "trajectories_qwen.jsonl")
    by_task: dict[str, dict[int, dict[str, Any]]] = {}
    for rec in q_recs:
        by_task.setdefault(str(rec["task_id"]), {})[int(rec["round_idx"])] = rec

    checked = 0
    for tid, rounds_map in by_task.items():
        prev_rec = None
        for r_idx in sorted(rounds_map.keys()):
            rec = rounds_map[r_idx]
            diag = compute_ci_diagnostics(
                passed=int(rec["passed"]),
                status=str(rec["status"]),
                raw_error=str(rec.get("raw_error", "")),
                tests_run=int(rec["tests_run"]),
                num_failures=int(rec["num_failures"]),
                num_errors=int(rec["num_errors"]),
            )
            for k in (
                "error_category",
                "exception_type",
                "failed_test_name",
                "raw_error_len",
                "traceback_depth",
                "has_task_func_frame",
                "error_is_assertion",
                "error_is_runtime",
                "error_is_timeout_or_import",
                "failed_tests_count",
            ):
                assert diag[k] == rec[k], f"Mismatch on {tid} r={r_idx} key={k}: {diag[k]} != {rec[k]}"
            assert abs(float(diag["fail_ratio"]) - float(rec["fail_ratio"])) < 1e-9

            # Verify progress features on rounds where source_round_idx is available
            if r_idx == 0:
                prog = compute_progress_features(
                    prev_rec=None,
                    curr_diag=diag,
                    curr_passed=int(rec["passed"]),
                    curr_code=str(rec.get("extracted_code", "")),
                )
            else:
                src_r = int(rec.get("source_round_idx", r_idx - 1))
                src_code = str(rounds_map[src_r].get("extracted_code", ""))
                prog = compute_progress_features(
                    prev_rec=prev_rec,
                    curr_diag=diag,
                    curr_passed=int(rec["passed"]),
                    curr_code=str(rec.get("extracted_code", "")),
                    source_code=src_code,
                )
            for pk in (
                "prev_failed_tests_count",
                "delta_failed_tests",
                "progress_state",
                "stagnation_rounds",
                "error_transition",
                "code_changed",
            ):
                assert prog[pk] == rec[pk], f"Progress mismatch on {tid} r={r_idx} key={pk}: {prog[pk]} != {rec[pk]}"
            prev_rec = rec
            checked += 1

    assert checked >= 400


def test_holdout200_live_log_prob_and_action_parity(router: RegretGatedCascadeRouter) -> None:
    """Replay live_routed_weak_start_clean_handoff_rollback.jsonl and verify 100% prob & action parity."""
    live_recs = _load_jsonl(HOLDOUT_DIR / "live_routed_weak_start_clean_handoff_rollback.jsonl")
    by_task: dict[str, list[dict[str, Any]]] = {}
    for rec in live_recs:
        by_task.setdefault(str(rec["task_id"]), []).append(rec)

    action_map = {
        "qwen_probe": RouterAction.weak_probe,
        "qwen_continue": RouterAction.weak_continue,
        "escalate_deepseek": RouterAction.escalate_strong,
        "deepseek_continue": RouterAction.strong_continue,
        "early_stop_dualfail": RouterAction.early_stop_dualfail,
    }

    max_err = 0.0
    n_decisions = 0
    for tid, recs in by_task.items():
        recs.sort(key=lambda x: int(x["round_idx"]))
        history = [recs[0]]
        escalated = False
        for rec in recs[1:]:
            r_idx = int(rec["round_idx"])
            dec = router.decide_from_history(
                task_id=tid,
                history=history,
                round_idx=r_idx,
                escalated_to_strong=escalated,
                preset=PresetName.balanced,
            )
            err = abs(dec.regret_prob - float(rec["router_prob"]))
            max_err = max(max_err, err)
            assert dec.action == action_map[rec["router_action"]], (
                f"Action mismatch on {tid} r={r_idx}: got {dec.action}, expected {rec['router_action']}"
            )
            if dec.action == RouterAction.escalate_strong:
                escalated = True
            history.append(rec)
            n_decisions += 1

    assert n_decisions == 274
    assert max_err < 1e-6, f"Live log prob parity error {max_err} >= 1e-6"


@pytest.mark.parametrize("legacy, expected", [(True, (152, 62, 8)), (False, (156, 65, 11))])
def test_holdout200_full_offline_simulation_parity(ref_modules, router, legacy, expected) -> None:
    """Verify full 200-task offline simulation via RegretGatedCascadeRouter matches Stage 12/13 100%."""
    if not legacy:
        router = RegretGatedCascadeRouter()
    _, s12 = ref_modules
    ds_df = pd.read_csv(HOLDOUT_DIR / "dataset_qwen_c0_holdout200.csv")
    st_df = pd.read_csv(HOLDOUT_DIR / "steps_qwen_c0_holdout200.csv")

    def _idx(p: Path) -> dict[str, dict[int, dict[str, Any]]]:
        out: dict[str, dict[int, dict[str, Any]]] = {}
        for r in _load_jsonl(p):
            out.setdefault(str(r["task_id"]), {})[int(r["round_idx"])] = r
        return out

    q_traj = _idx(HOLDOUT_DIR / "trajectories_qwen.jsonl")
    d_traj = _idx(HOLDOUT_DIR / "trajectories_deepseek.jsonl")
    split_data = {"ds_df": ds_df, "st_df": st_df, "q_traj": q_traj, "d_traj": d_traj}

    art = router.get_default_artifact()
    step_score_map = {
        (str(row["task_id"]), int(row["round_idx"])): art.predict_proba(row.to_dict(), int(row["round_idx"]))
        for _, row in st_df.iterrows()
    }
    ref_ev = s12.simulate_multiround_policy(
        split_data,
        step_score_map,
        mode="gated_cascade",
        tau_escalate=art.tau_escalate,
        tau_stop=art.tau_stop,
        qwen_probe_rounds=art.probe_rounds,
        max_rounds=art.max_rounds,
    )

    # Replay every Holdout-200 task directly through RegretGatedCascadeRouter.decide_from_history
    decisions = pd.read_csv(PROJECT_ROOT / "results/course_router/decisions.csv")
    prefix = "1. " if legacy else "2. "
    reference = decisions[decisions.strategy.str.startswith(prefix) & decisions.p_regret.notna()]
    expected_actions = {(row.task_id, row.round_idx): row for row in reference.itertuples()}
    passed_cnt = 0
    ds_used_cnt = 0
    early_stop_cnt = 0

    for _, row in ds_df.iterrows():
        tid = str(row["task_id"])
        r0 = q_traj[tid][0]
        if int(r0["passed"]) == 1:
            passed_cnt += 1
            continue

        history = [r0]
        escalated = False
        solved = 0
        for r in range(1, art.max_rounds + 1):
            dec = router.decide_from_history(
                task_id=tid,
                history=history,
                round_idx=r,
                escalated_to_strong=escalated,
                preset=PresetName.balanced,
            )
            ref = expected_actions.pop((tid, r))
            assert dec.regret_prob == pytest.approx(ref.p_regret, abs=1e-6)
            assert dec.action in {
                "weak": (RouterAction.weak_probe, RouterAction.weak_continue),
                "strong_escalate": (RouterAction.escalate_strong,),
                "stop": (RouterAction.early_stop_dualfail,),
            }[ref.decision_action]
            if dec.action == RouterAction.early_stop_dualfail:
                early_stop_cnt += 1
                break
            if dec.action == RouterAction.escalate_strong:
                escalated = True
                ds_used_cnt += 1
                rem = art.max_rounds - r + 1
                for k in range(1, rem + 1):
                    drec = d_traj[tid].get(k)
                    if drec is None:
                        break
                    if int(drec["passed"]) == 1:
                        solved = 1
                        break
                break
            # Weak probe or weak continue
            qrec = q_traj[tid].get(r)
            if qrec is None:
                break
            history.append(qrec)
            if int(qrec["passed"]) == 1:
                solved = 1
                break
        passed_cnt += solved

    assert not expected_actions
    assert (passed_cnt, ds_used_cnt, early_stop_cnt) == expected
    assert passed_cnt == ref_ev["passed_tasks"]
    assert ds_used_cnt == ref_ev["ds_tasks_used"]
    assert early_stop_cnt == ref_ev["early_stop_tasks"]


def test_hard148_remaining_budget_labels():
    from acr_service.core.router import _calibration_labels
    from acr_service.core.schemas import CalibrateRequest

    data = HOLDOUT_DIR.parent / "qwen_c0_hard148"
    rows = pd.read_csv(PROJECT_ROOT / "results/course_router/corrected_steps_hard148.csv")
    tasks = {tid: dict(task_id=tid, weak_rounds=[], strong_rounds=[]) for tid in rows.task_id.unique()}
    for role, model in [("weak", "qwen"), ("strong", "deepseek")]:
        for rec in _load_jsonl(data / f"trajectories_{model}.jsonl"):
            if rec["task_id"] in tasks and rec["round_idx"] > 0:
                tasks[rec["task_id"]][role + "_rounds"].append(rec)
    req = CalibrateRequest(
        weak_model="qwen", strong_model="deepseek", tasks=list(tasks.values()),
        steps=[dict(task_id=r.task_id, round_idx=r.round_idx, features={}, y_regret_step=r.y_regret_step)
               for r in rows.itertuples()],
    )
    records = [t.model_dump() for t in req.tasks]
    labels = _calibration_labels(req, records)
    np.testing.assert_array_equal(labels, rows.y_regret_fixed)
    assert (labels != rows.y_regret_step).sum() == 24
    records[0]["strong_rounds"] = []
    with pytest.raises(ValueError, match="Missing strong_rounds"):
        _calibration_labels(req, records)
