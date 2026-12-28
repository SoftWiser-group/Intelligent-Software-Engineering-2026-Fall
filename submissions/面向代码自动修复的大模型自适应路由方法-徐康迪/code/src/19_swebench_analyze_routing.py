# ruff: noqa: N999
"""Stage 19: SWE-bench Routing Validation, Leak-Free OOF / LOTO Repo-23D Calibration, & Matched-Budget Analysis.

Evaluates whether the Regret-Gated Cascade + Git Clean-Handoff routing strategy holds on SWE-bench:
  1. Leak-free separation of Online Internal CI signals (used for early-exit & routing features X_r)
     vs. Post-Hoc Official Hidden `test_patch` Harness (`official_resolved` ground truth).
  2. Compares:
     - Full-Qwen (`Qwen C0 + Weak T=4`)
     - Qwen-C0 + Immediate Clean-Base DeepSeek (`Strong T=4` upper-bound repair)
     - Zero-Shot Frozen Legacy-17D Cascade (direct transfer from BigCodeBench Hard-148)
     - Zero-Shot Repo-Frame-Adapted 17D Cascade
     - Cross-Validated Repo-23D Budget-Corrected Regret Cascade (grouped OOF / Leave-One-Task-Out)
     - Live Online Cascade + Git Clean-Handoff (`traj_live_cascade_clean_handoff.jsonl`)
     - 500-Seed Per-Round Matched-Budget Random Routing (`[2.5%, 97.5%]` interval)
  3. Exports `summary_swebench.csv`, `by_multifile.csv`, `decisions_swebench.csv`,
     `swebench_routing_comparison.png`, `swebench_repo23_router.json`, and `findings_swebench.md`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from acr_service.core.ci_parser import FEATURE_NAMES_17
from acr_service.core.router import L2LRRouterArtifact
from src.swebench_acr.features import (
    REPO_FEATURE_NAMES_23,
    extract_repo_feature_map,
    select_best_prior_repo_attempt,
)
from src.utils import load_jsonl

DEFAULT_LEGACY_ARTIFACT = (
    PROJECT_ROOT / "acr_service" / "artifacts" / "qwen3-coder-flash__deepseek-v4-pro.json"
)


def _diff_key(iid: str, dhash: str) -> str:
    return f"{iid}::{dhash or 'EMPTY_DIFF'}"


def _group_by_task(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for r in records:
        iid = str(r["instance_id"])
        out.setdefault(iid, []).append(r)
    for iid in out:
        dedup = {int(x["round_idx"]): x for x in out[iid]}
        out[iid] = [dedup[k] for k in sorted(dedup.keys())]
    return out


def _select_submitted_rec(history: list[dict[str, Any]]) -> dict[str, Any]:
    """Select final patch submitted when a trajectory terminates (internal pass -> latest, else best clean)."""
    if not history:
        raise ValueError("Empty trajectory history.")
    if int(history[-1].get("internal_passed", 0)) == 1:
        return history[-1]
    best, _ = select_best_prior_repo_attempt(history)
    return best


def _is_officially_resolved(rec: dict[str, Any], eval_cache: dict[str, dict[str, Any]]) -> int:
    iid = str(rec["instance_id"])
    dhash = str(rec.get("diff_hash", "EMPTY_DIFF"))
    ev = eval_cache.get(_diff_key(iid, dhash))
    if ev is None:
        return 0
    return int(bool(ev.get("resolved", False)))


def simulate_weak_from_round(
    c0_rec: dict[str, Any],
    weak_rounds: list[dict[str, Any]],
    start_r: int,
    max_rounds: int,
    eval_cache: dict[str, dict[str, Any]],
) -> tuple[int, float, int]:
    """Simulate continuing weak trajectory from `start_r`..`max_rounds`; return `(resolved, add_cost, calls)`."""
    prefix = [c0_rec] + [r for r in weak_rounds if int(r["round_idx"]) < start_r]
    add_cost = 0.0
    calls = 0
    for r in weak_rounds:
        r_idx = int(r["round_idx"])
        if r_idx < start_r or r_idx > max_rounds:
            continue
        prefix.append(r)
        add_cost += float(r.get("cost_usd", 0.0))
        calls += 1
        if int(r.get("internal_passed", 0)) == 1:
            break
    sub = _select_submitted_rec(prefix)
    return _is_officially_resolved(sub, eval_cache), add_cost, calls


def simulate_strong_within_budget(
    c0_rec: dict[str, Any],
    strong_rounds: list[dict[str, Any]],
    budget_b: int,
    eval_cache: dict[str, dict[str, Any]],
) -> tuple[int, float, int]:
    """Simulate switching to clean-base strong trajectory using at most `budget_b` calls (`1 <= k <= b`)."""
    if budget_b <= 0 or not strong_rounds:
        return _is_officially_resolved(c0_rec, eval_cache), 0.0, 0
    used: list[dict[str, Any]] = []
    add_cost = 0.0
    calls = 0
    for idx_k, r in enumerate(strong_rounds, start=1):
        if idx_k > budget_b:
            break
        used.append(r)
        add_cost += float(r.get("cost_usd", 0.0))
        calls += 1
        if int(r.get("internal_passed", 0)) == 1:
            break
    sub = _select_submitted_rec(used) if used else c0_rec
    return _is_officially_resolved(sub, eval_cache), add_cost, calls


def build_step_dataset(
    tasks: list[dict[str, Any]],
    c0_by_id: dict[str, dict[str, Any]],
    weak_by_id: dict[str, list[dict[str, Any]]],
    strong_by_id: dict[str, list[dict[str, Any]]],
    eval_cache: dict[str, dict[str, Any]],
    max_rounds: int = 4,
) -> pd.DataFrame:
    """Build decision-step table (`r = 1..max_rounds`) with budget-corrected labels `y_W`, `y_S`, `y_regret`."""
    rows: list[dict[str, Any]] = []
    for task in tasks:
        iid = str(task["instance_id"])
        c0 = c0_by_id[iid]
        if int(c0["internal_passed"]) == 1:
            continue

        w_list = weak_by_id.get(iid, [])
        s_list = strong_by_id.get(iid, [])
        w_by_r = {int(x["round_idx"]): x for x in w_list}

        history = [c0]
        for r_idx in range(1, max_rounds + 1):
            prev_state = history[-1]
            if int(prev_state["internal_passed"]) == 1:
                break
            b = max_rounds - r_idx + 1
            y_w, rem_w_cost, _ = simulate_weak_from_round(c0, w_list, r_idx, max_rounds, eval_cache)
            y_s, rem_s_cost, _ = simulate_strong_within_budget(c0, s_list, b, eval_cache)
            y_regret = int((1 - y_w) * y_s)
            y_dualfail = int((1 - y_w) * (1 - y_s))

            fmap = extract_repo_feature_map(prev_state, decision_round_idx=r_idx)
            fmap_adapted = dict(fmap)
            fmap_adapted["has_task_func_frame_adapted"] = float(
                int(
                    int(prev_state.get("patch_apply_failed", 0)) == 0
                    and (
                        float(prev_state.get("patch_traceback_overlap", 0.0)) > 0.0
                        or int(prev_state.get("traceback_depth", 0)) > 0
                    )
                )
            )

            rows.append(
                {
                    "instance_id": iid,
                    "repo": str(task["repo"]),
                    "is_multifile_gold": int(task.get("is_multifile_gold", 0)),
                    "round_idx": r_idx,
                    "remaining_budget_b": b,
                    "y_W": y_w,
                    "y_S": y_s,
                    "y_regret": y_regret,
                    "y_dualfail": y_dualfail,
                    "rem_w_cost": rem_w_cost,
                    "rem_s_cost": rem_s_cost,
                    **fmap_adapted,
                }
            )
            if r_idx not in w_by_r:
                break
            history.append(w_by_r[r_idx])

    return pd.DataFrame(rows)


def replay_offline_policy(
    tasks: list[dict[str, Any]],
    loc_by_id: dict[str, dict[str, Any]],
    c0_by_id: dict[str, dict[str, Any]],
    weak_by_id: dict[str, list[dict[str, Any]]],
    strong_by_id: dict[str, list[dict[str, Any]]],
    eval_cache: dict[str, dict[str, Any]],
    prob_lookup: dict[tuple[str, int], float],
    tau_escalate: float,
    tau_stop: float,
    probe_rounds: int = 1,
    max_rounds: int = 4,
    strategy_name: str = "cascade",
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Unified offline counterfactual trajectory replayer (single C0 + Loc billing, zero post-stop billing)."""
    n_tasks = len(tasks)
    resolved_cnt = 0
    total_cost = 0.0
    weak_calls = 0
    strong_calls = 0
    escalated_tasks = 0
    stopped_tasks = 0
    p2p_reg_tasks = 0
    decision_logs: list[dict[str, Any]] = []

    for task in tasks:
        iid = str(task["instance_id"])
        loc_cost = float(loc_by_id[iid].get("cost_usd", 0.0))
        c0 = c0_by_id[iid]
        task_cost = loc_cost + float(c0.get("cost_usd", 0.0))

        if int(c0["internal_passed"]) == 1:
            res = _is_officially_resolved(c0, eval_cache)
            resolved_cnt += res
            total_cost += task_cost
            decision_logs.append(
                {
                    "strategy": strategy_name,
                    "instance_id": iid,
                    "is_multifile_gold": int(task.get("is_multifile_gold", 0)),
                    "final_action": "passed_c0",
                    "escalated_round": 0,
                    "stopped_round": 0,
                    "official_resolved": res,
                    "task_cost_usd": round(task_cost, 6),
                    "weak_repair_calls": 0,
                    "strong_repair_calls": 0,
                }
            )
            continue

        w_list = weak_by_id.get(iid, [])
        w_by_r = {int(x["round_idx"]): x for x in w_list}
        s_list = strong_by_id.get(iid, [])

        history = [c0]
        w_used = 0
        s_used = 0
        esc_r = 0
        stop_r = 0
        final_action = "weak_exhausted"
        task_resolved = 0

        for r_idx in range(1, max_rounds + 1):
            if int(history[-1]["internal_passed"]) == 1:
                final_action = "weak_passed"
                sub = _select_submitted_rec(history)
                task_resolved = _is_officially_resolved(sub, eval_cache)
                break

            prob = float(prob_lookup.get((iid, r_idx), 0.5))
            b = max_rounds - r_idx + 1

            if r_idx <= probe_rounds:
                act = "weak_probe"
            elif prob >= tau_escalate:
                act = "escalate_strong"
            elif tau_stop > 0.0 and prob < tau_stop:
                act = "early_stop_dualfail"
            else:
                act = "weak_continue"

            if act == "early_stop_dualfail":
                stopped_tasks += 1
                stop_r = r_idx
                final_action = "early_stop_dualfail"
                sub = _select_submitted_rec(history)
                task_resolved = _is_officially_resolved(sub, eval_cache)
                if int(sub.get("p2p_regression_count", 0)) > 0:
                    p2p_reg_tasks += 1
                break

            if act == "escalate_strong":
                escalated_tasks += 1
                esc_r = r_idx
                final_action = f"escalate_r{r_idx}"
                res_s, s_cost, s_calls = simulate_strong_within_budget(c0, s_list, b, eval_cache)
                task_resolved = res_s
                task_cost += s_cost
                s_used += s_calls
                break

            # Execute 1 weak round
            if r_idx not in w_by_r:
                sub = _select_submitted_rec(history)
                task_resolved = _is_officially_resolved(sub, eval_cache)
                break
            w_rec = w_by_r[r_idx]
            history.append(w_rec)
            task_cost += float(w_rec.get("cost_usd", 0.0))
            w_used += 1
            if int(w_rec["internal_passed"]) == 1 or r_idx == max_rounds:
                final_action = "weak_passed" if int(w_rec["internal_passed"]) == 1 else "weak_exhausted"
                sub = _select_submitted_rec(history)
                task_resolved = _is_officially_resolved(sub, eval_cache)
                if int(sub.get("p2p_regression_count", 0)) > 0:
                    p2p_reg_tasks += 1
                break

        resolved_cnt += task_resolved
        total_cost += task_cost
        weak_calls += w_used
        strong_calls += s_used
        decision_logs.append(
            {
                "strategy": strategy_name,
                "instance_id": iid,
                "is_multifile_gold": int(task.get("is_multifile_gold", 0)),
                "final_action": final_action,
                "escalated_round": esc_r,
                "stopped_round": stop_r,
                "official_resolved": task_resolved,
                "task_cost_usd": round(task_cost, 6),
                "weak_repair_calls": w_used,
                "strong_repair_calls": s_used,
            }
        )

    summary = {
        "strategy": strategy_name,
        "n_tasks": n_tasks,
        "resolved_tasks": resolved_cnt,
        "resolved_pct": round(100.0 * resolved_cnt / max(1, n_tasks), 2),
        "total_cost_usd": round(total_cost, 4),
        "cost_per_100_usd": round(100.0 * total_cost / max(1, n_tasks), 3),
        "weak_repair_calls": weak_calls,
        "strong_repair_calls": strong_calls,
        "escalated_tasks": escalated_tasks,
        "early_stopped_tasks": stopped_tasks,
        "p2p_regression_tasks": p2p_reg_tasks,
    }
    return summary, decision_logs


def evaluate_live_trajectory(
    tasks: list[dict[str, Any]],
    loc_by_id: dict[str, dict[str, Any]],
    c0_by_id: dict[str, dict[str, Any]],
    live_by_id: dict[str, list[dict[str, Any]]],
    eval_cache: dict[str, dict[str, Any]],
    strategy_name: str = "Live Regret Cascade + Git Clean-Handoff",
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    n_tasks = len(tasks)
    resolved_cnt = 0
    total_cost = 0.0
    weak_calls = 0
    strong_calls = 0
    escalated_tasks = 0
    stopped_tasks = 0
    p2p_reg_tasks = 0
    logs: list[dict[str, Any]] = []

    for task in tasks:
        iid = str(task["instance_id"])
        c0 = c0_by_id[iid]
        task_cost = float(loc_by_id[iid].get("cost_usd", 0.0)) + float(c0.get("cost_usd", 0.0))

        if int(c0["internal_passed"]) == 1:
            res = _is_officially_resolved(c0, eval_cache)
            resolved_cnt += res
            total_cost += task_cost
            logs.append(
                {
                    "strategy": strategy_name,
                    "instance_id": iid,
                    "is_multifile_gold": int(task.get("is_multifile_gold", 0)),
                    "final_action": "passed_c0",
                    "escalated_round": 0,
                    "stopped_round": 0,
                    "official_resolved": res,
                    "task_cost_usd": round(task_cost, 6),
                    "weak_repair_calls": 0,
                    "strong_repair_calls": 0,
                }
            )
            continue

        r_list = live_by_id.get(iid, [])
        w_c = sum(1 for r in r_list if r.get("model_role") == "weak")
        s_c = sum(1 for r in r_list if r.get("model_role") == "strong")
        task_cost += sum(float(r.get("cost_usd", 0.0)) for r in r_list)
        esc_rounds = [int(r["round_idx"]) for r in r_list if r.get("action") == "escalate_strong"]
        stop_rounds = [int(r["round_idx"]) for r in r_list if r.get("action") == "early_stop_dualfail"]

        if esc_rounds:
            escalated_tasks += 1
        if stop_rounds:
            stopped_tasks += 1

        real_rounds = [r for r in r_list if r.get("model_role") in {"weak", "strong"}]
        # If clean-handoff rolled back weak edits on escalation, strong rounds replace weak history cleanly
        strong_only = [r for r in real_rounds if r.get("model_role") == "strong"]
        cand_pool = strong_only if strong_only else [c0, *real_rounds]
        sub = _select_submitted_rec(cand_pool)
        res = _is_officially_resolved(sub, eval_cache)
        if int(sub.get("p2p_regression_count", 0)) > 0:
            p2p_reg_tasks += 1

        resolved_cnt += res
        total_cost += task_cost
        weak_calls += w_c
        strong_calls += s_c
        logs.append(
            {
                "strategy": strategy_name,
                "instance_id": iid,
                "is_multifile_gold": int(task.get("is_multifile_gold", 0)),
                "final_action": r_list[-1]["action"] if r_list else "none",
                "escalated_round": esc_rounds[0] if esc_rounds else 0,
                "stopped_round": stop_rounds[0] if stop_rounds else 0,
                "official_resolved": res,
                "task_cost_usd": round(task_cost, 6),
                "weak_repair_calls": w_c,
                "strong_repair_calls": s_c,
            }
        )

    return (
        {
            "strategy": strategy_name,
            "n_tasks": n_tasks,
            "resolved_tasks": resolved_cnt,
            "resolved_pct": round(100.0 * resolved_cnt / max(1, n_tasks), 2),
            "total_cost_usd": round(total_cost, 4),
            "cost_per_100_usd": round(100.0 * total_cost / max(1, n_tasks), 3),
            "weak_repair_calls": weak_calls,
            "strong_repair_calls": strong_calls,
            "escalated_tasks": escalated_tasks,
            "early_stopped_tasks": stopped_tasks,
            "p2p_regression_tasks": p2p_reg_tasks,
        },
        logs,
    )


def fit_oof_repo_router_and_export(
    steps_df: pd.DataFrame,
    tasks: list[dict[str, Any]],
    loc_by_id: dict[str, dict[str, Any]],
    c0_by_id: dict[str, dict[str, Any]],
    weak_by_id: dict[str, list[dict[str, Any]]],
    strong_by_id: dict[str, list[dict[str, Any]]],
    eval_cache: dict[str, dict[str, Any]],
    export_artifact_path: Path,
    probe_rounds: int = 1,
    max_rounds: int = 4,
) -> tuple[dict[tuple[str, int], float], float | None, float, float]:
    """Leak-free Task-Grouped Cross-Validation (LOTO if N_groups <= 15, else 5-fold GroupKFold)."""
    if steps_df.empty or steps_df["y_regret"].nunique() < 2:
        # Degenerate small sample fallback: uniform prior 0.45
        probs = {(str(r["instance_id"]), int(r["round_idx"])): 0.45 for _, r in steps_df.iterrows()}
        return probs, None, 0.40, 0.25

    groups = steps_df["instance_id"].astype(str).values
    unique_groups = np.unique(groups)
    n_splits = len(unique_groups) if len(unique_groups) <= 15 else 5
    gkf = GroupKFold(n_splits=n_splits)

    X = steps_df[REPO_FEATURE_NAMES_23].values.astype(float)
    y = steps_df["y_regret"].values.astype(int)
    oof_preds = np.full(len(steps_df), 0.5, dtype=float)

    for tr_idx, va_idx in gkf.split(X, y, groups=groups):
        if len(np.unique(y[tr_idx])) < 2:
            oof_preds[va_idx] = float(np.mean(y[tr_idx]))
            continue
        pipe = Pipeline(
            [
                ("scaler", StandardScaler()),
                ("lr", LogisticRegression(C=0.1, penalty="l2", solver="lbfgs", max_iter=500, random_state=42)),
            ]
        )
        pipe.fit(X[tr_idx], y[tr_idx])
        oof_preds[va_idx] = pipe.predict_proba(X[va_idx])[:, 1]

    oof_auc = float(roc_auc_score(y, oof_preds)) if len(np.unique(y)) == 2 else None
    prob_lookup = {
        (str(steps_df.iloc[i]["instance_id"]), int(steps_df.iloc[i]["round_idx"])): float(oof_preds[i])
        for i in range(len(steps_df))
    }

    # Utility grid search on OOF predictions (`U = V * Resolved - Cost`, matching acr_service `/v1/calibrate`)
    avg_strong_task_cost = max(
        0.005,
        float(steps_df.groupby("instance_id")["rem_s_cost"].first().mean()),
    )
    val_usd = 3.0 * avg_strong_task_cost
    best_u = -1e18
    best_te, best_ts = 0.40, 0.25
    for te in np.linspace(0.25, 0.65, 9):
        for ts in np.linspace(0.0, min(0.45, te - 0.05), 7):
            summ, _ = replay_offline_policy(
                tasks, loc_by_id, c0_by_id, weak_by_id, strong_by_id, eval_cache,
                prob_lookup=prob_lookup, tau_escalate=float(te), tau_stop=float(ts),
                probe_rounds=probe_rounds, max_rounds=max_rounds, strategy_name="grid",
            )
            u = summ["resolved_tasks"] * val_usd - summ["total_cost_usd"]
            if u > best_u:
                best_u = u
                best_te, best_ts = round(float(te), 4), round(float(ts), 4)

    # Fit full model on available dataset to export `swebench_repo23_router.json` for downstream / Holdout runs
    full_scaler = StandardScaler()
    X_s = full_scaler.fit_transform(X)
    full_lr = LogisticRegression(C=0.1, penalty="l2", solver="lbfgs", max_iter=500, random_state=42)
    full_lr.fit(X_s, y)

    artifact = L2LRRouterArtifact(
        artifact_name="swebench_repo23_remaining_budget_lr",
        model_pair="qwen3-coder-flash__deepseek-v4-pro",
        weak_model="qwen3-coder-flash",
        strong_model="deepseek-v4-pro",
        feature_names=list(REPO_FEATURE_NAMES_23),
        tau_escalate=best_te,
        tau_stop=best_ts,
        probe_rounds=probe_rounds,
        max_rounds=max_rounds,
        scaler_mean=full_scaler.mean_,
        scaler_scale=full_scaler.scale_,
        coef=full_lr.coef_[0],
        intercept=float(full_lr.intercept_[0]),
        version="2.1.0-swebench",
        extra_meta={"oof_auc": oof_auc, "n_tasks": int(len(unique_groups)), "n_steps": int(len(steps_df))},
    )
    export_artifact_path.parent.mkdir(parents=True, exist_ok=True)
    export_artifact_path.write_text(json.dumps(artifact.to_dict(), indent=2), encoding="utf-8")

    return prob_lookup, oof_auc, best_te, best_ts


def run_matched_random_baseline(
    tasks: list[dict[str, Any]],
    loc_by_id: dict[str, dict[str, Any]],
    c0_by_id: dict[str, dict[str, Any]],
    weak_by_id: dict[str, list[dict[str, Any]]],
    strong_by_id: dict[str, list[dict[str, Any]]],
    eval_cache: dict[str, dict[str, Any]],
    target_logs: list[dict[str, Any]],
    n_seeds: int = 500,
    max_rounds: int = 4,
) -> dict[str, Any]:
    """500-seed per-round action-count matched random routing baseline."""
    esc_by_r = {r: sum(1 for x in target_logs if int(x["escalated_round"]) == r) for r in range(1, max_rounds + 1)}
    stop_by_r = {r: sum(1 for x in target_logs if int(x["stopped_round"]) == r) for r in range(1, max_rounds + 1)}

    resolved_rates: list[float] = []
    costs: list[float] = []

    for seed in range(n_seeds):
        rng = np.random.default_rng(10000 + seed)
        # Track active tasks round-by-round
        active: dict[str, list[dict[str, Any]]] = {}
        seed_res = 0
        seed_cost = 0.0

        for task in tasks:
            iid = str(task["instance_id"])
            c0 = c0_by_id[iid]
            seed_cost += float(loc_by_id[iid].get("cost_usd", 0.0)) + float(c0.get("cost_usd", 0.0))
            if int(c0["internal_passed"]) == 1:
                seed_res += _is_officially_resolved(c0, eval_cache)
            else:
                active[iid] = [c0]

        for r_idx in range(1, max_rounds + 1):
            if not active:
                break
            alive_ids = sorted(active.keys())
            perm = list(rng.permutation(alive_ids))
            n_esc = min(len(perm), esc_by_r.get(r_idx, 0))
            esc_set = set(perm[:n_esc])
            rem = perm[n_esc:]
            n_stp = min(len(rem), stop_by_r.get(r_idx, 0))
            stp_set = set(rem[:n_stp])
            cnt_set = rem[n_stp:]

            b = max_rounds - r_idx + 1
            for iid in esc_set:
                res_s, c_s, _ = simulate_strong_within_budget(c0_by_id[iid], strong_by_id.get(iid, []), b, eval_cache)
                seed_res += res_s
                seed_cost += c_s
                del active[iid]

            for iid in stp_set:
                sub = _select_submitted_rec(active[iid])
                seed_res += _is_officially_resolved(sub, eval_cache)
                del active[iid]

            for iid in cnt_set:
                w_by_r = {int(x["round_idx"]): x for x in weak_by_id.get(iid, [])}
                if r_idx not in w_by_r:
                    sub = _select_submitted_rec(active[iid])
                    seed_res += _is_officially_resolved(sub, eval_cache)
                    del active[iid]
                    continue
                w_rec = w_by_r[r_idx]
                active[iid].append(w_rec)
                seed_cost += float(w_rec.get("cost_usd", 0.0))
                if int(w_rec["internal_passed"]) == 1 or r_idx == max_rounds:
                    sub = _select_submitted_rec(active[iid])
                    seed_res += _is_officially_resolved(sub, eval_cache)
                    del active[iid]

        resolved_rates.append(100.0 * seed_res / max(1, len(tasks)))
        costs.append(seed_cost)

    arr_r = np.array(resolved_rates)
    arr_c = np.array(costs)
    return {
        "mean_resolved_pct": round(float(np.mean(arr_r)), 2),
        "ci95_low_pct": round(float(np.percentile(arr_r, 2.5)), 2),
        "ci95_high_pct": round(float(np.percentile(arr_r, 97.5)), 2),
        "mean_total_cost_usd": round(float(np.mean(arr_c)), 4),
        "mean_cost_per_100_usd": round(float(100.0 * np.mean(arr_c) / max(1, len(tasks))), 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze SWE-bench Multi-File Routing Experiments.")
    parser.add_argument("--tasks-file", type=Path, default=PROJECT_ROOT / "data" / "swebench" / "smoke10.jsonl")
    parser.add_argument("--split-name", type=str, default="smoke10")
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()

    traj_dir = PROJECT_ROOT / "data" / "swebench" / "trajectories" / args.split_name
    out_dir = args.out_dir or (PROJECT_ROOT / "results" / "swebench" / args.split_name)
    out_dir.mkdir(parents=True, exist_ok=True)

    tasks = load_jsonl(args.tasks_file)
    loc_by_id = {str(r["instance_id"]): r for r in load_jsonl(traj_dir / "localization.jsonl")}
    c0_by_id = {str(r["instance_id"]): r for r in load_jsonl(traj_dir / "c0_qwen.jsonl")}
    weak_by_id = _group_by_task(load_jsonl(traj_dir / "traj_weak_continue.jsonl") if (traj_dir / "traj_weak_continue.jsonl").exists() else [])
    strong_by_id = _group_by_task(load_jsonl(traj_dir / "traj_strong_from_base.jsonl") if (traj_dir / "traj_strong_from_base.jsonl").exists() else [])
    eval_cache = {
        _diff_key(str(r["instance_id"]), str(r["diff_hash"])): r
        for r in (load_jsonl(traj_dir / "official_eval_cache.jsonl") if (traj_dir / "official_eval_cache.jsonl").exists() else [])
    }

    # Filter tasks to those completed across localization & C0
    tasks = [t for t in tasks if str(t["instance_id"]) in loc_by_id and str(t["instance_id"]) in c0_by_id]
    steps_df = build_step_dataset(tasks, c0_by_id, weak_by_id, strong_by_id, eval_cache)
    steps_df.to_csv(out_dir / "steps_swebench.csv", index=False)

    legacy_art = L2LRRouterArtifact.from_dict(json.loads(DEFAULT_LEGACY_ARTIFACT.read_text(encoding="utf-8")))

    # Probabilities under 3 routers:
    # A. Raw Legacy-17D (`has_task_func_frame` always 0)
    probs_legacy_raw: dict[tuple[str, int], float] = {}
    # B. Repo-Frame-Adapted 17D
    probs_legacy_adapted: dict[tuple[str, int], float] = {}
    for _, row in steps_df.iterrows():
        key = (str(row["instance_id"]), int(row["round_idx"]))
        v_raw = np.array([float(row.get(fn, 0.0)) for fn in FEATURE_NAMES_17], dtype=float)
        probs_legacy_raw[key] = legacy_art.predict_proba_vector(v_raw)

        f_ad = {fn: float(row.get(fn, 0.0)) for fn in FEATURE_NAMES_17}
        f_ad["has_task_func_frame"] = float(row.get("has_task_func_frame_adapted", 0.0))
        v_ad = np.array([f_ad[fn] for fn in FEATURE_NAMES_17], dtype=float)
        probs_legacy_adapted[key] = legacy_art.predict_proba_vector(v_ad)

    # C. Cross-validated Repo-23D Budget-Corrected Regret Router
    artifact_export = out_dir / "swebench_repo23_router.json"
    probs_repo23, oof_auc, te_23, ts_23 = fit_oof_repo_router_and_export(
        steps_df, tasks, loc_by_id, c0_by_id, weak_by_id, strong_by_id, eval_cache, artifact_export
    )

    summaries: list[dict[str, Any]] = []
    all_logs: list[dict[str, Any]] = []

    # 1. Full-Qwen
    s_weak, l_weak = replay_offline_policy(
        tasks, loc_by_id, c0_by_id, weak_by_id, strong_by_id, eval_cache,
        prob_lookup={}, tau_escalate=2.0, tau_stop=0.0, probe_rounds=4, strategy_name="1. Full-Qwen (Weak T=4)",
    )
    summaries.append({**s_weak, "random_match_pct": "NA"})
    all_logs.extend(l_weak)

    # 2. Qwen-C0 + Immediate Clean-Base DeepSeek
    s_imm, l_imm = replay_offline_policy(
        tasks, loc_by_id, c0_by_id, weak_by_id, strong_by_id, eval_cache,
        prob_lookup={(str(t["instance_id"]), 1): 1.0 for t in tasks},
        tau_escalate=0.5, tau_stop=0.0, probe_rounds=0,
        strategy_name="2. Qwen-C0 + Immediate Clean-Base DeepSeek",
    )
    summaries.append({**s_imm, "random_match_pct": "NA"})
    all_logs.extend(l_imm)

    # 3. Zero-Shot Raw Legacy-17D
    s_leg, l_leg = replay_offline_policy(
        tasks, loc_by_id, c0_by_id, weak_by_id, strong_by_id, eval_cache,
        prob_lookup=probs_legacy_raw, tau_escalate=legacy_art.tau_escalate, tau_stop=legacy_art.tau_stop,
        probe_rounds=1, strategy_name="3. Zero-Shot Legacy-17D Cascade",
    )
    rnd_leg = run_matched_random_baseline(tasks, loc_by_id, c0_by_id, weak_by_id, strong_by_id, eval_cache, l_leg)
    summaries.append({
        **s_leg,
        "random_match_pct": f"{rnd_leg['mean_resolved_pct']:.2f}% [{rnd_leg['ci95_low_pct']:.2f}, {rnd_leg['ci95_high_pct']:.2f}] (${rnd_leg['mean_cost_per_100_usd']:.2f}/100)",
    })
    all_logs.extend(l_leg)

    # 4. Repo-Frame-Adapted 17D
    s_adp, l_adp = replay_offline_policy(
        tasks, loc_by_id, c0_by_id, weak_by_id, strong_by_id, eval_cache,
        prob_lookup=probs_legacy_adapted, tau_escalate=legacy_art.tau_escalate, tau_stop=legacy_art.tau_stop,
        probe_rounds=1, strategy_name="4. Frame-Adapted 17D Cascade",
    )
    rnd_adp = run_matched_random_baseline(tasks, loc_by_id, c0_by_id, weak_by_id, strong_by_id, eval_cache, l_adp)
    summaries.append({
        **s_adp,
        "random_match_pct": f"{rnd_adp['mean_resolved_pct']:.2f}% [{rnd_adp['ci95_low_pct']:.2f}, {rnd_adp['ci95_high_pct']:.2f}] (${rnd_adp['mean_cost_per_100_usd']:.2f}/100)",
    })
    all_logs.extend(l_adp)

    # 5. OOF Repo-23D Budget-Corrected Regret Cascade
    s_r23, l_r23 = replay_offline_policy(
        tasks, loc_by_id, c0_by_id, weak_by_id, strong_by_id, eval_cache,
        prob_lookup=probs_repo23, tau_escalate=te_23, tau_stop=ts_23,
        probe_rounds=1, strategy_name="5. Repo-23D Regret Cascade (OOF)",
    )
    rnd_r23 = run_matched_random_baseline(tasks, loc_by_id, c0_by_id, weak_by_id, strong_by_id, eval_cache, l_r23)
    summaries.append({
        **s_r23,
        "random_match_pct": f"{rnd_r23['mean_resolved_pct']:.2f}% [{rnd_r23['ci95_low_pct']:.2f}, {rnd_r23['ci95_high_pct']:.2f}] (${rnd_r23['mean_cost_per_100_usd']:.2f}/100)",
    })
    all_logs.extend(l_r23)

    # 6. Live Online Cascade trajectories (if collected)
    for tag, label in [
        ("live_cascade_clean_handoff", "6. Live Cascade + Git Clean-Handoff"),
        ("live_cascade_keep_weak", "7. Live Cascade + Keep-Weak (No Rollback)"),
    ]:
        lp = traj_dir / f"traj_{tag}.jsonl"
        if lp.exists():
            live_by_id = _group_by_task(load_jsonl(lp))
            s_live, l_live = evaluate_live_trajectory(
                tasks, loc_by_id, c0_by_id, live_by_id, eval_cache, strategy_name=label
            )
            summaries.append({**s_live, "random_match_pct": "Live API"})
            all_logs.extend(l_live)

    summ_df = pd.DataFrame(summaries)
    summ_df.to_csv(out_dir / "summary_swebench.csv", index=False)

    logs_df = pd.DataFrame(all_logs)
    logs_df.to_csv(out_dir / "decisions_swebench.csv", index=False)

    # Stratified Single-File vs Multi-File table
    by_mf = (
        logs_df.groupby(["strategy", "is_multifile_gold"], as_index=False)
        .agg(
            n_tasks=("instance_id", "count"),
            resolved_tasks=("official_resolved", "sum"),
            resolved_pct=("official_resolved", lambda s: round(100.0 * float(np.mean(s)), 2)),
            cost_per_100_usd=("task_cost_usd", lambda s: round(100.0 * float(np.mean(s)), 3)),
        )
    )
    by_mf.to_csv(out_dir / "by_multifile.csv", index=False)

    # Plot Cost vs Official % Resolved + Single/Multi-file bar chart
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=220)
    ax0, ax1 = axes

    for _, r in summ_df.iterrows():
        ax0.scatter(r["cost_per_100_usd"], r["resolved_pct"], s=95)
        ax0.annotate(
            str(r["strategy"]).split(". ", 1)[-1][:26],
            (r["cost_per_100_usd"], r["resolved_pct"]),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=8.5,
        )
    ax0.set_xlabel("Total Cost ($ USD / 100 SWE-bench Tasks)")
    ax0.set_ylabel("Official SWE-bench Resolved (%)")
    ax0.set_title(f"Cost vs. Official % Resolved ({args.split_name}, n={len(tasks)})")
    ax0.grid(True, alpha=0.3)

    piv = by_mf.pivot(index="strategy", columns="is_multifile_gold", values="resolved_pct").fillna(0.0)
    piv.plot(kind="bar", ax=ax1)
    ax1.set_ylabel("Official Resolved (%)")
    ax1.set_title("Single-File (0) vs. Multi-File (1) Gold Patch Breakdown")
    ax1.tick_params(axis="x", rotation=25, labelsize=8)
    ax1.legend(["Single-File Bug", "Multi-File Bug"], loc="best")
    ax1.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_dir / "swebench_routing_comparison.png", dpi=220)
    plt.close(fig)

    print("\n=== SWE-bench Routing Summary ===")
    print(summ_df.to_string(index=False))
    if oof_auc is not None:
        print(f"\nRepo-23D OOF AUC: {oof_auc:.4f} | Selected tau_escalate={te_23}, tau_stop={ts_23}")
    print(f"Outputs saved to: {out_dir}")


if __name__ == "__main__":
    main()
