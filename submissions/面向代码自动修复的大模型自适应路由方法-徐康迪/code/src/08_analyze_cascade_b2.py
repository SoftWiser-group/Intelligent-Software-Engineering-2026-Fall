"""Stage 08 (Phase 3 / B2): Offline statistical analysis, Nested-CV Risk-Aware Cascade Routing,
Pareto frontier visualization, and Case Studies.

Reads `data/dataset_b2_repair.csv` alongside Phase 1/2 static review baselines
(`data/dataset_qwen.csv`, `data/dataset_deepseek.csv`, `data/dataset_qwen_by_deepseek.csv`,
`data/dataset_deepseek_thinklow.csv`), and writes ALL outputs into isolated directory
`results/b2_cascade/` (plus `results/b2_cascade/clean_subset/` when `--clean-subset` is set).
Never modifies or overwrites any Phase 1/2 files in `results/`.

Outputs:
  - RQ1: `b2_rq1_overall_vs_static.csv`, `b2_rq1_pass_comparison.png`
  - RQ2: `b2_rq2_error_taxonomy.csv`, `b2_rq2_feature_signal.csv`,
         `b2_rq2_error_type_breakdown.png`
  - RQ3: `b2_rq3_pareto_summary.csv`, `b2_rq3_pareto_curves.csv`,
         `b2_rq3_nested_cv.csv`, `b2_rq3_cascade_pareto.png`
  - Case Studies: `b2_case_studies.md`
  - Sensitivity (`--clean-subset`): `b2_sensitivity_full_vs_clean.csv` + `clean_subset/`
"""

from __future__ import annotations

import argparse
import difflib
import sys
import warnings
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import DATA_DIR, RESULTS_DIR, load_jsonl  # noqa: E402

B2_RESULTS_DIR = RESULTS_DIR / "b2_cascade"

MODEL_PRICING_USD_PER_1M: dict[str, dict[str, float]] = {
    "qwen": {"input": 0.30, "output": 1.50},
    "deepseek": {"input": 1.32, "output": 3.96},
}

STATIC_FEATURES = [
    "cyclomatic_complexity",
    "loc",
    "ast_max_depth",
    "external_api_calls",
    "ruff_warnings",
]

ERROR_NUMERIC_FEATURES = [
    "error_is_assertion",
    "error_is_timeout_or_import",
    "r0_failed_tests_count",
    "r0_fail_ratio",
    "raw_error_len",
    "traceback_depth",
    "has_task_func_frame",
]

ERROR_CAT_ORDER = [
    "AssertionError",
    "ValueError",
    "AttributeError",
    "KeyError",
    "TypeError",
    "ImportError",
    "Timeout",
    "OtherRuntime",
]

FEATURE_DISPLAY_NAMES = {
    "cyclomatic_complexity": "Cyclomatic Complexity",
    "loc": "LOC (SLOC)",
    "ast_max_depth": "AST Max Depth",
    "external_api_calls": "External API Calls",
    "ruff_warnings": "Ruff Warnings",
    "error_is_assertion": "Is AssertionError",
    "error_is_timeout_or_import": "Is Timeout / ImportError",
    "r0_failed_tests_count": "Failed Test Count",
    "r0_fail_ratio": "Failed Test Ratio",
    "raw_error_len": "Traceback Length (chars)",
    "traceback_depth": "Traceback Stack Depth",
    "has_task_func_frame": "Has task_func Frame",
    "r0_eval_sec": "CI Test Exec Time (s)",
}


def configure_plot_style() -> None:
    sns.set_theme(style="whitegrid", context="paper", font_scale=1.12)
    plt.rcParams.update(
        {
            "figure.dpi": 150,
            "savefig.dpi": 300,
            "savefig.bbox": "tight",
            "axes.edgecolor": "#333333",
            "axes.linewidth": 0.9,
            "font.sans-serif": ["DejaVu Sans", "Arial", "SimHei", "Microsoft YaHei"],
            "axes.unicode_minus": False,
        }
    )


def _sig_stars(p: float) -> str:
    if np.isnan(p):
        return ""
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return ""


def mcnemar_from_vectors(base_pass: np.ndarray, cand_pass: np.ndarray) -> tuple[float, int, int]:
    """Exact two-sided binomial McNemar test between two paired 0/1 pass vectors."""
    b = int(np.sum((base_pass == 0) & (cand_pass == 1)))  # Fail -> Pass
    c = int(np.sum((base_pass == 1) & (cand_pass == 0)))  # Pass -> Fail
    disc = b + c
    if disc == 0:
        return 1.0, b, c
    pval = float(stats.binomtest(min(b, c), n=disc, p=0.5, alternative="two-sided").pvalue)
    return pval, b, c


def cliffs_delta(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) == 0 or len(y) == 0:
        return float("nan")
    diffs = np.subtract.outer(x, y)
    return float((np.sum(diffs > 0) - np.sum(diffs < 0)) / (len(x) * len(y)))


def safe_spearman(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    if len(x) < 3 or np.nanstd(x) == 0 or np.nanstd(y) == 0:
        return float("nan"), float("nan")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rho, pval = stats.spearmanr(x, y)
    return float(rho), float(pval)


def safe_mannwhitney(pos: np.ndarray, neg: np.ndarray) -> float:
    if len(pos) < 1 or len(neg) < 1:
        return float("nan")
    if np.all(pos == pos[0]) and np.all(neg == neg[0]) and pos[0] == neg[0]:
        return 1.0
    try:
        _, pval = stats.mannwhitneyu(pos, neg, alternative="two-sided")
        return float(pval)
    except ValueError:
        return float("nan")


def load_clean_subset_ids(canonical_path: Path) -> set[str]:
    records = load_jsonl(canonical_path)
    return {str(r["task_id"]) for r in records if int(r.get("canonical_pass", 0)) == 1}


def load_phase12_static_references(
    task_ids_ordered: list[str],
) -> dict[str, dict[str, Any]]:
    """Load exact per-task pass/cost/token/latency vectors for Phase 1/2 static baselines."""
    refs: dict[str, dict[str, Any]] = {}

    def _cost(df: pd.DataFrame, c0_alias: str, rev_alias: str) -> tuple[np.ndarray, np.ndarray]:
        r0 = MODEL_PRICING_USD_PER_1M[c0_alias]
        r1 = MODEL_PRICING_USD_PER_1M[rev_alias]
        c0 = (df["t0_prompt_tokens"] * r0["input"] + df["t0_completion_tokens"] * r0["output"]) / 1e6
        c1 = (df["t1_prompt_tokens"] * r1["input"] + df["t1_completion_tokens"] * r1["output"]) / 1e6
        return c0.values.astype(float), c1.values.astype(float)

    # 1. DeepSeek same-model static review
    ds_path = DATA_DIR / "dataset_deepseek.csv"
    if ds_path.exists():
        ds = pd.read_csv(ds_path).set_index("task_id").loc[task_ids_ordered].reset_index()
        c0_usd, c1_usd = _cost(ds, "deepseek", "deepseek")
        refs["static_deepseek_always"] = {
            "label": "Static: DeepSeek→DeepSeek (Always)",
            "pass_vec": ds["r1_pass"].values.astype(int),
            "tokens_vec": (ds["t0_total_tokens"] + ds["t1_total_tokens"]).values.astype(float),
            "repair_tokens_vec": ds["t1_total_tokens"].values.astype(float),
            "usd_vec": c0_usd + c1_usd,
            "repair_usd_vec": c1_usd,
            "latency_vec": (ds["t0_latency_sec"] + ds["t1_latency_sec"]).values.astype(float),
            "repair_latency_vec": ds["t1_latency_sec"].values.astype(float),
        }

    # 2. A1 Qwen -> DeepSeek static escalation
    a1_path = DATA_DIR / "dataset_qwen_by_deepseek.csv"
    if a1_path.exists():
        a1 = pd.read_csv(a1_path).set_index("task_id").loc[task_ids_ordered].reset_index()
        c0_usd, c1_usd = _cost(a1, "qwen", "deepseek")
        refs["static_a1_always"] = {
            "label": "Static A1: Qwen→DeepSeek (Always)",
            "pass_vec": a1["r1_pass"].values.astype(int),
            "tokens_vec": (a1["t0_total_tokens"] + a1["t1_total_tokens"]).values.astype(float),
            "repair_tokens_vec": a1["t1_total_tokens"].values.astype(float),
            "usd_vec": c0_usd + c1_usd,
            "repair_usd_vec": c1_usd,
            "latency_vec": (a1["t0_latency_sec"] + a1["t1_latency_sec"]).values.astype(float),
            "repair_latency_vec": a1["t1_latency_sec"].values.astype(float),
        }

    # 3. A2 DeepSeek -> ThinkLow static escalation (Always & Adaptive Weighted-Z @ peak)
    a2_path = DATA_DIR / "dataset_deepseek_thinklow.csv"
    if a2_path.exists():
        a2 = pd.read_csv(a2_path).set_index("task_id").loc[task_ids_ordered].reset_index()
        c0_usd, c1_usd = _cost(a2, "deepseek", "deepseek")
        refs["static_a2_always"] = {
            "label": "Static A2: DeepSeek→ThinkLow (Always)",
            "pass_vec": a2["r1_pass"].values.astype(int),
            "tokens_vec": (a2["t0_total_tokens"] + a2["t1_total_tokens"]).values.astype(float),
            "repair_tokens_vec": a2["t1_total_tokens"].values.astype(float),
            "usd_vec": c0_usd + c1_usd,
            "repair_usd_vec": c1_usd,
            "latency_vec": (a2["t0_latency_sec"] + a2["t1_latency_sec"]).values.astype(float),
            "repair_latency_vec": a2["t1_latency_sec"].values.astype(float),
        }

        # Reconstruct exact A2 Adaptive Weighted-Z operating point (same weighted Z-score as Stage 05)
        X_static = a2[STATIC_FEATURES].astype(float)
        z_df = (X_static - X_static.mean()) / X_static.std(ddof=0).replace(0, 1.0)
        weights = np.array([0.30, 0.20, 0.15, 0.25, 0.10], dtype=float)
        wz_score = z_df.values @ weights
        order = np.argsort(-wz_score)
        best_k, best_pass, best_usd = 0, int(a2["r0_pass"].sum()), float(c0_usd.sum())
        r0_v = a2["r0_pass"].values.astype(int)
        r1_v = a2["r1_pass"].values.astype(int)
        for k in range(1, len(a2) + 1):
            sel = np.zeros(len(a2), dtype=bool)
            sel[order[:k]] = True
            p_tot = int(np.where(sel, r1_v, r0_v).sum())
            u_tot = float((c0_usd + np.where(sel, c1_usd, 0.0)).sum())
            if p_tot > best_pass or (p_tot == best_pass and u_tot < best_usd):
                best_k, best_pass, best_usd = k, p_tot, u_tot
        sel_best = np.zeros(len(a2), dtype=bool)
        sel_best[order[:best_k]] = True
        rate_pct = 100.0 * best_k / len(a2)
        refs["static_a2_best_adaptive"] = {
            "label": f"Static Best (Phase 2): A2 Weighted-Z (@{rate_pct:.1f}%)",
            "pass_vec": np.where(sel_best, r1_v, r0_v),
            "tokens_vec": a2["t0_total_tokens"].values.astype(float)
            + np.where(sel_best, a2["t1_total_tokens"].values.astype(float), 0.0),
            "repair_tokens_vec": np.where(sel_best, a2["t1_total_tokens"].values.astype(float), 0.0),
            "usd_vec": c0_usd + np.where(sel_best, c1_usd, 0.0),
            "repair_usd_vec": np.where(sel_best, c1_usd, 0.0),
            "latency_vec": a2["t0_latency_sec"].values.astype(float)
            + np.where(sel_best, a2["t1_latency_sec"].values.astype(float), 0.0),
            "repair_latency_vec": np.where(sel_best, a2["t1_latency_sec"].values.astype(float), 0.0),
        }

    return refs


# ==============================================================================
# Feature Matrix & Zero-Leakage OOF / Nested CV Risk Predictor
# ==============================================================================


def build_routing_feature_matrix(fail_df: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
    """Build strictly zero-token-cost feature matrix (CI error features + 5 static features)."""
    feat_cols: list[str] = []
    parts: list[np.ndarray] = []

    # 1. Static code features (log1p for skewed counts)
    for col in STATIC_FEATURES:
        vals = fail_df[col].astype(float).values
        parts.append(np.log1p(np.maximum(vals, 0.0)).reshape(-1, 1))
        feat_cols.append(col)

    # 2. Numeric CI error signals
    for col in ERROR_NUMERIC_FEATURES:
        vals = fail_df[col].astype(float).values
        if col in {"raw_error_len", "r0_failed_tests_count", "traceback_depth"}:
            vals = np.log1p(np.maximum(vals, 0.0))
        parts.append(vals.reshape(-1, 1))
        feat_cols.append(col)

    # 3. Specific high-signal error category indicators (one-hot for non-trivial runtime families)
    for cat in ["ValueError", "AttributeError", "KeyError", "TypeError", "OtherRuntime"]:
        parts.append((fail_df["error_category"] == cat).astype(float).values.reshape(-1, 1))
        feat_cols.append(f"cat_{cat}")

    X = np.hstack(parts)
    return X, feat_cols


def _fit_predict_prob(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    c_reg: float = 0.5,
) -> np.ndarray:
    """Fit L2-regularized LogisticRegression in a StandardScaler pipeline and predict P(y=1)."""
    if len(np.unique(y_train)) < 2:
        return np.full(len(X_test), float(np.mean(y_train)), dtype=float)
    pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "clf",
                LogisticRegression(
                    C=c_reg,
                    max_iter=1000,
                    class_weight="balanced",
                    random_state=42,
                ),
            ),
        ]
    )
    pipe.fit(X_train, y_train)
    return pipe.predict_proba(X_test)[:, 1]


def compute_oof_scores(
    fail_df: pd.DataFrame,
    n_splits: int = 5,
    seed: int = 42,
) -> dict[str, np.ndarray]:
    """Compute strictly leak-free 5-fold Stratified OOF predicted probabilities on failed tasks.

    Returns:
      - p_qwen_oof      : Predicted P(Qwen repairs task | zero-cost features)
      - p_deepseek_oof  : Predicted P(DeepSeek repairs task | zero-cost features)
      - p_qwen_only_oof : Predicted P(Qwen succeeds & DeepSeek fails) or simple cascade priority
      - fold_ids        : Stratified fold index per failed task (for nested CV consistency)
    """
    X, _ = build_routing_feature_matrix(fail_df)
    y_q = fail_df["qwen_repaired"].astype(int).values
    y_d = fail_df["deepseek_repaired"].astype(int).values

    # Stratify jointly on (qwen_repaired, deepseek_repaired) when class counts allow
    joint_strata = y_q * 2 + y_d
    min_cnt = min(int(np.sum(joint_strata == c)) for c in np.unique(joint_strata))
    strat_target = joint_strata if min_cnt >= n_splits else y_q

    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    p_q_oof = np.zeros(len(fail_df), dtype=float)
    p_d_oof = np.zeros(len(fail_df), dtype=float)
    fold_ids = np.zeros(len(fail_df), dtype=int)

    for fold_idx, (tr, va) in enumerate(skf.split(X, strat_target)):
        fold_ids[va] = fold_idx
        p_q_oof[va] = _fit_predict_prob(X[tr], y_q[tr], X[va], c_reg=0.35)
        p_d_oof[va] = _fit_predict_prob(X[tr], y_d[tr], X[va], c_reg=0.35)

    return {
        "p_qwen_oof": p_q_oof,
        "p_deepseek_oof": p_d_oof,
        "fold_ids": fold_ids,
    }


# ==============================================================================
# Policy Evaluation Engine (Full 148-task or 131-task accounting)
# ==============================================================================


def evaluate_policy_mask(
    df: pd.DataFrame,
    fail_indices: np.ndarray,
    route_to_qwen_mask: np.ndarray,
    mode: str,
) -> dict[str, Any]:
    """Vectorized evaluation of a routing/cascade decision mask over all tasks in `df`."""
    n = len(df)
    pass_vec = df["r0_pass"].values.astype(int).copy()
    tokens_vec = df["t0_total_tokens"].values.astype(float).copy()
    repair_tokens_vec = np.zeros(n, dtype=float)
    usd_vec = df["t0_cost_usd"].values.astype(float).copy()
    repair_usd_vec = np.zeros(n, dtype=float)
    latency_vec = (df["t0_latency_sec"].values + df["r0_eval_sec"].values).astype(float).copy()
    repair_latency_vec = np.zeros(n, dtype=float)

    m = np.asarray(route_to_qwen_mask, dtype=bool)
    f_idx = fail_indices
    q_pass = df["qwen_repair_pass"].values[f_idx].astype(int)
    d_pass = df["deepseek_repair_pass"].values[f_idx].astype(int)
    q_tok = df["qwen_total_tokens"].values[f_idx].astype(float)
    d_tok = df["deepseek_total_tokens"].values[f_idx].astype(float)
    q_usd = df["qwen_cost_usd"].values[f_idx].astype(float)
    d_usd = df["deepseek_cost_usd"].values[f_idx].astype(float)
    q_lat = (df["qwen_latency_sec"].values[f_idx] + df["qwen_eval_sec"].values[f_idx]).astype(float)
    d_lat = (df["deepseek_latency_sec"].values[f_idx] + df["deepseek_eval_sec"].values[f_idx]).astype(float)

    if mode == "pure_routing":
        q_calls = int(np.sum(m))
        d_calls = int(np.sum(~m))
        fallback_calls = 0
        pass_vec[f_idx] = np.where(m, q_pass, d_pass)
        repair_tokens_vec[f_idx] = np.where(m, q_tok, d_tok)
        repair_usd_vec[f_idx] = np.where(m, q_usd, d_usd)
        repair_latency_vec[f_idx] = np.where(m, q_lat, d_lat)
    elif mode == "cascade_routing":
        fb = m & (q_pass == 0)
        q_calls = int(np.sum(m))
        fallback_calls = int(np.sum(fb))
        d_calls = int(np.sum(~m)) + fallback_calls
        pass_vec[f_idx] = np.where(m, np.maximum(q_pass, d_pass), d_pass)
        repair_tokens_vec[f_idx] = np.where(m, q_tok + np.where(q_pass == 1, 0.0, d_tok), d_tok)
        repair_usd_vec[f_idx] = np.where(m, q_usd + np.where(q_pass == 1, 0.0, d_usd), d_usd)
        repair_latency_vec[f_idx] = np.where(m, q_lat + np.where(q_pass == 1, 0.0, d_lat), d_lat)
    else:
        raise ValueError(f"Unknown mode: {mode}")

    tokens_vec += repair_tokens_vec
    usd_vec += repair_usd_vec
    latency_vec += repair_latency_vec

    n_fail = len(f_idx)
    passed_tasks = int(pass_vec.sum())
    c0_passed = int(df["r0_pass"].sum())
    repaired_tasks = passed_tasks - c0_passed

    return {
        "pass_vec": pass_vec,
        "tokens_vec": tokens_vec,
        "repair_tokens_vec": repair_tokens_vec,
        "usd_vec": usd_vec,
        "repair_usd_vec": repair_usd_vec,
        "latency_vec": latency_vec,
        "repair_latency_vec": repair_latency_vec,
        "passed_tasks": passed_tasks,
        "n_tasks": n,
        "pass_at_1_pct": 100.0 * passed_tasks / n,
        "repaired_tasks": repaired_tasks,
        "repair_rate_pct": 100.0 * repaired_tasks / max(1, n_fail),
        "avg_tokens_per_task": float(tokens_vec.mean()),
        "avg_repair_tokens_per_fail": float(repair_tokens_vec[f_idx].mean()) if n_fail else 0.0,
        "avg_usd_per_1k": float(1000.0 * usd_vec.mean()),
        "avg_repair_usd_per_1k": float(1000.0 * repair_usd_vec.mean()),
        "usd_per_fix": float(repair_usd_vec.sum() / repaired_tasks) if repaired_tasks > 0 else np.nan,
        "avg_latency_sec": float(latency_vec.mean()),
        "avg_repair_latency_sec_per_fail": float(repair_latency_vec[f_idx].mean()) if n_fail else 0.0,
        "qwen_calls": q_calls,
        "deepseek_calls": d_calls,
        "fallback_calls": fallback_calls,
        "qwen_route_pct": 100.0 * q_calls / max(1, n_fail),
    }


def sweep_routing_curve(
    df: pd.DataFrame,
    fail_indices: np.ndarray,
    scores: np.ndarray,
    mode: str,
    strategy_name: str,
) -> pd.DataFrame:
    """Sweep routing fraction k = 0..n_fail (top-k highest score tasks routed to Qwen/Cascade)."""
    n_fail = len(fail_indices)
    order = np.argsort(-scores)
    rows: list[dict[str, Any]] = []
    for k in range(0, n_fail + 1):
        mask = np.zeros(n_fail, dtype=bool)
        if k > 0:
            mask[order[:k]] = True
        ev = evaluate_policy_mask(df, fail_indices, mask, mode=mode)
        rows.append(
            {
                "strategy": strategy_name,
                "mode": mode,
                "k_qwen": k,
                "qwen_route_pct": 100.0 * k / max(1, n_fail),
                "passed_tasks": ev["passed_tasks"],
                "pass_at_1_pct": ev["pass_at_1_pct"],
                "repaired_tasks": ev["repaired_tasks"],
                "repair_rate_pct": ev["repair_rate_pct"],
                "avg_tokens_per_task": ev["avg_tokens_per_task"],
                "avg_usd_per_1k": ev["avg_usd_per_1k"],
                "avg_repair_usd_per_1k": ev["avg_repair_usd_per_1k"],
                "avg_latency_sec": ev["avg_latency_sec"],
                "avg_repair_latency_sec_per_fail": ev["avg_repair_latency_sec_per_fail"],
                "qwen_calls": ev["qwen_calls"],
                "deepseek_calls": ev["deepseek_calls"],
                "fallback_calls": ev["fallback_calls"],
            }
        )
    return pd.DataFrame(rows)


def monte_carlo_random_curve(
    df: pd.DataFrame,
    fail_indices: np.ndarray,
    mode: str,
    n_runs: int = 100,
    seed: int = 2026,
) -> pd.DataFrame:
    """100-run Monte Carlo random routing/cascade baseline with mean & 95% CI."""
    rng = np.random.default_rng(seed)
    n_fail = len(fail_indices)
    ks = sorted(set(np.linspace(0, n_fail, 21).round().astype(int).tolist()))
    rows: list[dict[str, Any]] = []

    for k in ks:
        pass_list, tok_list, usd_list, lat_list = [], [], [], []
        for _ in range(n_runs):
            mask = np.zeros(n_fail, dtype=bool)
            if k > 0:
                chosen = rng.choice(n_fail, size=k, replace=False)
                mask[chosen] = True
            ev = evaluate_policy_mask(df, fail_indices, mask, mode=mode)
            pass_list.append(ev["pass_at_1_pct"])
            tok_list.append(ev["avg_tokens_per_task"])
            usd_list.append(ev["avg_usd_per_1k"])
            lat_list.append(ev["avg_latency_sec"])

        rows.append(
            {
                "mode": mode,
                "k_qwen": k,
                "qwen_route_pct": 100.0 * k / max(1, n_fail),
                "pass_mean": float(np.mean(pass_list)),
                "pass_ci_lo": float(np.percentile(pass_list, 2.5)),
                "pass_ci_hi": float(np.percentile(pass_list, 97.5)),
                "tokens_mean": float(np.mean(tok_list)),
                "tokens_ci_lo": float(np.percentile(tok_list, 2.5)),
                "tokens_ci_hi": float(np.percentile(tok_list, 97.5)),
                "usd_mean": float(np.mean(usd_list)),
                "usd_ci_lo": float(np.percentile(usd_list, 2.5)),
                "usd_ci_hi": float(np.percentile(usd_list, 97.5)),
                "latency_mean": float(np.mean(lat_list)),
            }
        )
    return pd.DataFrame(rows)


def run_nested_cv_evaluation(
    df: pd.DataFrame,
    fail_indices: np.ndarray,
    n_outer: int = 5,
    n_inner: int = 4,
    seed: int = 42,
) -> tuple[pd.DataFrame, dict[str, dict[str, Any]]]:
    """Strictly leak-free Nested CV: inner folds tune threshold tau, outer folds evaluate untouched.

    Evaluates:
      - Nested-CV Risk-Aware Cascade (USD-Optimal: maximizes Pass@1 - lambda_usd * USD)
      - Nested-CV Risk-Aware Cascade (Latency/Token-Balanced: skips low-p_qwen tasks)
      - Nested-CV Risk-Aware Pure Routing (Balanced utility)
    """
    fail_df = df.iloc[fail_indices].reset_index(drop=True)
    X, _ = build_routing_feature_matrix(fail_df)
    y_q = fail_df["qwen_repaired"].astype(int).values
    y_d = fail_df["deepseek_repaired"].astype(int).values
    q_usd = fail_df["qwen_cost_usd"].values.astype(float)
    d_usd = fail_df["deepseek_cost_usd"].values.astype(float)
    q_tok = fail_df["qwen_total_tokens"].values.astype(float)
    d_tok = fail_df["deepseek_total_tokens"].values.astype(float)
    q_lat = (fail_df["qwen_latency_sec"] + fail_df["qwen_eval_sec"]).values.astype(float)
    d_lat = (fail_df["deepseek_latency_sec"] + fail_df["deepseek_eval_sec"]).values.astype(float)

    joint = y_q * 2 + y_d
    min_cnt = min(int(np.sum(joint == c)) for c in np.unique(joint))
    strat_target = joint if min_cnt >= n_outer else y_q

    outer_skf = StratifiedKFold(n_splits=n_outer, shuffle=True, random_state=seed)
    n_fail = len(fail_df)

    # Empirical cost ratio thresholds for inner grid search
    tau_grid = np.linspace(0.05, 0.95, 37)

    configs = [
        ("Nested-CV Risk-Aware Cascade (Cost-Opt)", "cascade_routing", "cost_opt"),
        ("Nested-CV Risk-Aware Cascade (Max-Acc)", "cascade_routing", "max_acc"),
        ("Nested-CV Risk-Aware Pure Routing (Balanced)", "pure_routing", "balanced"),
    ]

    masks: dict[str, np.ndarray] = {name: np.zeros(n_fail, dtype=bool) for name, _, _ in configs}
    fold_taus: dict[str, list[float]] = {name: [] for name, _, _ in configs}
    outer_aucs: list[float] = []

    for outer_fold, (tr_idx, te_idx) in enumerate(outer_skf.split(X, strat_target)):
        # Inner OOF probabilities on outer training split ONLY
        X_tr, yq_tr = X[tr_idx], y_q[tr_idx]
        inner_skf = StratifiedKFold(n_splits=n_inner, shuffle=True, random_state=seed + outer_fold)
        inner_pq = np.zeros(len(tr_idx), dtype=float)
        for itr, iva in inner_skf.split(X_tr, yq_tr):
            inner_pq[iva] = _fit_predict_prob(X_tr[itr], yq_tr[itr], X_tr[iva], c_reg=0.35)

        # Fit model on full outer training split and score outer test fold
        te_pq = _fit_predict_prob(X_tr, yq_tr, X[te_idx], c_reg=0.35)
        if len(np.unique(y_q[te_idx])) == 2:
            outer_aucs.append(float(roc_auc_score(y_q[te_idx], te_pq)))

        # Select tau per policy strictly on inner_pq & tr_idx
        for name, mode, obj in configs:
            best_tau = 0.5
            best_val = -1e18
            for tau in tau_grid:
                m = inner_pq >= tau
                if mode == "cascade_routing":
                    solved = np.where(m, np.maximum(y_q[tr_idx], y_d[tr_idx]), y_d[tr_idx])
                    cost_usd = np.where(
                        m,
                        q_usd[tr_idx] + np.where(y_q[tr_idx] == 1, 0.0, d_usd[tr_idx]),
                        d_usd[tr_idx],
                    )
                    toks = np.where(
                        m,
                        q_tok[tr_idx] + np.where(y_q[tr_idx] == 1, 0.0, d_tok[tr_idx]),
                        d_tok[tr_idx],
                    )
                    lats = np.where(
                        m,
                        q_lat[tr_idx] + np.where(y_q[tr_idx] == 1, 0.0, d_lat[tr_idx]),
                        d_lat[tr_idx],
                    )
                    if obj == "cost_opt":
                        # Minimize USD & latency while preserving solved tasks (1 solved task worth ~$0.015)
                        val = float(np.sum(solved)) * 0.015 - float(np.sum(cost_usd)) - 0.00001 * float(np.sum(lats))
                    else:
                        # Max accuracy first, then minimize USD + small token tie-breaker
                        val = float(np.sum(solved)) * 1.0 - float(np.sum(cost_usd)) * 2.0 - float(np.sum(toks)) * 1e-8
                else:
                    solved = np.where(m, y_q[tr_idx], y_d[tr_idx])
                    cost_usd = np.where(m, q_usd[tr_idx], d_usd[tr_idx])
                    # Balanced pure routing utility: preserve accuracy while preferring Qwen savings
                    val = float(np.sum(solved)) * 0.012 - float(np.sum(cost_usd))

                if val > best_val:
                    best_val = val
                    best_tau = float(tau)

            fold_taus[name].append(best_tau)
            masks[name][te_idx] = te_pq >= best_tau

    nested_rows: list[dict[str, Any]] = []
    nested_evals: dict[str, dict[str, Any]] = {}
    c0_pass_vec = df["r0_pass"].values.astype(int)

    for name, mode, _ in configs:
        ev = evaluate_policy_mask(df, fail_indices, masks[name], mode=mode)
        p_vs_c0, f2p, p2f = mcnemar_from_vectors(c0_pass_vec, ev["pass_vec"])
        nested_evals[name] = ev
        nested_rows.append(
            {
                "policy": name,
                "mode": mode,
                "mean_selected_tau": round(float(np.mean(fold_taus[name])), 3),
                "std_selected_tau": round(float(np.std(fold_taus[name])), 3),
                "mean_outer_auc_qwen": round(float(np.mean(outer_aucs)), 4) if outer_aucs else np.nan,
                "qwen_route_pct": round(ev["qwen_route_pct"], 1),
                "qwen_calls": ev["qwen_calls"],
                "deepseek_calls": ev["deepseek_calls"],
                "fallback_calls": ev["fallback_calls"],
                "passed_tasks": ev["passed_tasks"],
                "n_tasks": ev["n_tasks"],
                "pass_at_1_pct": round(ev["pass_at_1_pct"], 2),
                "repaired_tasks": ev["repaired_tasks"],
                "repair_rate_pct": round(ev["repair_rate_pct"], 2),
                "mcnemar_p_vs_c0": round(p_vs_c0, 6),
                "avg_tokens_per_task": round(ev["avg_tokens_per_task"], 1),
                "avg_usd_per_1k": round(ev["avg_usd_per_1k"], 2),
                "avg_repair_usd_per_1k": round(ev["avg_repair_usd_per_1k"], 2),
                "avg_latency_sec": round(ev["avg_latency_sec"], 2),
                "avg_repair_latency_sec_per_fail": round(ev["avg_repair_latency_sec_per_fail"], 2),
            }
        )

    return pd.DataFrame(nested_rows), nested_evals


# ==============================================================================
# RQ1, RQ2, RQ3 Analysis & 300 DPI Plotting
# ==============================================================================


def run_b2_analysis_for_subset(
    df: pd.DataFrame,
    out_dir: Path,
    subset_label: str = "Full 148 Tasks",
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    task_ids = df["task_id"].astype(str).tolist()
    n_all = len(df)
    fail_indices = np.where(df["needs_repair"].values == 1)[0]
    fail_df = df.iloc[fail_indices].reset_index(drop=True)
    n_fail = len(fail_df)

    # Load Phase 1/2 static references on exact same task ordering
    static_refs = load_phase12_static_references(task_ids)
    c0_pass_vec = df["r0_pass"].values.astype(int)
    static_ds_vec = static_refs["static_deepseek_always"]["pass_vec"]
    static_best_vec = static_refs["static_a2_best_adaptive"]["pass_vec"]

    # OOF & Nested CV risk predictors
    oof = compute_oof_scores(fail_df, n_splits=5, seed=42)
    p_qwen_oof = oof["p_qwen_oof"]
    auc_qwen_oof = (
        float(roc_auc_score(fail_df["qwen_repaired"].astype(int).values, p_qwen_oof))
        if len(np.unique(fail_df["qwen_repaired"])) == 2
        else float("nan")
    )

    nested_df, nested_evals = run_nested_cv_evaluation(df, fail_indices, n_outer=5, n_inner=4, seed=42)
    nested_df.to_csv(out_dir / "b2_rq3_nested_cv.csv", index=False, encoding="utf-8-sig")

    # Core deterministic B2 policies
    ev_always_qwen = evaluate_policy_mask(df, fail_indices, np.ones(n_fail, dtype=bool), mode="pure_routing")
    ev_always_ds = evaluate_policy_mask(df, fail_indices, np.zeros(n_fail, dtype=bool), mode="pure_routing")
    ev_pure_cascade = evaluate_policy_mask(df, fail_indices, np.ones(n_fail, dtype=bool), mode="cascade_routing")
    # Zero-shot interpretable error-guided cascade: Runtime/Timeout -> Qwen Cascade; AssertionError -> Direct DeepSeek
    ev_zeroshot_err_cascade = evaluate_policy_mask(
        df, fail_indices, (fail_df["error_is_runtime"].values == 1), mode="cascade_routing"
    )
    ev_zeroshot_err_pure = evaluate_policy_mask(
        df, fail_indices, (fail_df["error_is_runtime"].values == 1), mode="pure_routing"
    )

    # OOF sweep curves
    curve_pure_routing = sweep_routing_curve(df, fail_indices, p_qwen_oof, mode="pure_routing", strategy_name="Risk-Aware Pure Routing (OOF)")
    curve_cascade = sweep_routing_curve(df, fail_indices, p_qwen_oof, mode="cascade_routing", strategy_name="Risk-Aware Cascade Routing (OOF)")
    mc_pure = monte_carlo_random_curve(df, fail_indices, mode="pure_routing", n_runs=100, seed=2026)
    mc_cascade = monte_carlo_random_curve(df, fail_indices, mode="cascade_routing", n_runs=100, seed=2027)

    # Save full sweep curves
    curves_all = pd.concat([curve_pure_routing, curve_cascade], ignore_index=True)
    curves_all.to_csv(out_dir / "b2_rq3_pareto_curves.csv", index=False, encoding="utf-8-sig")

    # Pick representative OOF operating points (strictly OOF scores; Nested CV reported alongside!)
    # 1) Risk-Aware Cascade (OOF USD-Opt): minimum USD point achieving >= Pure Cascade - 1 task (or max Pass@1)
    max_casc_pass = int(curve_cascade["passed_tasks"].max())
    near_max = curve_cascade[curve_cascade["passed_tasks"] >= max_casc_pass - 1]
    best_casc_row = near_max.sort_values(["avg_usd_per_1k", "avg_tokens_per_task"]).iloc[0]
    k_casc_oof = int(best_casc_row["k_qwen"])
    mask_casc_oof = np.zeros(n_fail, dtype=bool)
    if k_casc_oof > 0:
        mask_casc_oof[np.argsort(-p_qwen_oof)[:k_casc_oof]] = True
    ev_oof_cascade = evaluate_policy_mask(df, fail_indices, mask_casc_oof, mode="cascade_routing")

    # 2) Risk-Aware Pure Routing (OOF Best-Acc / Balanced)
    max_pr_pass = int(curve_pure_routing["passed_tasks"].max())
    best_pr_row = (
        curve_pure_routing[curve_pure_routing["passed_tasks"] == max_pr_pass]
        .sort_values(["avg_usd_per_1k", "avg_tokens_per_task"])
        .iloc[0]
    )
    k_pr_oof = int(best_pr_row["k_qwen"])
    mask_pr_oof = np.zeros(n_fail, dtype=bool)
    if k_pr_oof > 0:
        mask_pr_oof[np.argsort(-p_qwen_oof)[:k_pr_oof]] = True
    ev_oof_pure_route = evaluate_policy_mask(df, fail_indices, mask_pr_oof, mode="pure_routing")

    # Also grab Nested-CV primary Cascade & Pure Routing
    ev_nested_cascade = nested_evals["Nested-CV Risk-Aware Cascade (Cost-Opt)"]
    ev_nested_cascade_max = nested_evals["Nested-CV Risk-Aware Cascade (Max-Acc)"]
    ev_nested_pure_route = nested_evals["Nested-CV Risk-Aware Pure Routing (Balanced)"]

    # ------------------------------------------------------------------
    # RQ1 Table: All 7+ strategies vs DeepSeek C0 & Phase 1/2 Static Best
    # ------------------------------------------------------------------
    never_tokens = float(df["t0_total_tokens"].mean())
    never_usd_1k = float(1000.0 * df["t0_cost_usd"].mean())
    never_lat = float((df["t0_latency_sec"] + df["r0_eval_sec"]).mean())
    c0_pass_pct = 100.0 * c0_pass_vec.mean()
    static_ds_pct = 100.0 * static_ds_vec.mean()
    static_best_pct = 100.0 * static_best_vec.mean()

    def _summarize_row(
        strategy_key: str,
        strategy: str,
        group: str,
        pass_vec: np.ndarray,
        avg_tokens: float,
        avg_usd_1k: float,
        avg_repair_usd_1k: float,
        avg_lat: float,
        qwen_calls: int = 0,
        ds_calls: int = 0,
        fallback_calls: int = 0,
    ) -> dict[str, Any]:
        passed = int(pass_vec.sum())
        pass_pct = 100.0 * passed / n_all
        p_c0, b_c0, c_c0 = mcnemar_from_vectors(c0_pass_vec, pass_vec)
        p_st_ds, _, _ = mcnemar_from_vectors(static_ds_vec, pass_vec)
        p_st_best, _, _ = mcnemar_from_vectors(static_best_vec, pass_vec)
        repaired_net = passed - int(c0_pass_vec.sum())
        total_rep_usd = (avg_repair_usd_1k / 1000.0) * n_all
        return {
            "strategy_key": strategy_key,
            "strategy": strategy,
            "group": group,
            "n_tasks": n_all,
            "passed_tasks": passed,
            "pass_at_1_pct": round(pass_pct, 2),
            "net_gain_vs_c0": repaired_net,
            "repair_rate_on_failed_pct": round(100.0 * max(0, b_c0) / max(1, n_fail), 2),
            "pass_to_fail_regressions": c_c0,
            "delta_vs_c0_pp": round(pass_pct - c0_pass_pct, 2),
            "mcnemar_p_vs_c0": round(p_c0, 6),
            "delta_vs_static_always_pp": round(pass_pct - static_ds_pct, 2),
            "mcnemar_p_vs_static_always": round(p_st_ds, 6),
            "delta_vs_static_best_pp": round(pass_pct - static_best_pct, 2),
            "mcnemar_p_vs_static_best": round(p_st_best, 6),
            "avg_tokens_per_task": round(avg_tokens, 1),
            "token_ratio_vs_c0": round(avg_tokens / never_tokens, 2),
            "avg_usd_per_1k": round(avg_usd_1k, 2),
            "usd_ratio_vs_c0": round(avg_usd_1k / never_usd_1k, 2),
            "avg_repair_usd_per_1k": round(avg_repair_usd_1k, 2),
            "usd_per_net_fix": round(total_rep_usd / repaired_net, 5) if repaired_net > 0 else np.nan,
            "avg_latency_sec": round(avg_lat, 2),
            "qwen_calls": qwen_calls,
            "deepseek_calls": ds_calls,
            "fallback_calls": fallback_calls,
            "qwen_route_pct": round(100.0 * qwen_calls / max(1, n_fail), 1) if (qwen_calls + ds_calls) > 0 and group.startswith("CI") else 0.0,
        }

    rq1_rows = [
        _summarize_row(
            "1_never_repair",
            "1. Never-Repair: DeepSeek C0",
            "Baseline (No Repair)",
            c0_pass_vec,
            never_tokens,
            never_usd_1k,
            0.0,
            never_lat,
        ),
        _summarize_row(
            "2a_static_deepseek",
            "2a. Static Review: DeepSeek→DeepSeek (Phase 1)",
            "Static Blind Review",
            static_refs["static_deepseek_always"]["pass_vec"],
            float(static_refs["static_deepseek_always"]["tokens_vec"].mean()),
            float(1000.0 * static_refs["static_deepseek_always"]["usd_vec"].mean()),
            float(1000.0 * static_refs["static_deepseek_always"]["repair_usd_vec"].mean()),
            float(static_refs["static_deepseek_always"]["latency_vec"].mean()),
            ds_calls=n_all,
        ),
        _summarize_row(
            "2b_static_best_a2",
            "2b. Static Review Best: A2 Weighted-Z (Phase 2)",
            "Static Blind Review",
            static_refs["static_a2_best_adaptive"]["pass_vec"],
            float(static_refs["static_a2_best_adaptive"]["tokens_vec"].mean()),
            float(1000.0 * static_refs["static_a2_best_adaptive"]["usd_vec"].mean()),
            float(1000.0 * static_refs["static_a2_best_adaptive"]["repair_usd_vec"].mean()),
            float(static_refs["static_a2_best_adaptive"]["latency_vec"].mean()),
        ),
        _summarize_row(
            "3_always_qwen",
            "3. Always-Qwen-Repair (CI Feedback)",
            "CI Single-Model Repair",
            ev_always_qwen["pass_vec"],
            ev_always_qwen["avg_tokens_per_task"],
            ev_always_qwen["avg_usd_per_1k"],
            ev_always_qwen["avg_repair_usd_per_1k"],
            ev_always_qwen["avg_latency_sec"],
            qwen_calls=ev_always_qwen["qwen_calls"],
        ),
        _summarize_row(
            "4_always_deepseek",
            "4. Always-DeepSeek-Repair (CI Feedback)",
            "CI Single-Model Repair",
            ev_always_ds["pass_vec"],
            ev_always_ds["avg_tokens_per_task"],
            ev_always_ds["avg_usd_per_1k"],
            ev_always_ds["avg_repair_usd_per_1k"],
            ev_always_ds["avg_latency_sec"],
            ds_calls=ev_always_ds["deepseek_calls"],
        ),
        _summarize_row(
            "5_pure_cascade",
            "5. Pure Cascade (Qwen → Test → DeepSeek)",
            "CI Cascade",
            ev_pure_cascade["pass_vec"],
            ev_pure_cascade["avg_tokens_per_task"],
            ev_pure_cascade["avg_usd_per_1k"],
            ev_pure_cascade["avg_repair_usd_per_1k"],
            ev_pure_cascade["avg_latency_sec"],
            qwen_calls=ev_pure_cascade["qwen_calls"],
            ds_calls=ev_pure_cascade["deepseek_calls"],
            fallback_calls=ev_pure_cascade["fallback_calls"],
        ),
        _summarize_row(
            "6a_oof_pure_routing",
            f"6a. Risk-Aware Pure Routing (OOF @{ev_oof_pure_route['qwen_route_pct']:.0f}% Qwen)",
            "CI Risk-Aware Routing",
            ev_oof_pure_route["pass_vec"],
            ev_oof_pure_route["avg_tokens_per_task"],
            ev_oof_pure_route["avg_usd_per_1k"],
            ev_oof_pure_route["avg_repair_usd_per_1k"],
            ev_oof_pure_route["avg_latency_sec"],
            qwen_calls=ev_oof_pure_route["qwen_calls"],
            ds_calls=ev_oof_pure_route["deepseek_calls"],
        ),
        _summarize_row(
            "6b_nested_pure_routing",
            f"6b. Risk-Aware Pure Routing (Nested-CV @{ev_nested_pure_route['qwen_route_pct']:.0f}% Qwen)",
            "CI Risk-Aware Routing",
            ev_nested_pure_route["pass_vec"],
            ev_nested_pure_route["avg_tokens_per_task"],
            ev_nested_pure_route["avg_usd_per_1k"],
            ev_nested_pure_route["avg_repair_usd_per_1k"],
            ev_nested_pure_route["avg_latency_sec"],
            qwen_calls=ev_nested_pure_route["qwen_calls"],
            ds_calls=ev_nested_pure_route["deepseek_calls"],
        ),
        _summarize_row(
            "6c_zeroshot_err_pure",
            f"6c. Zero-Shot Error-Type Pure Routing (Runtime→Qwen @{ev_zeroshot_err_pure['qwen_route_pct']:.0f}%)",
            "CI Zero-Shot Error-Guided",
            ev_zeroshot_err_pure["pass_vec"],
            ev_zeroshot_err_pure["avg_tokens_per_task"],
            ev_zeroshot_err_pure["avg_usd_per_1k"],
            ev_zeroshot_err_pure["avg_repair_usd_per_1k"],
            ev_zeroshot_err_pure["avg_latency_sec"],
            qwen_calls=ev_zeroshot_err_pure["qwen_calls"],
            ds_calls=ev_zeroshot_err_pure["deepseek_calls"],
        ),
        _summarize_row(
            "7a_oof_cascade",
            f"7a. Risk-Aware Cascade (OOF @{ev_oof_cascade['qwen_route_pct']:.0f}% Cascade)",
            "CI Risk-Aware Cascade",
            ev_oof_cascade["pass_vec"],
            ev_oof_cascade["avg_tokens_per_task"],
            ev_oof_cascade["avg_usd_per_1k"],
            ev_oof_cascade["avg_repair_usd_per_1k"],
            ev_oof_cascade["avg_latency_sec"],
            qwen_calls=ev_oof_cascade["qwen_calls"],
            ds_calls=ev_oof_cascade["deepseek_calls"],
            fallback_calls=ev_oof_cascade["fallback_calls"],
        ),
        _summarize_row(
            "7b_nested_cascade_cost",
            f"7b. Risk-Aware Cascade (Nested-CV Cost-Opt @{ev_nested_cascade['qwen_route_pct']:.0f}%)",
            "CI Risk-Aware Cascade",
            ev_nested_cascade["pass_vec"],
            ev_nested_cascade["avg_tokens_per_task"],
            ev_nested_cascade["avg_usd_per_1k"],
            ev_nested_cascade["avg_repair_usd_per_1k"],
            ev_nested_cascade["avg_latency_sec"],
            qwen_calls=ev_nested_cascade["qwen_calls"],
            ds_calls=ev_nested_cascade["deepseek_calls"],
            fallback_calls=ev_nested_cascade["fallback_calls"],
        ),
        _summarize_row(
            "7c_nested_cascade_max",
            f"7c. Risk-Aware Cascade (Nested-CV Max-Acc @{ev_nested_cascade_max['qwen_route_pct']:.0f}%)",
            "CI Risk-Aware Cascade",
            ev_nested_cascade_max["pass_vec"],
            ev_nested_cascade_max["avg_tokens_per_task"],
            ev_nested_cascade_max["avg_usd_per_1k"],
            ev_nested_cascade_max["avg_repair_usd_per_1k"],
            ev_nested_cascade_max["avg_latency_sec"],
            qwen_calls=ev_nested_cascade_max["qwen_calls"],
            ds_calls=ev_nested_cascade_max["deepseek_calls"],
            fallback_calls=ev_nested_cascade_max["fallback_calls"],
        ),
        _summarize_row(
            "7d_zeroshot_err_cascade",
            f"7d. Zero-Shot Error-Guided Cascade (Runtime→Qwen, Assert→DS @{ev_zeroshot_err_cascade['qwen_route_pct']:.0f}%)",
            "CI Zero-Shot Error-Guided",
            ev_zeroshot_err_cascade["pass_vec"],
            ev_zeroshot_err_cascade["avg_tokens_per_task"],
            ev_zeroshot_err_cascade["avg_usd_per_1k"],
            ev_zeroshot_err_cascade["avg_repair_usd_per_1k"],
            ev_zeroshot_err_cascade["avg_latency_sec"],
            qwen_calls=ev_zeroshot_err_cascade["qwen_calls"],
            ds_calls=ev_zeroshot_err_cascade["deepseek_calls"],
            fallback_calls=ev_zeroshot_err_cascade["fallback_calls"],
        ),
    ]

    # Optional Tier-3 DeepSeek ThinkLow if present
    if "tier3_evaluated" in df.columns and int(df["tier3_evaluated"].sum()) > 0:
        t3_pass = np.maximum(ev_pure_cascade["pass_vec"], df["tier3_repair_pass"].values.astype(int))
        t3_tok = ev_pure_cascade["tokens_vec"] + df["tier3_total_tokens"].values.astype(float)
        t3_usd = ev_pure_cascade["usd_vec"] + df["tier3_cost_usd"].values.astype(float)
        t3_rep_usd = ev_pure_cascade["repair_usd_vec"] + df["tier3_cost_usd"].values.astype(float)
        t3_lat = (
            ev_pure_cascade["latency_vec"]
            + df["tier3_latency_sec"].values.astype(float)
            + df["tier3_eval_sec"].values.astype(float)
        )
        rq1_rows.append(
            _summarize_row(
                "8_tier3_cascade",
                "8. 3-Tier Cascade (Qwen → DeepSeek → ThinkLow)",
                "CI 3-Tier Cascade",
                t3_pass,
                float(t3_tok.mean()),
                float(1000.0 * t3_usd.mean()),
                float(1000.0 * t3_rep_usd.mean()),
                float(t3_lat.mean()),
                qwen_calls=ev_pure_cascade["qwen_calls"],
                ds_calls=ev_pure_cascade["deepseek_calls"] + int(df["tier3_evaluated"].sum()),
                fallback_calls=ev_pure_cascade["fallback_calls"] + int(df["tier3_evaluated"].sum()),
            )
        )

    rq1_df = pd.DataFrame(rq1_rows)
    rq1_df.to_csv(out_dir / "b2_rq1_overall_vs_static.csv", index=False, encoding="utf-8-sig")

    # ------------------------------------------------------------------
    # Figure 1 (RQ1): Overall Pass@1 & Cost Comparison + Model Complementarity
    # ------------------------------------------------------------------
    _plot_rq1_comparison(rq1_df, fail_df, out_dir / "b2_rq1_pass_comparison.png", subset_label)

    # ------------------------------------------------------------------
    # RQ2: Error Taxonomy & Zero-Cost Feature Signal Analysis
    # ------------------------------------------------------------------
    tax_rows: list[dict[str, Any]] = []
    present_cats = [c for c in ERROR_CAT_ORDER if (fail_df["error_category"] == c).any()]
    for cat in present_cats:
        sub = fail_df[fail_df["error_category"] == cat]
        tax_rows.append(_taxonomy_row(cat, "Fine-Grained", sub))

    # Macro groups: Runtime Exceptions vs AssertionError
    tax_rows.append(_taxonomy_row("All Runtime / Timeout", "Macro Group", fail_df[fail_df["error_is_runtime"] == 1]))
    tax_rows.append(_taxonomy_row("All AssertionError", "Macro Group", fail_df[fail_df["error_is_assertion"] == 1]))
    tax_rows.append(_taxonomy_row("All Failed Tasks", "Overall", fail_df))

    tax_df = pd.DataFrame(tax_rows)
    tax_df.to_csv(out_dir / "b2_rq2_error_taxonomy.csv", index=False, encoding="utf-8-sig")

    # Feature discrimination signal for predicting Qwen repairability & DeepSeek-only rescue
    sig_rows: list[dict[str, Any]] = []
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
            pos = x_v[y_t == 1]
            neg = x_v[y_t == 0]
            p_mw = safe_mannwhitney(pos, neg)
            cd = cliffs_delta(pos, neg)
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
                    "cliffs_delta": round(cd, 4) if not np.isnan(cd) else np.nan,
                    "mannwhitney_p": round(p_mw, 4) if not np.isnan(p_mw) else np.nan,
                }
            )
    sig_df = pd.DataFrame(sig_rows)
    sig_df.to_csv(out_dir / "b2_rq2_feature_signal.csv", index=False, encoding="utf-8-sig")

    _plot_rq2_error_breakdown(tax_df, sig_df, auc_qwen_oof, out_dir / "b2_rq2_error_type_breakdown.png", subset_label)

    # ------------------------------------------------------------------
    # RQ3: Pareto Summary & Dual-Cost + Latency Frontier Figure
    # ------------------------------------------------------------------
    pareto_summary_df = rq1_df[
        [
            "strategy",
            "group",
            "passed_tasks",
            "pass_at_1_pct",
            "delta_vs_c0_pp",
            "mcnemar_p_vs_c0",
            "avg_tokens_per_task",
            "avg_usd_per_1k",
            "avg_repair_usd_per_1k",
            "avg_latency_sec",
            "qwen_calls",
            "deepseek_calls",
            "fallback_calls",
        ]
    ].copy()

    # Compute Pareto optimality flags on (avg_tokens_per_task, pass_at_1_pct) and (avg_usd_per_1k, pass_at_1_pct)
    for cost_col, flag_col in [
        ("avg_tokens_per_task", "pareto_optimal_tokens"),
        ("avg_usd_per_1k", "pareto_optimal_usd"),
        ("avg_latency_sec", "pareto_optimal_latency"),
    ]:
        is_opt = []
        for i in range(len(pareto_summary_df)):
            ci = pareto_summary_df.iloc[i][cost_col]
            pi = pareto_summary_df.iloc[i]["pass_at_1_pct"]
            dominated = False
            for j in range(len(pareto_summary_df)):
                if i == j:
                    continue
                cj = pareto_summary_df.iloc[j][cost_col]
                pj = pareto_summary_df.iloc[j]["pass_at_1_pct"]
                if (cj <= ci and pj >= pi) and (cj < ci or pj > pi):
                    dominated = True
                    break
            is_opt.append(not dominated)
        pareto_summary_df[flag_col] = is_opt

    pareto_summary_df.to_csv(out_dir / "b2_rq3_pareto_summary.csv", index=False, encoding="utf-8-sig")

    _plot_rq3_pareto(
        rq1_df=rq1_df,
        curve_pure=curve_pure_routing,
        curve_cascade=curve_cascade,
        mc_pure=mc_pure,
        mc_cascade=mc_cascade,
        nested_evals=nested_evals,
        out_path=out_dir / "b2_rq3_cascade_pareto.png",
        subset_label=subset_label,
    )

    # Return key metrics for sensitivity comparison
    return {
        "subset_label": subset_label,
        "n_tasks": n_all,
        "n_fail": n_fail,
        "auc_qwen_oof": auc_qwen_oof,
        "rq1_df": rq1_df,
        "tax_df": tax_df,
        "nested_df": nested_df,
    }


def _taxonomy_row(name: str, level: str, sub: pd.DataFrame) -> dict[str, Any]:
    n = len(sub)
    q_fix = int(sub["qwen_repaired"].sum())
    d_fix = int(sub["deepseek_repaired"].sum())
    u_fix = int(sub["union_repair_pass"].sum())
    both = int(sub["both_repaired"].sum())
    q_only = int(sub["qwen_only_repaired"].sum())
    d_only = int(sub["deepseek_only_repaired"].sum())
    q_usd_tot = float(sub["qwen_cost_usd"].sum())
    d_usd_tot = float(sub["deepseek_cost_usd"].sum())
    casc_usd_tot = float(
        (sub["qwen_cost_usd"] + np.where(sub["qwen_repaired"] == 1, 0.0, sub["deepseek_cost_usd"])).sum()
    )
    return {
        "error_category": name,
        "level": level,
        "n_failed": n,
        "qwen_fixed": q_fix,
        "qwen_fix_rate_pct": round(100.0 * q_fix / max(1, n), 2),
        "deepseek_fixed": d_fix,
        "deepseek_fix_rate_pct": round(100.0 * d_fix / max(1, n), 2),
        "union_fixed": u_fix,
        "union_fix_rate_pct": round(100.0 * u_fix / max(1, n), 2),
        "both_fixed": both,
        "qwen_only_fixed": q_only,
        "deepseek_only_fixed": d_only,
        "qwen_usd_per_fix": round(q_usd_tot / q_fix, 5) if q_fix > 0 else np.nan,
        "deepseek_usd_per_fix": round(d_usd_tot / d_fix, 5) if d_fix > 0 else np.nan,
        "cascade_usd_per_fix": round(casc_usd_tot / u_fix, 5) if u_fix > 0 else np.nan,
        "qwen_avg_tokens": round(float(sub["qwen_total_tokens"].mean()), 1) if n else 0.0,
        "deepseek_avg_tokens": round(float(sub["deepseek_total_tokens"].mean()), 1) if n else 0.0,
    }


def _plot_rq1_comparison(
    rq1_df: pd.DataFrame,
    fail_df: pd.DataFrame,
    out_path: Path,
    subset_label: str,
) -> None:
    """Two-panel 300 DPI RQ1 figure: (a) 7-strategy Pass@1 & USD/1K; (b) Qwen vs DeepSeek rescue Venn/breakdown."""
    # Select 7 clean headline strategies for the bar chart (avoid cluttering with duplicates)
    wanted_prefixes = [
        "1. Never-Repair",
        "2a. Static Review:",
        "2b. Static Review Best:",
        "3. Always-Qwen-Repair",
        "4. Always-DeepSeek-Repair",
        "5. Pure Cascade",
        "6b. Risk-Aware Pure Routing (Nested-CV",
        "7b. Risk-Aware Cascade (Nested-CV Cost-Opt",
    ]
    sel_rows = []
    short_names = [
        "Never-Repair\n(DeepSeek C0)",
        "Static Review\n(DS→DS Always)",
        "Static Best\n(A2 Weighted-Z)",
        "Always-Qwen\nCI Repair",
        "Always-DeepSeek\nCI Repair",
        "Pure Cascade\n(Qwen→Test→DS)",
        "Risk-Aware\nPure Routing\n(Nested-CV)",
        "Risk-Aware\nCascade\n(Nested-CV)",
    ]
    colors = [
        "#6C757D",
        "#9E9E9E",
        "#B0BEC5",
        "#4C78A8",
        "#F58518",
        "#2CA02C",
        "#9467BD",
        "#D62728",
    ]
    for pref in wanted_prefixes:
        m = rq1_df[rq1_df["strategy"].str.startswith(pref)]
        if len(m) > 0:
            sel_rows.append(m.iloc[0])
    plot_df = pd.DataFrame(sel_rows).reset_index(drop=True)

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(16.5, 5.8), gridspec_kw={"width_ratios": [2.25, 1.0]}
    )

    x = np.arange(len(plot_df))
    bars = ax1.bar(
        x,
        plot_df["pass_at_1_pct"].values,
        width=0.62,
        color=colors[: len(plot_df)],
        edgecolor="#222222",
        linewidth=0.9,
        zorder=3,
    )

    c0_pct = float(plot_df.iloc[0]["pass_at_1_pct"])
    ax1.axhline(c0_pct, color="#333333", linestyle="--", linewidth=1.1, alpha=0.75, zorder=2)

    ymax = float(plot_df["pass_at_1_pct"].max()) + 16.0
    ax1.set_ylim(0, ymax)

    for i, bar in enumerate(bars):
        row = plot_df.iloc[i]
        h = bar.get_height()
        delta = float(row["delta_vs_c0_pp"])
        pval = float(row["mcnemar_p_vs_c0"])
        stars = _sig_stars(pval)
        usd = float(row["avg_usd_per_1k"])
        passed = int(row["passed_tasks"])
        n_tot = int(row["n_tasks"])

        # Top annotation: Pass@1 + significance stars
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            h + 1.1,
            f"{h:.1f}%{stars}\n({passed}/{n_tot})",
            ha="center",
            va="bottom",
            fontsize=8.6,
            fontweight="bold",
            color="#111111",
        )
        # Delta line above Pass@1 (skip Never-Repair)
        if i > 0:
            d_color = "#1B7837" if delta > 0 else "#B2182B"
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                h + 7.2,
                f"{delta:+.1f} pp",
                ha="center",
                va="bottom",
                fontsize=8.3,
                fontweight="bold",
                color=d_color,
            )
        # Inside bar near bottom: USD/1K cost badge
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            2.2,
            f"${usd:.2f}/1K",
            ha="center",
            va="bottom",
            fontsize=8.0,
            fontweight="bold",
            color="white" if h > 12 else "#222222",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#000000", alpha=0.42, edgecolor="none"),
        )

    ax1.set_xticks(x)
    ax1.set_xticklabels(short_names[: len(plot_df)], fontsize=8.5)
    ax1.set_ylabel("Pass@1 Accuracy (%)", fontsize=10.5, fontweight="bold")
    ax1.set_title(
        f"(a) Static Blind Review vs. CI Execution-Guided Repair & Cascade ({subset_label})",
        fontsize=11.3,
        fontweight="bold",
        pad=12,
    )
    ax1.grid(axis="y", linestyle=":", alpha=0.6, zorder=0)

    # Panel (b): Complementarity breakdown across failed C0 tasks
    n_fail = len(fail_df)
    both = int(fail_df["both_repaired"].sum())
    q_only = int(fail_df["qwen_only_repaired"].sum())
    d_only = int(fail_df["deepseek_only_repaired"].sum())
    neither = int(fail_df["neither_repaired"].sum())

    cats = ["Both Fixed\n(Qwen & DS)", "Qwen-Only\nFixed", "DeepSeek-Only\nFixed", "Neither\nFixed"]
    vals = [both, q_only, d_only, neither]
    c_bars = ["#2CA02C", "#4C78A8", "#F58518", "#9E9E9E"]
    y_pos = np.arange(len(cats))
    hbars = ax2.barh(y_pos, vals, color=c_bars, edgecolor="#222222", linewidth=0.9, height=0.58, zorder=3)
    ax2.invert_yaxis()
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(cats, fontsize=9.2, fontweight="bold")
    ax2.set_xlim(0, max(vals) * 1.32 + 3)
    ax2.set_xlabel(f"Number of Failed C0 Tasks (Total = {n_fail})", fontsize=10.0, fontweight="bold")
    ax2.set_title("(b) Model Repair Complementarity", fontsize=11.3, fontweight="bold", pad=12)
    ax2.grid(axis="x", linestyle=":", alpha=0.6, zorder=0)

    for bar, v in zip(hbars, vals):
        pct = 100.0 * v / max(1, n_fail)
        ax2.text(
            v + max(vals) * 0.03,
            bar.get_y() + bar.get_height() / 2,
            f"{v} ({pct:.1f}%)",
            va="center",
            ha="left",
            fontsize=9.3,
            fontweight="bold",
        )

    union_n = both + q_only + d_only
    ax2.text(
        0.97,
        0.95,
        f"Total Rescued (Union): {union_n}/{n_fail} ({100.0 * union_n / max(1, n_fail):.1f}%)\n"
        f"Qwen alone: {both + q_only}/{n_fail} | DeepSeek alone: {both + d_only}/{n_fail}",
        transform=ax2.transAxes,
        ha="right",
        va="top",
        fontsize=8.5,
        bbox=dict(boxstyle="round,pad=0.38", facecolor="#F8F9FA", edgecolor="#BBBBBB"),
    )

    fig.suptitle(
        f"RQ1: CI Execution Feedback Breaks the Static Blind-Review Ceiling ({subset_label}; * p<0.05, ** p<0.01, *** p<0.001 vs. C0)",
        fontsize=12.6,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def _plot_rq2_error_breakdown(
    tax_df: pd.DataFrame,
    sig_df: pd.DataFrame,
    auc_qwen_oof: float,
    out_path: Path,
    subset_label: str,
) -> None:
    """Two-panel 300 DPI RQ2 figure: (a) Fix rate & USD/fix by error category; (b) Zero-cost feature correlation with Qwen fixability."""
    fine = tax_df[tax_df["level"] == "Fine-Grained"].copy()
    fine = fine.sort_values("n_failed", ascending=False).reset_index(drop=True)

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(16.5, 6.0), gridspec_kw={"width_ratios": [1.35, 1.0]}
    )

    x = np.arange(len(fine))
    w = 0.26
    b_q = ax1.bar(x - w, fine["qwen_fix_rate_pct"], w, label="Qwen CI Repair", color="#4C78A8", edgecolor="#222222", lw=0.8, zorder=3)
    b_d = ax1.bar(x, fine["deepseek_fix_rate_pct"], w, label="DeepSeek CI Repair", color="#F58518", edgecolor="#222222", lw=0.8, zorder=3)
    b_u = ax1.bar(x + w, fine["union_fix_rate_pct"], w, label="Cascade Union (Qwen→DS)", color="#2CA02C", edgecolor="#222222", lw=0.8, zorder=3)

    top_bar = float(fine["union_fix_rate_pct"].max())
    ax1.set_ylim(0, max(50.0, top_bar + 18.0))

    for idx_b, bars in enumerate((b_q, b_d, b_u)):
        for bar in bars:
            h = bar.get_height()
            if h > 0:
                ax1.text(
                    bar.get_x() + bar.get_width() / 2,
                    h + (0.9 if idx_b != 1 else 2.6 if h > 20 else 0.9),
                    f"{h:.0f}%",
                    ha="center",
                    va="bottom",
                    fontsize=7.2,
                    fontweight="bold",
                )

    xlabels = [f"{r['error_category']}\n(n={int(r['n_failed'])})" for _, r in fine.iterrows()]
    ax1.set_xticks(x)
    ax1.set_xticklabels(xlabels, fontsize=8.4)
    ax1.set_ylabel("Repair Success Rate on Failed C0 (%)", fontsize=10.2, fontweight="bold")
    ax1.set_title("(a) Repair Rate by CI Error Category: Qwen vs. DeepSeek vs. Cascade", fontsize=11.0, fontweight="bold", pad=10)
    ax1.legend(frameon=True, loc="upper right", fontsize=8.8)
    ax1.grid(axis="y", linestyle=":", alpha=0.6, zorder=0)

    # Annotate Macro comparison (Runtime vs AssertionError) box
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

    # Panel (b): Spearman correlation of zero-cost features with Qwen Repairability
    q_sig = sig_df[sig_df["target"] == "Qwen Repair Success (1 vs 0)"].dropna(subset=["spearman_rho"]).copy()
    q_sig = q_sig.sort_values("spearman_rho", ascending=True).reset_index(drop=True)

    y_pos = np.arange(len(q_sig))
    bar_colors = ["#2CA02C" if v >= 0 else "#D62728" for v in q_sig["spearman_rho"]]
    ax2.barh(y_pos, q_sig["spearman_rho"], color=bar_colors, edgecolor="#222222", lw=0.75, height=0.62, zorder=3)
    ax2.axvline(0.0, color="#333333", linewidth=1.0, zorder=2)

    lim = max(0.35, float(np.nanmax(np.abs(q_sig["spearman_rho"]))) + 0.14)
    ax2.set_xlim(-lim, lim)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(
        [
            f"{r['feature_label']} [{'S' if r['feature_group']=='Static Code' else 'E'}]"
            for _, r in q_sig.iterrows()
        ],
        fontsize=8.4,
    )
    for idx_r, r in q_sig.iterrows():
        rho = float(r["spearman_rho"])
        stars = _sig_stars(float(r["spearman_p"]))
        offset = 0.015 if rho >= 0 else -0.015
        ha = "left" if rho >= 0 else "right"
        ax2.text(
            rho + offset,
            idx_r,
            f"{rho:+.2f}{stars}",
            va="center",
            ha=ha,
            fontsize=8.1,
            fontweight="bold",
        )

    ax2.set_xlabel("Spearman ρ with Qwen CI Repair Success", fontsize=10.0, fontweight="bold")
    ax2.set_title(
        f"(b) Zero-Cost Feature Signal ([S]=Static, [E]=Error; OOF AUC={auc_qwen_oof:.3f})",
        fontsize=10.6,
        fontweight="bold",
        pad=10,
    )
    ax2.grid(axis="x", linestyle=":", alpha=0.6, zorder=0)

    fig.suptitle(
        f"RQ2: Failure Taxonomy & Zero-Cost Risk Features for Qwen vs. DeepSeek Repairability ({subset_label})",
        fontsize=12.6,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def _plot_rq3_pareto(
    rq1_df: pd.DataFrame,
    curve_pure: pd.DataFrame,
    curve_cascade: pd.DataFrame,
    mc_pure: pd.DataFrame,
    mc_cascade: pd.DataFrame,
    nested_evals: dict[str, dict[str, Any]],
    out_path: Path,
    subset_label: str,
) -> None:
    """Three-panel 300 DPI RQ3 Pareto figure: (a) Weighted USD/1K; (b) Avg Tokens/task; (c) Avg Workflow Latency (s)."""
    fig, axes = plt.subplots(1, 3, figsize=(18.5, 5.6))

    panel_specs = [
        ("avg_usd_per_1k", "usd_mean", "Weighted API Cost (USD per 1K Tasks)", "(a) Economic Cost Pareto Frontier (USD/1K)"),
        ("avg_tokens_per_task", "tokens_mean", "Average Total Tokens per Task (C0 + Repair)", "(b) Token Budget Pareto Frontier"),
        ("avg_latency_sec", "latency_mean", "Average End-to-End Latency per Task (sec)", "(c) Latency Pareto Frontier"),
    ]

    # Lookup static/baseline anchor points from rq1_df
    def _row_by_prefix(pref: str) -> pd.Series:
        return rq1_df[rq1_df["strategy"].str.startswith(pref)].iloc[0]

    r_never = _row_by_prefix("1. Never-Repair")
    r_st_ds = _row_by_prefix("2a. Static Review:")
    r_st_best = _row_by_prefix("2b. Static Review Best:")
    r_qwen = _row_by_prefix("3. Always-Qwen-Repair")
    r_ds = _row_by_prefix("4. Always-DeepSeek-Repair")
    r_pcasc = _row_by_prefix("5. Pure Cascade")
    r_zerr_p = _row_by_prefix("6c. Zero-Shot Error-Type Pure Routing")
    r_zerr_c = _row_by_prefix("7d. Zero-Shot Error-Guided Cascade")
    ev_nc_cost = nested_evals["Nested-CV Risk-Aware Cascade (Cost-Opt)"]
    ev_nc_max = nested_evals["Nested-CV Risk-Aware Cascade (Max-Acc)"]
    ev_np_bal = nested_evals["Nested-CV Risk-Aware Pure Routing (Balanced)"]

    for panel_idx, (ax, (col, mc_col, xlabel, title)) in enumerate(zip(axes, panel_specs)):
        # 1. Random 100x MC baselines with 95% CI bands
        ax.plot(
            mc_cascade[mc_col],
            mc_cascade["pass_mean"],
            color="#888888",
            linestyle=":",
            linewidth=1.5,
            label="Random Cascade (100× MC)",
            zorder=2,
        )
        ax.fill_between(
            mc_cascade[mc_col],
            mc_cascade["pass_ci_lo"],
            mc_cascade["pass_ci_hi"],
            color="#BBBBBB",
            alpha=0.22,
            zorder=1,
        )
        ax.plot(
            mc_pure[mc_col],
            mc_pure["pass_mean"],
            color="#A0A0A0",
            linestyle="--",
            linewidth=1.2,
            alpha=0.75,
            label="Random Pure Routing (100× MC)",
            zorder=2,
        )

        # 2. OOF Risk-Aware Pure Routing & Risk-Aware Cascade curves
        ax.plot(
            curve_pure[col],
            curve_pure["pass_at_1_pct"],
            color="#9467BD",
            linewidth=2.0,
            alpha=0.88,
            label="Risk-Aware Pure Routing (OOF)",
            zorder=4,
        )
        ax.plot(
            curve_cascade[col],
            curve_cascade["pass_at_1_pct"],
            color="#D62728",
            linewidth=2.4,
            label="Risk-Aware Cascade (OOF)",
            zorder=5,
        )

        # 3. Key anchor scatter points
        ax.scatter(r_never[col], r_never["pass_at_1_pct"], s=95, marker="s", color="#444444", edgecolor="white", lw=0.8, zorder=7, label="Never-Repair (DS C0)")
        ax.scatter(r_st_ds[col], r_st_ds["pass_at_1_pct"], s=85, marker="X", color="#7F7F7F", edgecolor="white", lw=0.7, zorder=7, label="Static Review (DS→DS)")
        ax.scatter(r_st_best[col], r_st_best["pass_at_1_pct"], s=85, marker="P", color="#607D8B", edgecolor="white", lw=0.7, zorder=7, label="Static Best (A2 Weighted-Z)")
        ax.scatter(r_qwen[col], r_qwen["pass_at_1_pct"], s=110, marker="o", color="#4C78A8", edgecolor="black", lw=0.9, zorder=8, label="Always-Qwen CI Repair")
        ax.scatter(r_ds[col], r_ds["pass_at_1_pct"], s=110, marker="^", color="#F58518", edgecolor="black", lw=0.9, zorder=8, label="Always-DeepSeek CI Repair")
        ax.scatter(r_pcasc[col], r_pcasc["pass_at_1_pct"], s=125, marker="D", color="#2CA02C", edgecolor="black", lw=0.9, zorder=9, label="Pure Cascade (Qwen→Test→DS)")
        ax.scatter(r_zerr_c[col], r_zerr_c["pass_at_1_pct"], s=115, marker="p", color="#17BECF", edgecolor="black", lw=0.85, zorder=9, label="Zero-Shot Error-Guided Cascade")

        # Nested-CV strictly leak-free stars
        ax.scatter(
            ev_nc_cost[col],
            ev_nc_cost["pass_at_1_pct"],
            s=220,
            marker="*",
            color="#D62728",
            edgecolor="black",
            lw=0.9,
            zorder=10,
            label="Nested-CV Cascade (Cost-Opt)",
        )
        ax.scatter(
            ev_np_bal[col],
            ev_np_bal["pass_at_1_pct"],
            s=115,
            marker="v",
            color="#9467BD",
            edgecolor="black",
            lw=0.8,
            zorder=9,
            label="Nested-CV Pure Routing",
        )

        # Clean non-overlapping callouts tuned per panel
        y_span = max(8.0, float(curve_cascade["pass_at_1_pct"].max() - r_never["pass_at_1_pct"]))
        ax.annotate(
            f"C0 ({r_never['pass_at_1_pct']:.1f}%)",
            (r_never[col], r_never["pass_at_1_pct"]),
            xytext=(7, -12),
            textcoords="offset points",
            fontsize=7.6,
            fontweight="bold",
            color="#333333",
        )
        ax.annotate(
            f"Static Best ({r_st_best['pass_at_1_pct']:.1f}%)",
            (r_st_best[col], r_st_best["pass_at_1_pct"]),
            xytext=(-78, 8),
            textcoords="offset points",
            fontsize=7.4,
            fontweight="bold",
            color="#455A64",
        )
        ax.annotate(
            f"Qwen ({r_qwen['pass_at_1_pct']:.1f}%)",
            (r_qwen[col], r_qwen["pass_at_1_pct"]),
            xytext=(8, -13),
            textcoords="offset points",
            fontsize=7.6,
            fontweight="bold",
            color="#2B5B84",
        )
        ax.annotate(
            f"DS ({r_ds['pass_at_1_pct']:.1f}%)",
            (r_ds[col], r_ds["pass_at_1_pct"]),
            xytext=(8, -15) if panel_idx == 0 else (-55, -16),
            textcoords="offset points",
            fontsize=7.6,
            fontweight="bold",
            color="#B85D00",
        )
        ax.annotate(
            f"Pure Cascade ({r_pcasc['pass_at_1_pct']:.1f}%)",
            (r_pcasc[col], r_pcasc["pass_at_1_pct"]),
            xytext=(8, 6) if panel_idx != 1 else (-90, 9),
            textcoords="offset points",
            fontsize=7.6,
            fontweight="bold",
            color="#1B7837",
        )
        ax.annotate(
            f"Nested-CV ({ev_nc_cost['pass_at_1_pct']:.1f}%)",
            (ev_nc_cost[col], ev_nc_cost["pass_at_1_pct"]),
            xytext=(-86, 12) if panel_idx == 0 else (-20, -24),
            textcoords="offset points",
            fontsize=7.5,
            fontweight="bold",
            color="#B2182B",
            arrowprops=dict(arrowstyle="->", color="#B2182B", lw=0.8),
        )

        ax.set_xlabel(xlabel, fontsize=9.8, fontweight="bold")
        ax.set_title(title, fontsize=10.6, fontweight="bold", pad=10)
        ax.grid(True, linestyle=":", alpha=0.6)
        ax.set_ylim(
            max(20.0, float(r_never["pass_at_1_pct"]) - 4.0),
            float(curve_cascade["pass_at_1_pct"].max()) + max(5.5, y_span * 0.26),
        )

    axes[0].set_ylabel("Pass@1 Accuracy (%)", fontsize=10.5, fontweight="bold")

    # Shared compact legend below panels so zero overlap inside plot areas
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.14),
        ncol=5,
        frameon=True,
        fontsize=8.3,
    )
    fig.suptitle(
        f"RQ3: Multi-Objective Pareto Frontier (USD, Tokens & Latency) — Risk-Aware Cascade Routing ({subset_label})",
        fontsize=12.8,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


# ==============================================================================
# Case Studies Generator (`b2_case_studies.md`)
# ==============================================================================


def generate_b2_case_studies(df: pd.DataFrame, out_path: Path) -> None:
    """Generate `b2_case_studies.md` covering the 3 canonical Phase 3 contrast scenarios."""
    c0_map = {str(r["task_id"]): r for r in load_jsonl(DATA_DIR / "raw_c0_deepseek.jsonl") if r.get("task_id")}
    c1_ds_map = {str(r["task_id"]): r for r in load_jsonl(DATA_DIR / "raw_c1_deepseek.jsonl") if r.get("task_id")}
    ev_ds_map = {str(r["task_id"]): r for r in load_jsonl(DATA_DIR / "eval_deepseek.jsonl") if r.get("task_id")}
    q_rep_map = {str(r["task_id"]): r for r in load_jsonl(DATA_DIR / "repair_b2_qwen.jsonl") if r.get("task_id")}
    q_ev_map = {str(r["task_id"]): r for r in load_jsonl(DATA_DIR / "eval_b2_qwen.jsonl") if r.get("task_id")}
    d_rep_map = {str(r["task_id"]): r for r in load_jsonl(DATA_DIR / "repair_b2_deepseek.jsonl") if r.get("task_id")}
    d_ev_map = {str(r["task_id"]): r for r in load_jsonl(DATA_DIR / "eval_b2_deepseek.jsonl") if r.get("task_id")}

    # Also check Phase 2 A2 ThinkLow static review outcomes
    a2_csv = DATA_DIR / "dataset_deepseek_thinklow.csv"
    a2_pass_map: dict[str, int] = {}
    if a2_csv.exists():
        a2_df = pd.read_csv(a2_csv)
        a2_pass_map = dict(zip(a2_df["task_id"].astype(str), a2_df["r1_pass"].astype(int)))

    fails = df[df["needs_repair"] == 1].copy()

    def _make_diff(old_code: str, new_code: str, old_name: str, new_name: str, max_lines: int = 55) -> str:
        lines = list(
            difflib.unified_diff(
                old_code.strip().splitlines(),
                new_code.strip().splitlines(),
                fromfile=old_name,
                tofile=new_name,
                lineterm="",
                n=2,
            )
        )
        if len(lines) > max_lines:
            lines = lines[:max_lines] + [f"... ({len(lines) - max_lines} more diff lines truncated)"]
        return "\n".join(lines) if lines else "(No code changes)"

    # Case 1: Qwen fast low-cost rescue on a runtime/local exception (prefer runtime error, low tokens)
    c1_cand = fails[(fails["qwen_repaired"] == 1) & (fails["error_is_runtime"] == 1)].sort_values("qwen_cost_usd")
    if len(c1_cand) == 0:
        c1_cand = fails[fails["qwen_repaired"] == 1].sort_values("qwen_cost_usd")
    case1_row = c1_cand.iloc[0] if len(c1_cand) > 0 else None

    # Case 2: Qwen failed -> DeepSeek cascade rescue on a deep AssertionError (prefer higher complexity)
    used_ids: set[str] = {str(case1_row["task_id"])} if case1_row is not None else set()
    c2_cand = fails[
        (fails["deepseek_only_repaired"] == 1)
        & (fails["error_category"] == "AssertionError")
        & (~fails["task_id"].isin(used_ids))
    ].sort_values(["cyclomatic_complexity", "loc"], ascending=False)
    if len(c2_cand) == 0:
        c2_cand = fails[(fails["deepseek_only_repaired"] == 1) & (~fails["task_id"].isin(used_ids))].sort_values(
            "cyclomatic_complexity", ascending=False
        )
    case2_row = c2_cand.iloc[0] if len(c2_cand) > 0 else None
    if case2_row is not None:
        used_ids.add(str(case2_row["task_id"]))

    # Case 3: Static blind review (both DeepSeek→DeepSeek AND A2 ThinkLow) failed, but CI repair succeeded
    fails["a2_static_pass"] = fails["task_id"].map(lambda x: a2_pass_map.get(str(x), 0))
    c3_cand = fails[
        (fails["static_deepseek_r1_pass"] == 0)
        & (fails["a2_static_pass"] == 0)
        & (fails["both_repaired"] == 1)
        & (~fails["task_id"].isin(used_ids))
    ].sort_values("cyclomatic_complexity", ascending=False)
    if len(c3_cand) == 0:
        c3_cand = fails[
            (fails["static_deepseek_r1_pass"] == 0)
            & (fails["union_repair_pass"] == 1)
            & (~fails["task_id"].isin(used_ids))
        ].sort_values("cyclomatic_complexity", ascending=False)
    case3_row = c3_cand.iloc[0] if len(c3_cand) > 0 else None

    md_lines: list[str] = [
        "# Phase 3 (B2) Qualitative Case Studies: CI Execution-Guided Cascade Repair",
        "",
        "This document contrasts three representative BigCodeBench-Hard tasks illustrating why "
        "CI execution feedback breaks the static blind-review ceiling and how Risk-Aware Cascade "
        "Routing balances accuracy, token cost, and USD spend.",
        "",
    ]

    # Render Case 1
    if case1_row is not None:
        tid = str(case1_row["task_id"])
        qr = q_rep_map[tid]
        dr = d_rep_map[tid]
        c0_code = c0_map[tid]["extracted_code"]
        q_code = qr["extracted_code"]
        md_lines += [
            f"## Case 1: Lightweight Qwen Fast Rescue on Local Runtime Exception (`{tid}`)",
            "",
            f"- **Initial C0 Failure**: `{case1_row['error_category']}` (`{case1_row['exception_type']}`) "
            f"in `{case1_row['failed_test_name']}` | Static Complexity: CC={int(case1_row['cyclomatic_complexity'])}, "
            f"LOC={int(case1_row['loc'])}, AST Depth={int(case1_row['ast_max_depth'])}",
            f"- **Qwen CI Repair**: **PASS** | Tokens={int(case1_row['qwen_total_tokens'])} "
            f"| Cost=`${case1_row['qwen_cost_usd']:.5f}` | Latency={case1_row['qwen_latency_sec']:.2f}s "
            f"+ Sandbox {case1_row['qwen_eval_sec']:.2f}s",
            f"- **Cascade Savings vs. Always-DeepSeek**: Avoided DeepSeek call "
            f"({int(case1_row['deepseek_total_tokens'])} tok, `${case1_row['deepseek_cost_usd']:.5f}`, "
            f"{case1_row['deepseek_latency_sec']:.2f}s) -> saved "
            f"**{100.0 * (1.0 - case1_row['qwen_cost_usd'] / max(1e-9, case1_row['deepseek_cost_usd'])):.1f}%** repair USD.",
            "",
            "**Cleaned CI Traceback fed to Qwen:**",
            "```text",
            qr.get("cleaned_traceback", "").strip(),
            "```",
            "",
            "**Unified Diff (DeepSeek C0 → Qwen CI Repair [PASS]):**",
            "```diff",
            _make_diff(c0_code, q_code, f"{tid}_c0_deepseek.py", f"{tid}_repair_qwen.py"),
            "```",
            "",
        ]

    # Render Case 2
    if case2_row is not None:
        tid = str(case2_row["task_id"])
        qr = q_rep_map[tid]
        qe = q_ev_map[tid]
        dr = d_rep_map[tid]
        c0_code = c0_map[tid]["extracted_code"]
        d_code = dr["extracted_code"]
        md_lines += [
            f"## Case 2: Qwen Failure Escalated & Rescued by DeepSeek Cascade (`{tid}`)",
            "",
            f"- **Initial C0 Failure**: `{case2_row['error_category']}` (`{case2_row['exception_type']}`) "
            f"in `{case2_row['failed_test_name']}` | Static Complexity: CC={int(case2_row['cyclomatic_complexity'])}, "
            f"LOC={int(case2_row['loc'])}, AST Depth={int(case2_row['ast_max_depth'])}, "
            f"External APIs={int(case2_row['external_api_calls'])}",
            f"- **Qwen CI Repair**: **FAIL** (`{qe.get('repair_status', 'fail')}`) — "
            f"Tokens={int(case2_row['qwen_total_tokens'])}, Cost=`${case2_row['qwen_cost_usd']:.5f}`",
            f"- **DeepSeek CI Repair**: **PASS** — "
            f"Tokens={int(case2_row['deepseek_total_tokens'])}, Cost=`${case2_row['deepseek_cost_usd']:.5f}`, "
            f"Latency={case2_row['deepseek_latency_sec']:.2f}s",
            f"- **Routing Takeaway**: Deep logical `{case2_row['error_category']}` in high-complexity code "
            f"benefits from either DeepSeek fallback in Pure Cascade or direct DeepSeek routing in Risk-Aware Cascade.",
            "",
            "**Initial CI Traceback:**",
            "```text",
            dr.get("cleaned_traceback", "").strip(),
            "```",
            "",
            "**Why Qwen Still Failed (Post-Qwen Sandbox Error Tail):**",
            "```text",
            (qe.get("repair_error", "") or "")[-400:].strip(),
            "```",
            "",
            "**Unified Diff (DeepSeek C0 → DeepSeek CI Repair [PASS]):**",
            "```diff",
            _make_diff(c0_code, d_code, f"{tid}_c0_deepseek.py", f"{tid}_repair_deepseek.py"),
            "```",
            "",
        ]

    # Render Case 3
    if case3_row is not None:
        tid = str(case3_row["task_id"])
        c0_code = c0_map[tid]["extracted_code"]
        c1_static_code = c1_ds_map[tid]["extracted_code"] if tid in c1_ds_map else c0_code
        use_q = int(case3_row["qwen_repaired"]) == 1
        rep_rec = q_rep_map[tid] if use_q else d_rep_map[tid]
        rep_label = "Qwen CI Repair" if use_q else "DeepSeek CI Repair"
        rep_code = rep_rec["extracted_code"]
        md_lines += [
            f"## Case 3: Static Blind Review Failed (Both Phase 1 & A2 ThinkLow) → CI Feedback Succeeded (`{tid}`)",
            "",
            f"- **Initial C0 Failure**: `{case3_row['error_category']}` in `{case3_row['failed_test_name']}` "
            f"| Static Complexity: CC={int(case3_row['cyclomatic_complexity'])}, LOC={int(case3_row['loc'])}",
            f"- **Phase 1 Static Review (`DeepSeek→DeepSeek`)**: **FAIL** (blind to runtime spec mismatch)",
            f"- **Phase 2 Slow-Thinking Static Review (`A2 ThinkLow`)**: **FAIL** (despite thousands of reasoning tokens)",
            f"- **Phase 3 CI Execution-Guided Repair**: **PASS** (Qwen={'PASS' if case3_row['qwen_repaired'] else 'FAIL'}, "
            f"DeepSeek={'PASS' if case3_row['deepseek_repaired'] else 'FAIL'}; Qwen cost=`${case3_row['qwen_cost_usd']:.5f}`, "
            f"DeepSeek cost=`${case3_row['deepseek_cost_usd']:.5f}`)",
            "",
            "**CI Traceback that pinpointed the bug immediately:**",
            "```text",
            rep_rec.get("cleaned_traceback", "").strip(),
            "```",
            "",
            "**Diff A — Blind Static Self-Review (C0 → Static C1 [STILL FAIL]):**",
            "```diff",
            _make_diff(c0_code, c1_static_code, f"{tid}_c0.py", f"{tid}_static_c1_fail.py", max_lines=35),
            "```",
            "",
            f"**Diff B — CI Execution-Guided Repair (C0 → {rep_label} [PASS]):**",
            "```diff",
            _make_diff(c0_code, rep_code, f"{tid}_c0.py", f"{tid}_ci_repair_pass.py", max_lines=45),
            "```",
            "",
        ]

    out_path.write_text("\n".join(md_lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 08 (Phase 3 / B2): Cascade routing analysis, Nested CV, and 300 DPI plots."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DATA_DIR / "dataset_b2_repair.csv",
        help="Input wide B2 dataset CSV (default: data/dataset_b2_repair.csv).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=B2_RESULTS_DIR,
        help="Output directory (default: results/b2_cascade).",
    )
    parser.add_argument(
        "--clean-subset",
        action="store_true",
        help="Also run full robustness analysis on Windows-compatible canonical clean subset (~131 tasks).",
    )
    parser.add_argument(
        "--canonical-eval",
        type=Path,
        default=DATA_DIR / "canonical_eval.jsonl",
        help="Path to canonical_eval.jsonl for --clean-subset.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    configure_plot_style()

    if not args.dataset.exists():
        raise FileNotFoundError(
            f"Wide B2 dataset not found: {args.dataset}. Run src/07_eval_repair.py --build-dataset first."
        )

    df_full = pd.read_csv(args.dataset)
    print(f"[08_analyze_cascade_b2] Loaded {len(df_full)} tasks ({int(df_full['needs_repair'].sum())} failed C0) from {args.dataset}")

    full_res = run_b2_analysis_for_subset(df_full, args.output_dir, subset_label=f"Full {len(df_full)} Tasks")
    generate_b2_case_studies(df_full, args.output_dir / "b2_case_studies.md")
    print(f"[08_analyze_cascade_b2] Saved Full ({len(df_full)}) tables, 300 DPI plots, and case studies to: {args.output_dir}")

    if args.clean_subset:
        clean_ids = load_clean_subset_ids(args.canonical_eval)
        df_clean = df_full[df_full["task_id"].isin(clean_ids)].reset_index(drop=True)
        clean_dir = args.output_dir / "clean_subset"
        clean_res = run_b2_analysis_for_subset(
            df_clean, clean_dir, subset_label=f"Clean Subset {len(df_clean)} Tasks"
        )
        generate_b2_case_studies(df_clean, clean_dir / "b2_case_studies.md")

        # Side-by-side Full vs Clean sensitivity summary aligned by canonical strategy_key
        f_df = full_res["rq1_df"][["strategy_key", "strategy", "qwen_route_pct", "pass_at_1_pct", "delta_vs_c0_pp", "mcnemar_p_vs_c0", "avg_tokens_per_task", "avg_usd_per_1k"]].copy()
        c_df = clean_res["rq1_df"][["strategy_key", "qwen_route_pct", "pass_at_1_pct", "delta_vs_c0_pp", "mcnemar_p_vs_c0", "avg_tokens_per_task", "avg_usd_per_1k"]].copy()
        sens = pd.merge(
            f_df,
            c_df,
            on="strategy_key",
            how="left",
            suffixes=("_full", "_clean"),
        )
        sens.to_csv(args.output_dir / "b2_sensitivity_full_vs_clean.csv", index=False, encoding="utf-8-sig")
        print(f"[08_analyze_cascade_b2] Saved Clean Subset ({len(df_clean)}) analysis to: {clean_dir}")

    # Console headline summary
    print("\n=== Phase 3 (B2) Full-Set Headline Results ===")
    cols = ["strategy", "passed_tasks", "pass_at_1_pct", "delta_vs_c0_pp", "mcnemar_p_vs_c0", "avg_tokens_per_task", "avg_usd_per_1k", "avg_latency_sec"]
    print(full_res["rq1_df"][cols].to_string(index=False))
    print(f"\nOOF Qwen Repairability ROC-AUC: {full_res['auc_qwen_oof']:.4f}")
    print("\n=== Nested-CV Strictly Leak-Free Results ===")
    print(full_res["nested_df"].to_string(index=False))


if __name__ == "__main__":
    main()
