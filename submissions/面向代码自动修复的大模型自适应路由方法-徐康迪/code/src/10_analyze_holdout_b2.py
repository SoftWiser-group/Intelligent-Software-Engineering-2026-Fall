"""Stage 10 (Phase 4 / Holdout-200): Strict Zero-Leakage Frozen-Model OOD Transfer Validation.

Trains the Risk-Aware LR Router and tunes operating thresholds STRICTLY on
BigCodeBench-Hard (`data/dataset_b2_repair.csv`, 148 tasks / 103 failed), freezes
all weights, thresholds, and error-type routing rules, and evaluates them untouched
on the completely disjoint BigCodeBench-Full Non-Hard Holdout-200 set
(`data/holdout200/dataset_b2_holdout200.csv`, 200 unseen tasks).

All outputs are written to `results/b2_holdout200/` (and `clean_subset/` when
`--clean-subset` is set), never modifying any Phase 1/2/3 files.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import DATA_DIR, RESULTS_DIR, load_jsonl  # noqa: E402

HOLDOUT_DATA_DIR = DATA_DIR / "holdout200"
HOLDOUT_RESULTS_DIR = RESULTS_DIR / "b2_holdout200"


def _load_stage08():
    spec = importlib.util.spec_from_file_location("stage08", str(PROJECT_ROOT / "src" / "08_analyze_cascade_b2.py"))
    if spec is None or spec.loader is None:
        raise ImportError("Could not load src/08_analyze_cascade_b2.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S08 = _load_stage08()
configure_plot_style = S08.configure_plot_style
build_routing_feature_matrix = S08.build_routing_feature_matrix
compute_oof_scores = S08.compute_oof_scores
evaluate_policy_mask = S08.evaluate_policy_mask
sweep_routing_curve = S08.sweep_routing_curve
monte_carlo_random_curve = S08.monte_carlo_random_curve
mcnemar_from_vectors = S08.mcnemar_from_vectors
cliffs_delta = S08.cliffs_delta
safe_spearman = S08.safe_spearman
safe_mannwhitney = S08.safe_mannwhitney
_sig_stars = S08._sig_stars
_taxonomy_row = S08._taxonomy_row
STATIC_FEATURES = S08.STATIC_FEATURES
ERROR_NUMERIC_FEATURES = S08.ERROR_NUMERIC_FEATURES
ERROR_CAT_ORDER = S08.ERROR_CAT_ORDER
FEATURE_DISPLAY_NAMES = S08.FEATURE_DISPLAY_NAMES


def train_and_freeze_hard_router(hard_df: pd.DataFrame) -> dict[str, Any]:
    """Train LR router and select frozen thresholds STRICTLY on BigCodeBench-Hard failed tasks."""
    hard_fail = hard_df[hard_df["needs_repair"] == 1].reset_index(drop=True)
    X_hard, feat_names = build_routing_feature_matrix(hard_fail)
    y_q_hard = hard_fail["qwen_repaired"].astype(int).values
    y_d_hard = hard_fail["deepseek_repaired"].astype(int).values
    q_usd = hard_fail["qwen_cost_usd"].values.astype(float)
    d_usd = hard_fail["deepseek_cost_usd"].values.astype(float)
    q_lat = (hard_fail["qwen_latency_sec"] + hard_fail["qwen_eval_sec"]).values.astype(float)
    d_lat = (hard_fail["deepseek_latency_sec"] + hard_fail["deepseek_eval_sec"]).values.astype(float)

    # 1. Select frozen thresholds using Hard's own 5-fold OOF predictions (no leakage even on Hard!)
    oof_hard = compute_oof_scores(hard_fail, n_splits=5, seed=42)
    pq_oof_hard = oof_hard["p_qwen_oof"]
    hard_oof_auc = float(roc_auc_score(y_q_hard, pq_oof_hard))

    tau_grid = np.linspace(0.05, 0.95, 37)

    # Frozen Pure-Routing threshold (maximize utility = solved*0.015 - USD)
    best_tau_pure, best_val_pure = 0.50, -1e18
    for tau in tau_grid:
        m = pq_oof_hard >= tau
        solved = np.where(m, y_q_hard, y_d_hard)
        cost = np.where(m, q_usd, d_usd)
        val = float(np.sum(solved)) * 0.015 - float(np.sum(cost))
        if val > best_val_pure:
            best_val_pure = val
            best_tau_pure = float(tau)

    # Frozen Cascade threshold (Cost-Opt utility = solved*0.015 - USD - latency tiebreaker)
    best_tau_casc, best_val_casc = 0.50, -1e18
    for tau in tau_grid:
        m = pq_oof_hard >= tau
        solved = np.where(m, np.maximum(y_q_hard, y_d_hard), y_d_hard)
        cost = np.where(m, q_usd + np.where(y_q_hard == 1, 0.0, d_usd), d_usd)
        lat = np.where(m, q_lat + np.where(y_q_hard == 1, 0.0, d_lat), d_lat)
        val = float(np.sum(solved)) * 0.015 - float(np.sum(cost)) - 0.00001 * float(np.sum(lat))
        if val > best_val_casc:
            best_val_casc = val
            best_tau_casc = float(tau)

    # 2. Fit final frozen pipeline on all 103 Hard failed tasks
    frozen_pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(C=0.35, max_iter=1000, class_weight="balanced", random_state=42)),
        ]
    )
    frozen_pipe.fit(X_hard, y_q_hard)

    return {
        "pipeline": frozen_pipe,
        "feature_names": feat_names,
        "frozen_tau_pure": best_tau_pure,
        "frozen_tau_cascade": best_tau_casc,
        "hard_oof_auc": hard_oof_auc,
    }


def run_holdout_subset_analysis(
    hard_df: pd.DataFrame,
    holdout_df: pd.DataFrame,
    frozen_bundle: dict[str, Any],
    out_dir: Path,
    subset_label: str = "Holdout-200 (All Disjoint Tasks)",
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)

    # Leakage assertion
    overlap = set(hard_df["task_id"].astype(str)) & set(holdout_df["task_id"].astype(str))
    assert len(overlap) == 0, f"DATA LEAKAGE DETECTED: {len(overlap)} overlapping tasks!"

    n_all = len(holdout_df)
    fail_indices = np.where(holdout_df["needs_repair"].values == 1)[0]
    fail_df = holdout_df.iloc[fail_indices].reset_index(drop=True)
    n_fail = len(fail_df)

    # Score unseen holdout failed tasks using FROZEN Hard-trained LR (zero retraining!)
    X_holdout, _ = build_routing_feature_matrix(fail_df)
    p_qwen_frozen = frozen_bundle["pipeline"].predict_proba(X_holdout)[:, 1]
    y_q_hold = fail_df["qwen_repaired"].astype(int).values
    frozen_transfer_auc = (
        float(roc_auc_score(y_q_hold, p_qwen_frozen))
        if len(np.unique(y_q_hold)) == 2
        else float("nan")
    )

    # Evaluate deterministic & frozen policies
    ev_always_qwen = evaluate_policy_mask(holdout_df, fail_indices, np.ones(n_fail, dtype=bool), mode="pure_routing")
    ev_always_ds = evaluate_policy_mask(holdout_df, fail_indices, np.zeros(n_fail, dtype=bool), mode="pure_routing")
    ev_pure_cascade = evaluate_policy_mask(holdout_df, fail_indices, np.ones(n_fail, dtype=bool), mode="cascade_routing")

    # Frozen Zero-Shot Error-Type Rules (locked from Hard RQ2)
    mask_runtime = fail_df["error_is_runtime"].values == 1
    ev_frozen_rule_pure = evaluate_policy_mask(holdout_df, fail_indices, mask_runtime, mode="pure_routing")
    ev_frozen_rule_casc = evaluate_policy_mask(holdout_df, fail_indices, mask_runtime, mode="cascade_routing")

    # Frozen Hard-Trained LR at exact frozen thresholds
    tau_pure = frozen_bundle["frozen_tau_pure"]
    tau_casc = frozen_bundle["frozen_tau_cascade"]
    ev_frozen_lr_pure = evaluate_policy_mask(holdout_df, fail_indices, p_qwen_frozen >= tau_pure, mode="pure_routing")
    ev_frozen_lr_casc = evaluate_policy_mask(holdout_df, fail_indices, p_qwen_frozen >= tau_casc, mode="cascade_routing")

    # Frozen-score full sweep curves vs 100x MC Random
    curve_pure = sweep_routing_curve(holdout_df, fail_indices, p_qwen_frozen, mode="pure_routing", strategy_name="Frozen Hard-LR Pure Routing")
    curve_casc = sweep_routing_curve(holdout_df, fail_indices, p_qwen_frozen, mode="cascade_routing", strategy_name="Frozen Hard-LR Cascade")
    mc_pure = monte_carlo_random_curve(holdout_df, fail_indices, mode="pure_routing", n_runs=100, seed=2026)
    mc_casc = monte_carlo_random_curve(holdout_df, fail_indices, mode="cascade_routing", n_runs=100, seed=2027)

    pd.concat([curve_pure, curve_casc], ignore_index=True).to_csv(
        out_dir / "holdout_rq3_frozen_curves.csv", index=False, encoding="utf-8-sig"
    )

    # Summarize RQ1 + RQ3 frozen transfer table
    c0_pass_vec = holdout_df["r0_pass"].values.astype(int)
    c0_pass_pct = 100.0 * c0_pass_vec.mean()
    never_tok = float(holdout_df["t0_total_tokens"].mean())
    never_usd_1k = float(1000.0 * holdout_df["t0_cost_usd"].mean())
    never_lat = float((holdout_df["t0_latency_sec"] + holdout_df["r0_eval_sec"]).mean())

    def _row(key: str, label: str, grp: str, ev: dict[str, Any] | None = None) -> dict[str, Any]:
        if ev is None:
            return {
                "strategy_key": key,
                "strategy": label,
                "group": grp,
                "n_tasks": n_all,
                "passed_tasks": int(c0_pass_vec.sum()),
                "pass_at_1_pct": round(c0_pass_pct, 2),
                "net_gain_vs_c0": 0,
                "repair_rate_on_failed_pct": 0.0,
                "pass_to_fail_regressions": 0,
                "delta_vs_c0_pp": 0.0,
                "mcnemar_p_vs_c0": 1.0,
                "avg_tokens_per_task": round(never_tok, 1),
                "avg_usd_per_1k": round(never_usd_1k, 2),
                "avg_repair_usd_per_1k": 0.0,
                "usd_per_net_fix": np.nan,
                "avg_latency_sec": round(never_lat, 2),
                "qwen_calls": 0,
                "deepseek_calls": 0,
                "fallback_calls": 0,
                "qwen_route_pct": 0.0,
            }
        p_c0, b_c0, c_c0 = mcnemar_from_vectors(c0_pass_vec, ev["pass_vec"])
        rep_net = ev["passed_tasks"] - int(c0_pass_vec.sum())
        tot_rep_usd = (ev["avg_repair_usd_per_1k"] / 1000.0) * n_all
        return {
            "strategy_key": key,
            "strategy": label,
            "group": grp,
            "n_tasks": n_all,
            "passed_tasks": ev["passed_tasks"],
            "pass_at_1_pct": round(ev["pass_at_1_pct"], 2),
            "net_gain_vs_c0": rep_net,
            "repair_rate_on_failed_pct": round(100.0 * max(0, b_c0) / max(1, n_fail), 2),
            "pass_to_fail_regressions": c_c0,
            "delta_vs_c0_pp": round(ev["pass_at_1_pct"] - c0_pass_pct, 2),
            "mcnemar_p_vs_c0": round(p_c0, 6),
            "avg_tokens_per_task": round(ev["avg_tokens_per_task"], 1),
            "avg_usd_per_1k": round(ev["avg_usd_per_1k"], 2),
            "avg_repair_usd_per_1k": round(ev["avg_repair_usd_per_1k"], 2),
            "usd_per_net_fix": round(tot_rep_usd / rep_net, 5) if rep_net > 0 else np.nan,
            "avg_latency_sec": round(ev["avg_latency_sec"], 2),
            "qwen_calls": ev["qwen_calls"],
            "deepseek_calls": ev["deepseek_calls"],
            "fallback_calls": ev["fallback_calls"],
            "qwen_route_pct": round(ev["qwen_route_pct"], 1),
        }

    rq1_df = pd.DataFrame(
        [
            _row("1_never", "1. Never-Repair: DeepSeek C0", "Baseline"),
            _row("2_always_qwen", "2. Always-Qwen-Repair (CI Feedback)", "CI Single-Model", ev_always_qwen),
            _row("3_always_ds", "3. Always-DeepSeek-Repair (CI Feedback)", "CI Single-Model", ev_always_ds),
            _row("4_pure_cascade", "4. Pure Cascade (Qwen → Test → DeepSeek)", "CI Cascade", ev_pure_cascade),
            _row(
                "5_frozen_rule_pure",
                f"5. Frozen Error-Type Pure Routing (Runtime→Qwen @{ev_frozen_rule_pure['qwen_route_pct']:.0f}%)",
                "Frozen Transfer (Zero-Shot Rule)",
                ev_frozen_rule_pure,
            ),
            _row(
                "6_frozen_rule_casc",
                f"6. Frozen Error-Guided Cascade (Runtime→Qwen, Assert→DS @{ev_frozen_rule_casc['qwen_route_pct']:.0f}%)",
                "Frozen Transfer (Zero-Shot Rule)",
                ev_frozen_rule_casc,
            ),
            _row(
                "7_frozen_lr_pure",
                f"7. Frozen Hard-LR Pure Routing (τ={tau_pure:.2f}, @{ev_frozen_lr_pure['qwen_route_pct']:.0f}% Qwen)",
                "Frozen Transfer (Hard-Trained LR)",
                ev_frozen_lr_pure,
            ),
            _row(
                "8_frozen_lr_casc",
                f"8. Frozen Hard-LR Cascade (τ={tau_casc:.2f}, @{ev_frozen_lr_casc['qwen_route_pct']:.0f}% Cascade)",
                "Frozen Transfer (Hard-Trained LR)",
                ev_frozen_lr_casc,
            ),
        ]
    )
    rq1_df.to_csv(out_dir / "holdout_rq1_overall.csv", index=False, encoding="utf-8-sig")

    # RQ2: Error taxonomy & zero-cost feature signal on Holdout
    tax_rows = []
    for cat in [c for c in ERROR_CAT_ORDER if (fail_df["error_category"] == c).any()]:
        tax_rows.append(_taxonomy_row(cat, "Fine-Grained", fail_df[fail_df["error_category"] == cat]))
    tax_rows.append(_taxonomy_row("All Runtime / Timeout", "Macro Group", fail_df[fail_df["error_is_runtime"] == 1]))
    tax_rows.append(_taxonomy_row("All AssertionError", "Macro Group", fail_df[fail_df["error_is_assertion"] == 1]))
    tax_rows.append(_taxonomy_row("All Failed Tasks", "Overall", fail_df))
    tax_df = pd.DataFrame(tax_rows)
    tax_df.to_csv(out_dir / "holdout_rq2_error_taxonomy.csv", index=False, encoding="utf-8-sig")

    sig_rows = []
    all_signal_cols = STATIC_FEATURES + ERROR_NUMERIC_FEATURES + ["r0_eval_sec"]
    for target_col, target_label in [
        ("qwen_repaired", "Qwen Repair Success (1 vs 0)"),
        ("deepseek_repaired", "DeepSeek Repair Success (1 vs 0)"),
        ("deepseek_only_repaired", "DeepSeek-Only Rescue (Qwen Fail & DS Pass)"),
        ("neither_repaired", "Hard Unrepaired Failure (Both Fail)"),
    ]:
        y_t = fail_df[target_col].astype(int).values
        for col in all_signal_cols:
            x_v = fail_df[col].astype(float).values
            rho, p_sp = safe_spearman(x_v, y_t)
            pos, neg = x_v[y_t == 1], x_v[y_t == 0]
            sig_rows.append(
                {
                    "target": target_label,
                    "feature": col,
                    "feature_label": FEATURE_DISPLAY_NAMES.get(col, col),
                    "feature_group": "Static Code" if col in STATIC_FEATURES else "CI Error Signal",
                    "pos_mean": round(float(np.mean(pos)), 3) if len(pos) else np.nan,
                    "neg_mean": round(float(np.mean(neg)), 3) if len(neg) else np.nan,
                    "spearman_rho": round(rho, 4) if not np.isnan(rho) else np.nan,
                    "spearman_p": round(p_sp, 4) if not np.isnan(p_sp) else np.nan,
                    "cliffs_delta": round(cliffs_delta(pos, neg), 4) if len(pos) and len(neg) else np.nan,
                    "mannwhitney_p": round(safe_mannwhitney(pos, neg), 4),
                }
            )
    sig_df = pd.DataFrame(sig_rows)
    sig_df.to_csv(out_dir / "holdout_rq2_feature_signal.csv", index=False, encoding="utf-8-sig")

    # Figures (300 DPI)
    _plot_holdout_rq1(rq1_df, fail_df, out_dir / "holdout_rq1_pass_comparison.png", subset_label)
    _plot_holdout_rq2(tax_df, sig_df, frozen_transfer_auc, out_dir / "holdout_rq2_error_and_signal.png", subset_label)
    _plot_holdout_rq3(
        rq1_df=rq1_df,
        curve_pure=curve_pure,
        curve_casc=curve_casc,
        mc_pure=mc_pure,
        mc_casc=mc_casc,
        out_path=out_dir / "holdout_rq3_frozen_pareto.png",
        subset_label=subset_label,
    )

    return {
        "n_all": n_all,
        "n_fail": n_fail,
        "frozen_transfer_auc": frozen_transfer_auc,
        "rq1_df": rq1_df,
        "tax_df": tax_df,
        "sig_df": sig_df,
        "fail_df": fail_df,
    }


def _plot_holdout_rq1(rq1_df: pd.DataFrame, fail_df: pd.DataFrame, out_path: Path, subset_label: str) -> None:
    short_names = [
        "Never-Repair\n(DS C0)",
        "Always-Qwen\nCI Repair",
        "Always-DS\nCI Repair",
        "Pure Cascade\n(Qwen→DS)",
        "Frozen Rule\nPure Routing",
        "Frozen Rule\nCascade",
        "Frozen Hard-LR\nPure Routing",
        "Frozen Hard-LR\nCascade",
    ]
    colors = ["#6C757D", "#4C78A8", "#F58518", "#2CA02C", "#17BECF", "#00897B", "#9467BD", "#D62728"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16.5, 5.8), gridspec_kw={"width_ratios": [2.25, 1.0]})
    x = np.arange(len(rq1_df))
    bars = ax1.bar(x, rq1_df["pass_at_1_pct"].values, width=0.62, color=colors[: len(rq1_df)], edgecolor="#222222", lw=0.9, zorder=3)
    c0_pct = float(rq1_df.iloc[0]["pass_at_1_pct"])
    ax1.axhline(c0_pct, color="#333333", linestyle="--", lw=1.1, alpha=0.75, zorder=2)
    ax1.set_ylim(0, float(rq1_df["pass_at_1_pct"].max()) + 17.5)

    for i, bar in enumerate(bars):
        r = rq1_df.iloc[i]
        h = bar.get_height()
        stars = _sig_stars(float(r["mcnemar_p_vs_c0"]))
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 1.1, f"{h:.1f}%{stars}\n({int(r['passed_tasks'])}/{int(r['n_tasks'])})", ha="center", va="bottom", fontsize=8.4, fontweight="bold")
        if i > 0:
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 8.0, f"{r['delta_vs_c0_pp']:+.1f} pp", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color="#1B7837" if r["delta_vs_c0_pp"] > 0 else "#B2182B")
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            2.4,
            f"${r['avg_usd_per_1k']:.2f}/1K",
            ha="center",
            va="bottom",
            fontsize=7.9,
            fontweight="bold",
            color="white",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#000000", alpha=0.45, edgecolor="none"),
        )

    ax1.set_xticks(x)
    ax1.set_xticklabels(short_names[: len(rq1_df)], fontsize=8.4)
    ax1.set_ylabel("Pass@1 Accuracy (%)", fontsize=10.5, fontweight="bold")
    ax1.set_title(f"(a) Zero-Retraining Frozen Transfer Performance on {subset_label}", fontsize=11.2, fontweight="bold", pad=12)
    ax1.grid(axis="y", linestyle=":", alpha=0.6, zorder=0)

    n_fail = len(fail_df)
    both = int(fail_df["both_repaired"].sum())
    q_only = int(fail_df["qwen_only_repaired"].sum())
    d_only = int(fail_df["deepseek_only_repaired"].sum())
    neither = int(fail_df["neither_repaired"].sum())
    cats = ["Both Fixed\n(Qwen & DS)", "Qwen-Only\nFixed", "DeepSeek-Only\nFixed", "Neither\nFixed"]
    vals = [both, q_only, d_only, neither]
    y_pos = np.arange(len(cats))
    hbars = ax2.barh(y_pos, vals, color=["#2CA02C", "#4C78A8", "#F58518", "#9E9E9E"], edgecolor="#222222", lw=0.9, height=0.58, zorder=3)
    ax2.invert_yaxis()
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(cats, fontsize=9.2, fontweight="bold")
    ax2.set_xlim(0, max(vals) * 1.38 + 3)
    ax2.set_xlabel(f"Number of Failed C0 Tasks (Total = {n_fail})", fontsize=10.0, fontweight="bold")
    ax2.set_title("(b) Model Repair Complementarity (Unseen Holdout)", fontsize=11.0, fontweight="bold", pad=12)
    ax2.grid(axis="x", linestyle=":", alpha=0.6, zorder=0)

    for bar, v in zip(hbars, vals):
        ax2.text(v + max(vals) * 0.03, bar.get_y() + bar.get_height() / 2, f"{v} ({100.0 * v / max(1, n_fail):.1f}%)", va="center", ha="left", fontsize=9.2, fontweight="bold")

    union_n = both + q_only + d_only
    ax2.text(
        0.97,
        0.52,
        f"Total Rescued (Union): {union_n}/{n_fail} ({100.0 * union_n / max(1, n_fail):.1f}%)\n"
        f"Qwen alone: {both + q_only}/{n_fail} | DeepSeek alone: {both + d_only}/{n_fail}",
        transform=ax2.transAxes,
        ha="right",
        va="center",
        fontsize=8.4,
        bbox=dict(boxstyle="round,pad=0.36", facecolor="#F8F9FA", edgecolor="#BBBBBB"),
    )

    fig.suptitle(
        f"External Generalization (RQ1): Disjoint {subset_label} (* p<0.05, ** p<0.01, *** p<0.001 vs. C0)",
        fontsize=12.6,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def _plot_holdout_rq2(tax_df: pd.DataFrame, sig_df: pd.DataFrame, transfer_auc: float, out_path: Path, subset_label: str) -> None:
    fine = tax_df[tax_df["level"] == "Fine-Grained"].sort_values("n_failed", ascending=False).reset_index(drop=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16.5, 6.0), gridspec_kw={"width_ratios": [1.35, 1.0]})

    x = np.arange(len(fine))
    w = 0.26
    b_q = ax1.bar(x - w, fine["qwen_fix_rate_pct"], w, label="Qwen CI Repair", color="#4C78A8", edgecolor="#222222", lw=0.8, zorder=3)
    b_d = ax1.bar(x, fine["deepseek_fix_rate_pct"], w, label="DeepSeek CI Repair", color="#F58518", edgecolor="#222222", lw=0.8, zorder=3)
    b_u = ax1.bar(x + w, fine["union_fix_rate_pct"], w, label="Cascade Union (Qwen→DS)", color="#2CA02C", edgecolor="#222222", lw=0.8, zorder=3)

    top_bar = float(fine["union_fix_rate_pct"].max()) if len(fine) else 50.0
    ax1.set_ylim(0, max(55.0, top_bar + 28.0))

    for idx_b, bars in enumerate((b_q, b_d, b_u)):
        for bar in bars:
            h = bar.get_height()
            if h > 0:
                ax1.text(bar.get_x() + bar.get_width() / 2, h + (1.2 if idx_b != 1 else 4.2 if h > 20 else 1.2), f"{h:.0f}%", ha="center", va="bottom", fontsize=7.1, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{r['error_category']}\n(n={int(r['n_failed'])})" for _, r in fine.iterrows()], fontsize=8.3)
    ax1.set_ylabel("Repair Success Rate on Failed C0 (%)", fontsize=10.2, fontweight="bold")
    ax1.set_title("(a) Repair Rate by CI Error Category on Unseen Holdout", fontsize=11.0, fontweight="bold", pad=10)
    ax1.legend(frameon=True, loc="upper center", bbox_to_anchor=(0.66, 0.98), fontsize=8.5)
    ax1.grid(axis="y", linestyle=":", alpha=0.6, zorder=0)

    macro_rt = tax_df[tax_df["error_category"] == "All Runtime / Timeout"].iloc[0]
    macro_as = tax_df[tax_df["error_category"] == "All AssertionError"].iloc[0]
    ax1.text(
        0.02,
        0.97,
        f"Runtime/Timeout (n={int(macro_rt['n_failed'])}): Qwen {macro_rt['qwen_fix_rate_pct']:.1f}% | DS {macro_rt['deepseek_fix_rate_pct']:.1f}% | Union {macro_rt['union_fix_rate_pct']:.1f}%\n"
        f"AssertionError  (n={int(macro_as['n_failed'])}): Qwen {macro_as['qwen_fix_rate_pct']:.1f}% | DS {macro_as['deepseek_fix_rate_pct']:.1f}% | Union {macro_as['union_fix_rate_pct']:.1f}%",
        transform=ax1.transAxes,
        ha="left",
        va="top",
        fontsize=8.2,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFFDF5", edgecolor="#CCCCCC"),
    )

    q_sig = sig_df[sig_df["target"] == "Qwen Repair Success (1 vs 0)"].dropna(subset=["spearman_rho"]).sort_values("spearman_rho", ascending=True).reset_index(drop=True)
    y_pos = np.arange(len(q_sig))
    ax2.barh(y_pos, q_sig["spearman_rho"], color=["#2CA02C" if v >= 0 else "#D62728" for v in q_sig["spearman_rho"]], edgecolor="#222222", lw=0.75, height=0.62, zorder=3)
    ax2.axvline(0.0, color="#333333", lw=1.0, zorder=2)
    lim = max(0.35, float(np.nanmax(np.abs(q_sig["spearman_rho"]))) + 0.14) if len(q_sig) else 0.4
    ax2.set_xlim(-lim, lim)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([f"{r['feature_label']} [{'S' if r['feature_group']=='Static Code' else 'E'}]" for _, r in q_sig.iterrows()], fontsize=8.4)
    for idx_r, r in q_sig.iterrows():
        rho = float(r["spearman_rho"])
        stars = _sig_stars(float(r["spearman_p"]))
        ax2.text(rho + (0.015 if rho >= 0 else -0.015), idx_r, f"{rho:+.2f}{stars}", va="center", ha="left" if rho >= 0 else "right", fontsize=8.1, fontweight="bold")

    ax2.set_xlabel("Spearman ρ with Qwen CI Repair Success", fontsize=10.0, fontweight="bold")
    ax2.set_title(f"(b) Zero-Cost Feature Signal (Frozen Hard-LR Transfer AUC={transfer_auc:.3f})", fontsize=10.4, fontweight="bold", pad=10)
    ax2.grid(axis="x", linestyle=":", alpha=0.6, zorder=0)

    fig.suptitle(f"External Generalization (RQ2): Failure Taxonomy & Feature Replication ({subset_label})", fontsize=12.6, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def _plot_holdout_rq3(
    rq1_df: pd.DataFrame,
    curve_pure: pd.DataFrame,
    curve_casc: pd.DataFrame,
    mc_pure: pd.DataFrame,
    mc_casc: pd.DataFrame,
    out_path: Path,
    subset_label: str,
) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(18.5, 5.6))
    panel_specs = [
        ("avg_usd_per_1k", "usd_mean", "Weighted API Cost (USD per 1K Tasks)", "(a) Economic Cost Pareto (USD/1K)"),
        ("avg_tokens_per_task", "tokens_mean", "Average Total Tokens per Task (C0 + Repair)", "(b) Token Budget Pareto"),
        ("avg_latency_sec", "latency_mean", "Average End-to-End Latency per Task (sec)", "(c) Latency Pareto"),
    ]

    by_k = rq1_df.set_index("strategy_key")
    r_never = by_k.loc["1_never"]
    r_qwen = by_k.loc["2_always_qwen"]
    r_ds = by_k.loc["3_always_ds"]
    r_pcasc = by_k.loc["4_pure_cascade"]
    r_frule_p = by_k.loc["5_frozen_rule_pure"]
    r_frule_c = by_k.loc["6_frozen_rule_casc"]
    r_flr_p = by_k.loc["7_frozen_lr_pure"]
    r_flr_c = by_k.loc["8_frozen_lr_casc"]

    for panel_idx, (ax, (col, mc_col, xlabel, title)) in enumerate(zip(axes, panel_specs)):
        ax.plot(mc_casc[mc_col], mc_casc["pass_mean"], color="#888888", linestyle=":", lw=1.5, label="Random Cascade (100× MC)", zorder=2)
        ax.fill_between(mc_casc[mc_col], mc_casc["pass_ci_lo"], mc_casc["pass_ci_hi"], color="#BBBBBB", alpha=0.22, zorder=1)
        ax.plot(mc_pure[mc_col], mc_pure["pass_mean"], color="#A0A0A0", linestyle="--", lw=1.2, alpha=0.75, label="Random Pure Routing (100× MC)", zorder=2)

        ax.plot(curve_pure[col], curve_pure["pass_at_1_pct"], color="#9467BD", lw=2.0, alpha=0.88, label="Frozen Hard-LR Pure Routing Curve", zorder=4)
        ax.plot(curve_casc[col], curve_casc["pass_at_1_pct"], color="#D62728", lw=2.4, label="Frozen Hard-LR Cascade Curve", zorder=5)

        ax.scatter(r_never[col], r_never["pass_at_1_pct"], s=95, marker="s", color="#444444", edgecolor="white", lw=0.8, zorder=7, label="Never-Repair (DS C0)")
        ax.scatter(r_qwen[col], r_qwen["pass_at_1_pct"], s=110, marker="o", color="#4C78A8", edgecolor="black", lw=0.9, zorder=8, label="Always-Qwen CI Repair")
        ax.scatter(r_ds[col], r_ds["pass_at_1_pct"], s=110, marker="^", color="#F58518", edgecolor="black", lw=0.9, zorder=8, label="Always-DeepSeek CI Repair")
        ax.scatter(r_pcasc[col], r_pcasc["pass_at_1_pct"], s=125, marker="D", color="#2CA02C", edgecolor="black", lw=0.9, zorder=9, label="Pure Cascade (Qwen→Test→DS)")
        ax.scatter(r_frule_p[col], r_frule_p["pass_at_1_pct"], s=120, marker="h", color="#17BECF", edgecolor="black", lw=0.85, zorder=9, label="Frozen Rule Pure Routing")
        ax.scatter(r_frule_c[col], r_frule_c["pass_at_1_pct"], s=120, marker="p", color="#00897B", edgecolor="black", lw=0.85, zorder=9, label="Frozen Rule Cascade")
        ax.scatter(r_flr_p[col], r_flr_p["pass_at_1_pct"], s=120, marker="v", color="#9467BD", edgecolor="black", lw=0.85, zorder=10, label="Frozen Hard-LR Pure (Frozen τ)")
        ax.scatter(r_flr_c[col], r_flr_c["pass_at_1_pct"], s=220, marker="*", color="#D62728", edgecolor="black", lw=0.9, zorder=10, label="Frozen Hard-LR Cascade (Frozen τ)")

        y_span = max(8.0, float(curve_casc["pass_at_1_pct"].max() - r_never["pass_at_1_pct"]))
        ax.annotate(f"C0 ({r_never['pass_at_1_pct']:.1f}%)", (r_never[col], r_never["pass_at_1_pct"]), xytext=(7, -12), textcoords="offset points", fontsize=7.6, fontweight="bold", color="#333333")
        ax.annotate(f"Qwen ({r_qwen['pass_at_1_pct']:.1f}%)", (r_qwen[col], r_qwen["pass_at_1_pct"]), xytext=(7, -13), textcoords="offset points", fontsize=7.6, fontweight="bold", color="#2B5B84")
        ax.annotate(f"DS ({r_ds['pass_at_1_pct']:.1f}%)", (r_ds[col], r_ds["pass_at_1_pct"]), xytext=(7, -15) if panel_idx == 0 else (-54, -15), textcoords="offset points", fontsize=7.6, fontweight="bold", color="#B85D00")
        ax.annotate(f"Pure Cascade ({r_pcasc['pass_at_1_pct']:.1f}%)", (r_pcasc[col], r_pcasc["pass_at_1_pct"]), xytext=(-95, 9), textcoords="offset points", fontsize=7.6, fontweight="bold", color="#1B7837")
        ax.annotate(
            f"Frozen Rule ({r_frule_p['pass_at_1_pct']:.1f}%)",
            (r_frule_p[col], r_frule_p["pass_at_1_pct"]),
            xytext=(-78, 12) if panel_idx == 0 else (-70, 14),
            textcoords="offset points",
            fontsize=7.4,
            fontweight="bold",
            color="#00695C",
            arrowprops=dict(arrowstyle="->", color="#00695C", lw=0.8),
        )

        ax.set_xlabel(xlabel, fontsize=9.8, fontweight="bold")
        ax.set_title(title, fontsize=10.6, fontweight="bold", pad=10)
        ax.grid(True, linestyle=":", alpha=0.6)
        ax.set_ylim(max(20.0, float(r_never["pass_at_1_pct"]) - 4.0), float(curve_casc["pass_at_1_pct"].max()) + max(5.5, y_span * 0.25))

    axes[0].set_ylabel("Pass@1 Accuracy (%)", fontsize=10.5, fontweight="bold")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, -0.15), ncol=4, frameon=True, fontsize=8.3)
    fig.suptitle(f"External Generalization (RQ3): Zero-Retraining Frozen-Router Pareto Frontier ({subset_label})", fontsize=12.6, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def build_hard_vs_holdout_scorecard(hard_df: pd.DataFrame, hold_res: dict[str, Any], frozen_bundle: dict[str, Any]) -> pd.DataFrame:
    """Create a transparent side-by-side replication table comparing BigCodeBench-Hard (148) vs Holdout (200)."""
    hf = hard_df[hard_df["needs_repair"] == 1]
    of = hold_res["fail_df"]
    o_rq1 = hold_res["rq1_df"].set_index("strategy_key")
    o_tax = hold_res["tax_df"].set_index("error_category")
    o_sig = hold_res["sig_df"]
    o_sig_q = o_sig[o_sig["target"] == "Qwen Repair Success (1 vs 0)"].set_index("feature")

    # Compute matching Hard stats
    h_n = len(hard_df)
    h_fail = len(hf)
    h_c0 = 100.0 * hard_df["r0_pass"].mean()
    h_q = 100.0 * hard_df["qwen_repair_pass"].mean()
    h_d = 100.0 * hard_df["deepseek_repair_pass"].mean()
    h_u = 100.0 * hard_df["union_repair_pass"].mean()
    h_rt_q = 100.0 * hf[hf["error_is_runtime"] == 1]["qwen_repaired"].mean()
    h_rt_d = 100.0 * hf[hf["error_is_runtime"] == 1]["deepseek_repaired"].mean()
    h_as_q = 100.0 * hf[hf["error_is_assertion"] == 1]["qwen_repaired"].mean()
    h_as_d = 100.0 * hf[hf["error_is_assertion"] == 1]["deepseek_repaired"].mean()
    h_rho_fc, h_p_fc = safe_spearman(hf["r0_failed_tests_count"].values, hf["qwen_repaired"].values)
    h_rho_fr, h_p_fr = safe_spearman(hf["r0_fail_ratio"].values, hf["qwen_repaired"].values)
    h_rho_rf, h_p_rf = safe_spearman(hf["ruff_warnings"].values, hf["qwen_repaired"].values)

    o_n = hold_res["n_all"]
    o_fail = hold_res["n_fail"]
    o_rt_q = float(o_tax.loc["All Runtime / Timeout", "qwen_fix_rate_pct"])
    o_rt_d = float(o_tax.loc["All Runtime / Timeout", "deepseek_fix_rate_pct"])
    o_as_q = float(o_tax.loc["All AssertionError", "qwen_fix_rate_pct"])
    o_as_d = float(o_tax.loc["All AssertionError", "deepseek_fix_rate_pct"])

    rows = [
        {
            "hypothesis": "H1a: Always-Qwen CI Repair Lift vs C0",
            "hard_148": f"{h_c0:.2f}% -> {h_q:.2f}% (+{h_q - h_c0:.2f} pp, p=0.00098)",
            "holdout_200": f"{o_rq1.loc['1_never', 'pass_at_1_pct']:.2f}% -> {o_rq1.loc['2_always_qwen', 'pass_at_1_pct']:.2f}% ({o_rq1.loc['2_always_qwen', 'delta_vs_c0_pp']:+.2f} pp, p={o_rq1.loc['2_always_qwen', 'mcnemar_p_vs_c0']:.5f})",
            "replicated": "YES" if o_rq1.loc["2_always_qwen", "mcnemar_p_vs_c0"] < 0.01 else "PARTIAL/NO",
        },
        {
            "hypothesis": "H1b: Always-DeepSeek CI Repair Lift vs C0",
            "hard_148": f"{h_c0:.2f}% -> {h_d:.2f}% (+{h_d - h_c0:.2f} pp, p=3.1e-5)",
            "holdout_200": f"{o_rq1.loc['1_never', 'pass_at_1_pct']:.2f}% -> {o_rq1.loc['3_always_ds', 'pass_at_1_pct']:.2f}% ({o_rq1.loc['3_always_ds', 'delta_vs_c0_pp']:+.2f} pp, p={o_rq1.loc['3_always_ds', 'mcnemar_p_vs_c0']:.5f})",
            "replicated": "YES" if o_rq1.loc["3_always_ds", "mcnemar_p_vs_c0"] < 0.001 else "PARTIAL/NO",
        },
        {
            "hypothesis": "H1c: Pure Cascade > Always-DeepSeek (Complementarity)",
            "hard_148": f"{h_u:.2f}% vs {h_d:.2f}% (Qwen-only={int(hf['qwen_only_repaired'].sum())})",
            "holdout_200": f"{o_rq1.loc['4_pure_cascade', 'pass_at_1_pct']:.2f}% vs {o_rq1.loc['3_always_ds', 'pass_at_1_pct']:.2f}% (Qwen-only={int(of['qwen_only_repaired'].sum())})",
            "replicated": "YES" if int(of["qwen_only_repaired"].sum()) > 0 else "NO",
        },
        {
            "hypothesis": "H2a: Runtime Fix Rate (Qwen vs DeepSeek) & Cost Ratio",
            "hard_148": f"Qwen {h_rt_q:.1f}% vs DS {h_rt_d:.1f}%",
            "holdout_200": f"Qwen {o_rt_q:.1f}% vs DS {o_rt_d:.1f}% (n={int(o_tax.loc['All Runtime / Timeout', 'n_failed'])})",
            "replicated": "YES" if o_rt_q >= o_rt_d * 0.70 else "PARTIAL/NO",
        },
        {
            "hypothesis": "H2b: AssertionError Advantage (DeepSeek > Qwen)",
            "hard_148": f"DS {h_as_d:.1f}% vs Qwen {h_as_q:.1f}% ({h_as_d / max(0.1, h_as_q):.2f}x)",
            "holdout_200": f"DS {o_as_d:.1f}% vs Qwen {o_as_q:.1f}% ({o_as_d / max(0.1, o_as_q):.2f}x, n={int(o_tax.loc['All AssertionError', 'n_failed'])})",
            "replicated": "YES" if o_as_d > o_as_q else "NO",
        },
        {
            "hypothesis": "H2c: Failed Test Count neg. corr. with Qwen Repair",
            "hard_148": f"rho={h_rho_fc:+.3f} (p={h_p_fc:.4f})",
            "holdout_200": f"rho={o_sig_q.loc['r0_failed_tests_count', 'spearman_rho']:+.3f} (p={o_sig_q.loc['r0_failed_tests_count', 'spearman_p']:.4f})",
            "replicated": "YES" if o_sig_q.loc["r0_failed_tests_count", "spearman_rho"] < 0 else "NO",
        },
        {
            "hypothesis": "H2d: Failed Test Ratio neg. corr. with Qwen Repair",
            "hard_148": f"rho={h_rho_fr:+.3f} (p={h_p_fr:.4f})",
            "holdout_200": f"rho={o_sig_q.loc['r0_fail_ratio', 'spearman_rho']:+.3f} (p={o_sig_q.loc['r0_fail_ratio', 'spearman_p']:.4f})",
            "replicated": "YES" if o_sig_q.loc["r0_fail_ratio", "spearman_rho"] < 0 else "NO",
        },
        {
            "hypothesis": "H2e: Ruff Warnings neg. corr. with Qwen Repair",
            "hard_148": f"rho={h_rho_rf:+.3f} (p={h_p_rf:.4f})",
            "holdout_200": f"rho={o_sig_q.loc['ruff_warnings', 'spearman_rho']:+.3f} (p={o_sig_q.loc['ruff_warnings', 'spearman_p']:.4f})",
            "replicated": "YES" if o_sig_q.loc["ruff_warnings", "spearman_rho"] < 0 else "NO",
        },
        {
            "hypothesis": "H3a: Frozen Hard-LR OOD Transfer ROC-AUC (> 0.50)",
            "hard_148": f"Hard OOF AUC = {frozen_bundle['hard_oof_auc']:.4f}",
            "holdout_200": f"Unseen Transfer AUC = {hold_res['frozen_transfer_auc']:.4f}",
            "replicated": "YES" if hold_res["frozen_transfer_auc"] > 0.55 else "WEAK/NO",
        },
        {
            "hypothesis": "H3b: Frozen Error-Type Pure Routing vs Always-DeepSeek",
            "hard_148": "41.22% (=DS), $3.70 vs $4.40 (-15.9% USD)",
            "holdout_200": f"{o_rq1.loc['5_frozen_rule_pure', 'pass_at_1_pct']:.2f}% vs {o_rq1.loc['3_always_ds', 'pass_at_1_pct']:.2f}%, ${o_rq1.loc['5_frozen_rule_pure', 'avg_usd_per_1k']:.2f} vs ${o_rq1.loc['3_always_ds', 'avg_usd_per_1k']:.2f} ({100.0 * (o_rq1.loc['5_frozen_rule_pure', 'avg_usd_per_1k'] / o_rq1.loc['3_always_ds', 'avg_usd_per_1k'] - 1.0):+.1f}% USD)",
            "replicated": "YES"
            if (
                o_rq1.loc["5_frozen_rule_pure", "avg_usd_per_1k"] < o_rq1.loc["3_always_ds", "avg_usd_per_1k"]
                and o_rq1.loc["5_frozen_rule_pure", "pass_at_1_pct"] >= o_rq1.loc["3_always_ds", "pass_at_1_pct"] - 1.0
            )
            else "PARTIAL/NO",
        },
        {
            "hypothesis": "H3c: Frozen Error-Guided Cascade vs Pure Cascade (Token/Lat Save)",
            "hard_148": "41.89% vs 42.57%, -20.9% tok, -13.1% lat",
            "holdout_200": f"{o_rq1.loc['6_frozen_rule_casc', 'pass_at_1_pct']:.2f}% vs {o_rq1.loc['4_pure_cascade', 'pass_at_1_pct']:.2f}%, {100.0 * (o_rq1.loc['6_frozen_rule_casc', 'avg_tokens_per_task'] / o_rq1.loc['4_pure_cascade', 'avg_tokens_per_task'] - 1.0):+.1f}% tok, {100.0 * (o_rq1.loc['6_frozen_rule_casc', 'avg_latency_sec'] / o_rq1.loc['4_pure_cascade', 'avg_latency_sec'] - 1.0):+.1f}% lat",
            "replicated": "YES"
            if (
                o_rq1.loc["6_frozen_rule_casc", "avg_tokens_per_task"] < o_rq1.loc["4_pure_cascade", "avg_tokens_per_task"]
                and o_rq1.loc["6_frozen_rule_casc", "pass_at_1_pct"] >= o_rq1.loc["3_always_ds", "pass_at_1_pct"]
            )
            else "PARTIAL/NO",
        },
    ]
    return pd.DataFrame(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage 10: Frozen OOD Transfer Validation on Holdout-200.")
    parser.add_argument("--hard-dataset", type=Path, default=DATA_DIR / "dataset_b2_repair.csv")
    parser.add_argument("--holdout-dataset", type=Path, default=HOLDOUT_DATA_DIR / "dataset_b2_holdout200.csv")
    parser.add_argument("--canonical-eval", type=Path, default=HOLDOUT_DATA_DIR / "canonical_eval.jsonl")
    parser.add_argument("--output-dir", type=Path, default=HOLDOUT_RESULTS_DIR)
    parser.add_argument("--clean-subset", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    configure_plot_style()

    hard_df = pd.read_csv(args.hard_dataset)
    holdout_df = pd.read_csv(args.holdout_dataset)

    frozen_bundle = train_and_freeze_hard_router(hard_df)
    print(
        f"[10_holdout_analysis] Frozen Hard Router trained strictly on {len(hard_df)} Hard tasks "
        f"({int(hard_df['needs_repair'].sum())} failed) | Hard OOF AUC={frozen_bundle['hard_oof_auc']:.4f} "
        f"| Frozen tau_pure={frozen_bundle['frozen_tau_pure']:.2f}, tau_casc={frozen_bundle['frozen_tau_cascade']:.2f}"
    )

    full_res = run_holdout_subset_analysis(
        hard_df=hard_df,
        holdout_df=holdout_df,
        frozen_bundle=frozen_bundle,
        out_dir=args.output_dir,
        subset_label=f"Holdout-{len(holdout_df)} (Disjoint Non-Hard)",
    )
    scorecard = build_hard_vs_holdout_scorecard(hard_df, full_res, frozen_bundle)
    scorecard.to_csv(args.output_dir / "hard_vs_holdout_replication_summary.csv", index=False, encoding="utf-8-sig")

    if args.clean_subset and args.canonical_eval.exists():
        clean_ids = {str(r["task_id"]) for r in load_jsonl(args.canonical_eval) if int(r.get("canonical_pass", 0)) == 1}
        hold_clean = holdout_df[holdout_df["task_id"].isin(clean_ids)].reset_index(drop=True)
        clean_res = run_holdout_subset_analysis(
            hard_df=hard_df,
            holdout_df=hold_clean,
            frozen_bundle=frozen_bundle,
            out_dir=args.output_dir / "clean_subset",
            subset_label=f"Holdout Clean Subset ({len(hold_clean)}/{len(holdout_df)} Tasks)",
        )
        print(
            f"[10_holdout_analysis] Saved Clean Subset ({len(hold_clean)} tasks, "
            f"Transfer AUC={clean_res['frozen_transfer_auc']:.4f}) to {args.output_dir / 'clean_subset'}"
        )

    print("\n=== Holdout-200 Zero-Retraining Frozen Transfer Headline Results ===")
    cols = ["strategy", "passed_tasks", "pass_at_1_pct", "delta_vs_c0_pp", "mcnemar_p_vs_c0", "avg_tokens_per_task", "avg_usd_per_1k", "avg_latency_sec"]
    print(full_res["rq1_df"][cols].to_string(index=False))
    print(f"\nFrozen Hard-LR Transfer ROC-AUC on Unseen Holdout-200: {full_res['frozen_transfer_auc']:.4f}")
    print("\n=== Hard (148) vs. Holdout (200) Replication Scorecard ===")
    print(scorecard.to_string(index=False))


if __name__ == "__main__":
    main()
