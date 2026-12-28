"""Stage 05: Offline statistical analysis, Pareto frontier simulation, plotting, and Case Studies.

Supports Phase 1 same-model baselines (`qwen`, `deepseek`) and Phase 2 risk-aware
escalation review strategies (`qwen_by_deepseek` [A1], `deepseek_thinklow` [A2]).

Reads locally persisted `data/dataset_{exp_tag}.csv` (plus raw C0/C1/eval JSONL for diffs
and optional `data/canonical_eval.jsonl` for clean-subset sensitivity analysis) and
generates publication-ready 300 DPI figures, CSV tables, and Markdown reports in `results/`
with zero additional API calls:

  - RQ1: Transition matrices (Pass->Pass, Fail->Pass, Pass->Fail, Fail->Fail),
         Pass@1 lift, McNemar exact test, token & USD cost overhead
         -> `rq1_summary.csv`, `rq1_transition_matrix.png`, `rq1_escalation_comparison.png`
  - RQ2: Correlation & effect-size analysis of the 5 static risk features vs
         initial failure (R0=0), positive review lift (Fail->Pass), net gain, and over-review
         -> `rq2_correlations.csv`, `rq2_correlation_heatmap.png`,
            `rq2_feature_distributions.png`
  - RQ3: Zero-leakage 5-fold Stratified CV (Logistic Regression + Weighted Z-Score),
         threshold sweep, 4-baseline comparison (Never, Always, Random 100-run MC
         mean & 95% CI, Risk-Aware Adaptive), and dual-cost (Token + Weighted USD)
         Pareto frontier curves
         -> `rq3_baselines_summary.csv`, `rq3_pareto_curves.csv`,
            `rq3_pareto_frontier.png`, `rq3_escalation_pareto_comparison.png`
  - Sensitivity (`--clean-subset`): Side-by-side Full (148) vs. Windows-compatible
         Clean Subset (~131) robustness analysis -> `sensitivity_full_vs_clean.csv`
         and `clean_subset/` subfolder.
  - Case Studies: Cross-strategy contrast (Escalation Fail->Pass vs Same-Model Fail->Fail)
         plus per-experiment unified C0->C1 code diffs -> `case_studies.md`
"""

from __future__ import annotations

import argparse
import difflib
import math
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
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import DATA_DIR, RESULTS_DIR, load_jsonl  # noqa: E402

RISK_FEATURES = [
    "cyclomatic_complexity",
    "loc",
    "ast_max_depth",
    "external_api_calls",
    "ruff_warnings",
]

FEATURE_LABELS = {
    "cyclomatic_complexity": "Cyclomatic Complexity",
    "loc": "LOC (SLOC)",
    "ast_max_depth": "AST Max Depth",
    "external_api_calls": "External API Calls",
    "ruff_warnings": "Ruff Warnings",
}

TRANSITION_ORDER = ["Pass->Pass", "Fail->Pass", "Pass->Fail", "Fail->Fail"]
TRANSITION_COLORS = {
    "Pass->Pass": "#4C78A8",
    "Fail->Pass": "#2CA02C",
    "Pass->Fail": "#D62728",
    "Fail->Fail": "#7F7F7F",
}

PREFERRED_ORDER = ["qwen", "deepseek", "qwen_by_deepseek", "deepseek_thinklow"]

# Published standard uncached pay-as-you-go API pricing (USD per 1M tokens):
#   - qwen3-coder-flash (Alibaba Cloud Model Studio / DashScope): $0.30 in / $1.50 out
#   - deepseek-v4-pro (DeepSeek official peak uncached):          $1.32 in / $3.96 out
# Note: DeepSeek completion_tokens already includes reasoning_tokens, so no double-counting.
MODEL_PRICING_USD_PER_1M: dict[str, dict[str, float]] = {
    "qwen": {"input": 0.30, "output": 1.50},
    "deepseek": {"input": 1.32, "output": 3.96},
}

EXP_META: dict[str, dict[str, str]] = {
    "qwen": {
        "short_label": "Qwen→Qwen\n(Same-Model)",
        "compact_label": "Qwen→Qwen (Self)",
        "display_title": "Baseline: Qwen3-Coder-Flash Self-Review",
        "group": "Baseline (Same-Model)",
        "c0_alias": "qwen",
        "reviewer_alias": "qwen",
        "color": "#7F7F7F",
        "same_model_baseline": "",
    },
    "deepseek": {
        "short_label": "DeepSeek→DeepSeek\n(Same-Model)",
        "compact_label": "DeepSeek→DeepSeek (Self)",
        "display_title": "Baseline: DeepSeek-V4-Pro Self-Review (No-Think)",
        "group": "Baseline (Same-Model)",
        "c0_alias": "deepseek",
        "reviewer_alias": "deepseek",
        "color": "#4C78A8",
        "same_model_baseline": "",
    },
    "qwen_by_deepseek": {
        "short_label": "A1: Qwen→DeepSeek\n(Cross-Model)",
        "compact_label": "A1: Qwen→DeepSeek",
        "display_title": "A1 Escalation: Qwen3-Flash → DeepSeek-V4-Pro",
        "group": "Escalation (Phase 2)",
        "c0_alias": "qwen",
        "reviewer_alias": "deepseek",
        "color": "#2CA02C",
        "same_model_baseline": "qwen",
    },
    "deepseek_thinklow": {
        "short_label": "A2: DeepSeek→ThinkLow\n(System 1→2)",
        "compact_label": "A2: DeepSeek→ThinkLow",
        "display_title": "A2 Escalation: DeepSeek-V4-Pro (Fast → Think-Low)",
        "group": "Escalation (Phase 2)",
        "c0_alias": "deepseek",
        "reviewer_alias": "deepseek",
        "color": "#D62728",
        "same_model_baseline": "deepseek",
    },
}


def configure_plot_style() -> None:
    """Configure clean academic plotting style with fallback fonts."""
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


def get_exp_meta(alias: str, df: pd.DataFrame | None = None) -> dict[str, str]:
    """Return display and grouping metadata for any experiment tag."""
    if alias in EXP_META:
        return EXP_META[alias]
    c0_alias = alias
    rev_alias = alias
    if df is not None and len(df) > 0:
        if "c0_model_alias" in df.columns and pd.notna(df["c0_model_alias"].iloc[0]):
            c0_alias = str(df["c0_model_alias"].iloc[0])
        if "reviewer_model_alias" in df.columns and pd.notna(df["reviewer_model_alias"].iloc[0]):
            rev_alias = str(df["reviewer_model_alias"].iloc[0])
    return {
        "short_label": alias,
        "compact_label": alias,
        "display_title": alias,
        "group": "Escalation (Phase 2)" if c0_alias != rev_alias else "Baseline (Same-Model)",
        "c0_alias": c0_alias,
        "reviewer_alias": rev_alias,
        "color": "#9467BD",
        "same_model_baseline": c0_alias if alias != c0_alias else "",
    }


def format_model_title(alias: str, df: pd.DataFrame) -> str:
    """Build readable display title for plot titles and Markdown headers."""
    if alias in EXP_META:
        return EXP_META[alias]["display_title"]
    model_name = str(df["model_name"].iloc[0]) if "model_name" in df.columns else alias
    return f"{model_name} ({alias})" if model_name != alias else alias


def discover_models(explicit_models: list[str] | None) -> list[str]:
    """Return ordered list of experiment tags whose `data/dataset_{tag}.csv` exists."""
    if explicit_models:
        return explicit_models
    found = [p.stem.removeprefix("dataset_") for p in DATA_DIR.glob("dataset_*.csv")]
    if not found:
        raise FileNotFoundError(
            f"No dataset_*.csv files found in {DATA_DIR}. Run src/04_extract_risk.py first."
        )
    ordered = [m for m in PREFERRED_ORDER if m in found]
    ordered += sorted(m for m in found if m not in PREFERRED_ORDER)
    return ordered


def _attach_cost_columns(alias: str, df: pd.DataFrame, price_scale: float = 1.0) -> pd.DataFrame:
    """Attach per-task USD economic cost columns (`t0_cost_usd`, `t1_cost_usd`)."""
    meta = get_exp_meta(alias, df)
    c0_alias = meta["c0_alias"]
    rev_alias = meta["reviewer_alias"]

    c0_rates = MODEL_PRICING_USD_PER_1M.get(c0_alias, {"input": 1.0, "output": 3.0})
    rev_rates = MODEL_PRICING_USD_PER_1M.get(rev_alias, {"input": 1.0, "output": 3.0})

    out = df.copy()
    if "c0_model_alias" not in out.columns:
        out["c0_model_alias"] = c0_alias
    if "reviewer_model_alias" not in out.columns:
        out["reviewer_model_alias"] = rev_alias
    if "t1_reasoning_tokens" not in out.columns:
        out["t1_reasoning_tokens"] = 0

    t0_in = out["t0_prompt_tokens"].astype(float)
    t0_out = out["t0_completion_tokens"].astype(float)
    t1_in = out["t1_prompt_tokens"].astype(float)
    t1_out = out["t1_completion_tokens"].astype(float)

    out["t0_cost_usd"] = price_scale * (t0_in * c0_rates["input"] + t0_out * c0_rates["output"]) / 1e6
    out["t1_cost_usd"] = price_scale * (t1_in * rev_rates["input"] + t1_out * rev_rates["output"]) / 1e6
    return out


def load_model_datasets(
    models: list[str],
    allowed_task_ids: set[str] | None = None,
    price_scale: float = 1.0,
) -> dict[str, pd.DataFrame]:
    """Load `data/dataset_{tag}.csv` for each experiment, optionally filtered by task_id."""
    datasets: dict[str, pd.DataFrame] = {}
    for alias in models:
        csv_path = DATA_DIR / f"dataset_{alias}.csv"
        if not csv_path.exists():
            raise FileNotFoundError(f"Dataset CSV not found for experiment '{alias}': {csv_path}")
        df = pd.read_csv(csv_path)
        if allowed_task_ids is not None:
            df = df[df["task_id"].isin(allowed_task_ids)].reset_index(drop=True)
        if len(df) == 0:
            raise ValueError(f"Dataset CSV is empty after filtering: {csv_path}")
        df["r0_fail"] = 1 - df["r0_pass"].astype(int)
        df = _attach_cost_columns(alias, df, price_scale=price_scale)
        datasets[alias] = df
    return datasets


def load_clean_subset_ids(canonical_path: Path) -> set[str]:
    """Load Windows-compatible task_ids where BigCodeBench canonical solution passes."""
    if not canonical_path.exists():
        raise FileNotFoundError(
            f"Canonical eval file not found: {canonical_path}. "
            f"Run `python src/03_evaluate.py --canonical-check --workers 6 --timeout 20` first."
        )
    records = load_jsonl(canonical_path)
    clean_ids = {str(r["task_id"]) for r in records if int(r.get("canonical_pass", 0)) == 1}
    if not clean_ids:
        raise ValueError(f"No passing canonical tasks found in {canonical_path}")
    return clean_ids


def _grid_dims(n_panels: int) -> tuple[int, int]:
    """Return compact (nrows, ncols) for panel plots (2x2 for 3-4 models, 1xN for <=2)."""
    if n_panels <= 2:
        return 1, max(1, n_panels)
    if n_panels <= 4:
        return 2, 2
    ncols = 3
    nrows = math.ceil(n_panels / ncols)
    return nrows, ncols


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


# ==============================================================================
# RQ1: Review Mechanism Comparison & Transition Matrix Analysis
# ==============================================================================


def mcnemar_exact_pvalue(fail_to_pass: int, pass_to_fail: int) -> float:
    """Exact two-sided binomial McNemar test on discordant pairs (b=Fail->Pass, c=Pass->Fail)."""
    discordant = fail_to_pass + pass_to_fail
    if discordant == 0:
        return 1.0
    res = stats.binomtest(min(fail_to_pass, pass_to_fail), n=discordant, p=0.5, alternative="two-sided")
    return float(res.pvalue)


def analyze_rq1(datasets: dict[str, pd.DataFrame], results_dir: Path, subset_tag: str = "") -> pd.DataFrame:
    """Compute RQ1 summary table and generate transition matrix + escalation comparison figures."""
    summary_rows: list[dict[str, Any]] = []

    for alias, df in datasets.items():
        meta = get_exp_meta(alias, df)
        n = len(df)
        c0_pass = int(df["r0_pass"].sum())
        c1_pass = int(df["r1_pass"].sum())
        p2p = int(((df["r0_pass"] == 1) & (df["r1_pass"] == 1)).sum())
        f2p = int(((df["r0_pass"] == 0) & (df["r1_pass"] == 1)).sum())
        p2f = int(((df["r0_pass"] == 1) & (df["r1_pass"] == 0)).sum())
        f2f = int(((df["r0_pass"] == 0) & (df["r1_pass"] == 0)).sum())

        p_mcnemar = mcnemar_exact_pvalue(f2p, p2f)
        avg_t0 = float(df["t0_total_tokens"].mean())
        avg_t1 = float(df["t1_total_tokens"].mean())
        avg_t1_reas = float(df["t1_reasoning_tokens"].mean())
        total_t0 = int(df["t0_total_tokens"].sum())
        total_t1 = int(df["t1_total_tokens"].sum())
        total_c0_usd = float(df["t0_cost_usd"].sum())
        total_c1_usd = float(df["t1_cost_usd"].sum())
        net_gain = f2p - p2f
        changed_rate = float(df["code_changed"].mean()) if "code_changed" in df.columns else np.nan

        summary_rows.append(
            {
                "model_alias": alias,
                "group": meta["group"],
                "compact_label": meta["compact_label"],
                "model_name": str(df["model_name"].iloc[0]),
                "c0_model_alias": meta["c0_alias"],
                "reviewer_model_alias": meta["reviewer_alias"],
                "n_tasks": n,
                "c0_pass": c0_pass,
                "c0_pass_rate": c0_pass / n,
                "c1_pass": c1_pass,
                "c1_pass_rate": c1_pass / n,
                "delta_pass_rate_pp": 100.0 * (c1_pass - c0_pass) / n,
                "pass_to_pass": p2p,
                "fail_to_pass": f2p,
                "pass_to_fail": p2f,
                "fail_to_fail": f2f,
                "net_gain_tasks": net_gain,
                "over_review_rate_given_c0_pass": (p2f / c0_pass) if c0_pass > 0 else 0.0,
                "rescue_rate_given_c0_fail": (f2p / (n - c0_pass)) if (n - c0_pass) > 0 else 0.0,
                "code_changed_rate": changed_rate,
                "mcnemar_p_value": p_mcnemar,
                "avg_t0_tokens": avg_t0,
                "avg_t1_tokens": avg_t1,
                "avg_t1_reasoning_tokens": avg_t1_reas,
                "total_t0_tokens": total_t0,
                "total_t1_tokens": total_t1,
                "token_overhead_pct": (100.0 * total_t1 / total_t0) if total_t0 > 0 else 0.0,
                "tokens_per_net_fix": (total_t1 / net_gain) if net_gain > 0 else np.nan,
                "total_t0_cost_usd": total_c0_usd,
                "total_t1_cost_usd": total_c1_usd,
                "usd_per_1k_c0": 1000.0 * total_c0_usd / n,
                "usd_per_1k_always": 1000.0 * (total_c0_usd + total_c1_usd) / n,
                "cost_overhead_pct": (100.0 * total_c1_usd / total_c0_usd) if total_c0_usd > 0 else 0.0,
                "usd_per_net_fix": (total_c1_usd / net_gain) if net_gain > 0 else np.nan,
            }
        )

    rq1_df = pd.DataFrame(summary_rows)
    rq1_df.to_csv(results_dir / "rq1_summary.csv", index=False, encoding="utf-8-sig")

    # Figure 1A: Transition matrices in a clean grid
    n_models = len(datasets)
    nrows, ncols = _grid_dims(n_models)
    fig, axes = plt.subplots(nrows, ncols, figsize=(5.8 * ncols, 4.6 * nrows), squeeze=False)
    flat_axes = axes.flatten()

    for idx, (alias, df) in enumerate(datasets.items()):
        ax = flat_axes[idx]
        row = rq1_df[rq1_df["model_alias"] == alias].iloc[0]
        n = int(row["n_tasks"])
        mat = np.array(
            [
                [int(row["pass_to_pass"]), int(row["pass_to_fail"])],
                [int(row["fail_to_pass"]), int(row["fail_to_fail"])],
            ]
        )
        annot = np.array(
            [
                [
                    f"Pass -> Pass\n{mat[0, 0]} ({100.0 * mat[0, 0] / n:.1f}%)",
                    f"Pass -> Fail\n{mat[0, 1]} ({100.0 * mat[0, 1] / n:.1f}%)",
                ],
                [
                    f"Fail -> Pass\n{mat[1, 0]} ({100.0 * mat[1, 0] / n:.1f}%)",
                    f"Fail -> Fail\n{mat[1, 1]} ({100.0 * mat[1, 1] / n:.1f}%)",
                ],
            ]
        )
        cmap = "Greens" if "Escalation" in str(row["group"]) else "Blues"
        sns.heatmap(
            mat,
            annot=annot,
            fmt="",
            cmap=cmap,
            cbar=False,
            linewidths=1.4,
            linecolor="white",
            xticklabels=["C1: Pass", "C1: Fail"],
            yticklabels=["C0: Pass", "C0: Fail"],
            annot_kws={"fontsize": 10, "fontweight": "bold"},
            ax=ax,
        )
        stars = _sig_stars(float(row["mcnemar_p_value"]))
        ax.set_title(
            f"{format_model_title(alias, df)}\n"
            f"Pass@1: {row['c0_pass_rate']*100:.1f}% → {row['c1_pass_rate']*100:.1f}% "
            f"({row['delta_pass_rate_pp']:+.2f} pp, Net {int(row['net_gain_tasks']):+d}) | "
            f"McNemar p={row['mcnemar_p_value']:.4f}{stars}",
            fontsize=10.2,
            fontweight="bold",
            pad=10,
        )
        ax.set_xlabel("After Static Review (C1)")
        ax.set_ylabel("Initial Generation (C0)")

    for extra_ax in flat_axes[n_models:]:
        extra_ax.axis("off")

    suffix = f" ({subset_tag})" if subset_tag else ""
    fig.suptitle(
        f"RQ1: Outcome Transition Matrices — Same-Model Self-Review vs. Escalation Review{suffix}",
        fontsize=13,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(results_dir / "rq1_transition_matrix.png")
    plt.close(fig)

    # Figure 1B: Direct Side-by-Side Comparison (Pass@1 Lift + Discordant Pairs Breakdown)
    fig2, (ax_pass, ax_disc) = plt.subplots(1, 2, figsize=(15.4, 5.2))
    x = np.arange(n_models)
    width = 0.35
    xlabels = [get_exp_meta(a, datasets[a])["short_label"] for a in rq1_df["model_alias"]]

    c0_rates = rq1_df["c0_pass_rate"].values * 100.0
    c1_rates = rq1_df["c1_pass_rate"].values * 100.0
    b0 = ax_pass.bar(x - width / 2, c0_rates, width, label="C0 (Never-Review)", color="#5C8AB8", edgecolor="#222222", lw=0.7)
    b1 = ax_pass.bar(x + width / 2, c1_rates, width, label="C1 (Always-Review)", color="#F58518", edgecolor="#222222", lw=0.7)

    for i, (bar0, bar1) in enumerate(zip(b0, b1)):
        h0, h1 = bar0.get_height(), bar1.get_height()
        delta = rq1_df["delta_pass_rate_pp"].iloc[i]
        pval = rq1_df["mcnemar_p_value"].iloc[i]
        stars = _sig_stars(float(pval))
        ax_pass.text(bar0.get_x() + bar0.get_width() / 2, h0 + 0.8, f"{h0:.1f}%", ha="center", va="bottom", fontsize=8.8)
        ax_pass.text(bar1.get_x() + bar1.get_width() / 2, h1 + 0.8, f"{h1:.1f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold")
        top_y = max(h0, h1) + 4.0
        color = "#1B7837" if delta > 0 else ("#B2182B" if delta < 0 else "#555555")
        ax_pass.text(x[i], top_y, f"Δ {delta:+.2f} pp{stars}", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=color)

    ax_pass.set_xticks(x)
    ax_pass.set_xticklabels(xlabels, fontsize=8.4)
    ax_pass.set_ylim(0, max(45.0, float(max(c0_rates.max(), c1_rates.max())) + 12.0))
    ax_pass.set_ylabel("Pass@1 Accuracy (%)")
    ax_pass.set_title("(a) Pass@1 Before vs. After Static Review", fontsize=11.5, fontweight="bold", pad=10)
    ax_pass.legend(frameon=True, loc="upper left")

    # Right panel: Fail->Pass (Rescued) vs Pass->Fail (Regressed)
    f2p_vals = rq1_df["fail_to_pass"].values
    p2f_vals = rq1_df["pass_to_fail"].values
    bf = ax_disc.bar(x - width / 2, f2p_vals, width, label="Fail → Pass (Rescued)", color="#2CA02C", edgecolor="#222222", lw=0.7)
    br = ax_disc.bar(x + width / 2, p2f_vals, width, label="Pass → Fail (Regressed)", color="#D62728", edgecolor="#222222", lw=0.7)

    max_disc = max(int(f2p_vals.max()), int(p2f_vals.max()), 3)
    for i, (barf, barr) in enumerate(zip(bf, br)):
        hf, hr = int(barf.get_height()), int(barr.get_height())
        net = hf - hr
        ax_disc.text(barf.get_x() + barf.get_width() / 2, hf + 0.25, str(hf), ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#1B7837")
        ax_disc.text(barr.get_x() + barr.get_width() / 2, hr + 0.25, str(hr), ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#B2182B")
        ax_disc.text(
            x[i],
            max(hf, hr) + max(1.1, max_disc * 0.12),
            f"Net: {net:+d}",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#1B7837" if net > 0 else ("#B2182B" if net < 0 else "#555555"),
        )

    ax_disc.set_xticks(x)
    ax_disc.set_xticklabels(xlabels, fontsize=8.4)
    ax_disc.set_ylim(0, max_disc + max(3.5, max_disc * 0.30))
    ax_disc.set_ylabel("Number of Tasks")
    ax_disc.set_title("(b) Discordant Transitions: Rescues vs. Regressions", fontsize=11.5, fontweight="bold", pad=10)
    ax_disc.legend(frameon=True, loc="upper left")

    fig2.suptitle(
        f"RQ1: Breaking the Homologous Blind Spot via Escalation Review{suffix} (* p<0.05, ** p<0.01)",
        fontsize=13,
        fontweight="bold",
        y=1.03,
    )
    plt.tight_layout()
    fig2.savefig(results_dir / "rq1_escalation_comparison.png")
    plt.close(fig2)

    return rq1_df


# ==============================================================================
# RQ2: Static Risk Features vs. Initial Failure & Review Benefit
# ==============================================================================


def cliffs_delta(x: np.ndarray, y: np.ndarray) -> float:
    """Compute Cliff's delta non-parametric effect size in [-1, 1] for x vs y."""
    if len(x) == 0 or len(y) == 0:
        return float("nan")
    diffs = np.subtract.outer(x, y)
    gt = np.sum(diffs > 0)
    lt = np.sum(diffs < 0)
    return float((gt - lt) / (len(x) * len(y)))


def safe_spearman(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Compute Spearman rank correlation gracefully even when variance is zero."""
    if len(x) < 3 or np.nanstd(x) == 0 or np.nanstd(y) == 0:
        return float("nan"), float("nan")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rho, pval = stats.spearmanr(x, y)
    return float(rho), float(pval)


def safe_mannwhitney(pos: np.ndarray, neg: np.ndarray) -> float:
    """Two-sided Mann-Whitney U test p-value with small-sample protection."""
    if len(pos) < 1 or len(neg) < 1:
        return float("nan")
    if np.all(pos == pos[0]) and np.all(neg == neg[0]) and pos[0] == neg[0]:
        return 1.0
    try:
        _, pval = stats.mannwhitneyu(pos, neg, alternative="two-sided")
        return float(pval)
    except ValueError:
        return float("nan")


def analyze_rq2(datasets: dict[str, pd.DataFrame], results_dir: Path, subset_tag: str = "") -> pd.DataFrame:
    """Compute RQ2 correlation & group-difference statistics and generate plots."""
    corr_rows: list[dict[str, Any]] = []

    targets = [
        ("r0_fail", "Initial Failure (R0=0)"),
        ("is_fail_to_pass", "Positive Benefit (Fail->Pass)"),
        ("review_gain", "Net Review Gain (R1-R0)"),
        ("is_pass_to_fail", "Over-Review Risk (Pass->Fail)"),
    ]

    for alias, df in datasets.items():
        meta = get_exp_meta(alias, df)
        for feat in RISK_FEATURES:
            x = df[feat].astype(float).values
            for target_col, target_label in targets:
                y = df[target_col].astype(float).values
                rho, p_spearman = safe_spearman(x, y)

                if target_col in {"r0_fail", "is_fail_to_pass", "is_pass_to_fail"}:
                    pos = x[y == 1]
                    neg = x[y == 0]
                    p_mwu = safe_mannwhitney(pos, neg)
                    delta = cliffs_delta(pos, neg)
                    pos_mean = float(np.mean(pos)) if len(pos) else np.nan
                    neg_mean = float(np.mean(neg)) if len(neg) else np.nan
                else:
                    p_mwu = float("nan")
                    delta = float("nan")
                    pos_mean = float(np.mean(x[y > 0])) if np.any(y > 0) else np.nan
                    neg_mean = float(np.mean(x[y <= 0])) if np.any(y <= 0) else np.nan

                corr_rows.append(
                    {
                        "model_alias": alias,
                        "group": meta["group"],
                        "model_name": str(df["model_name"].iloc[0]),
                        "feature": feat,
                        "feature_label": FEATURE_LABELS[feat],
                        "target": target_col,
                        "target_label": target_label,
                        "spearman_rho": rho,
                        "spearman_p": p_spearman,
                        "mannwhitney_p": p_mwu,
                        "cliffs_delta": delta,
                        "positive_group_mean": pos_mean,
                        "other_group_mean": neg_mean,
                    }
                )

    rq2_df = pd.DataFrame(corr_rows)
    rq2_df.to_csv(results_dir / "rq2_correlations.csv", index=False, encoding="utf-8-sig")

    # Plot 1: RQ2 Spearman correlation heatmap in compact grid (2x2 for 4 strategies)
    n_models = len(datasets)
    nrows, ncols = _grid_dims(n_models)
    fig, axes = plt.subplots(nrows, ncols, figsize=(6.3 * ncols, 4.5 * nrows), squeeze=False)
    flat_axes = axes.flatten()

    plot_targets = ["r0_fail", "is_fail_to_pass", "review_gain", "is_pass_to_fail"]
    plot_target_labels = [
        "Initial Fail\n(R0=0)",
        "Review Lift\n(Fail->Pass)",
        "Net Gain\n(R1-R0)",
        "Over-Review\n(Pass->Fail)",
    ]

    for idx, (alias, df) in enumerate(datasets.items()):
        ax = flat_axes[idx]
        sub = rq2_df[rq2_df["model_alias"] == alias]
        rho_mat = np.zeros((len(RISK_FEATURES), len(plot_targets)))
        annot_mat = np.empty((len(RISK_FEATURES), len(plot_targets)), dtype=object)

        for r_i, feat in enumerate(RISK_FEATURES):
            for c_i, tcol in enumerate(plot_targets):
                rec = sub[(sub["feature"] == feat) & (sub["target"] == tcol)].iloc[0]
                rho_val = rec["spearman_rho"]
                p_val = rec["spearman_p"]
                rho_mat[r_i, c_i] = 0.0 if np.isnan(rho_val) else rho_val
                annot_mat[r_i, c_i] = "N/A" if np.isnan(rho_val) else f"{rho_val:+.2f}{_sig_stars(p_val)}"

        show_cbar = (idx % ncols == ncols - 1) or (idx == n_models - 1)
        sns.heatmap(
            rho_mat,
            annot=annot_mat,
            fmt="",
            cmap="RdBu_r",
            center=0.0,
            vmin=-0.5,
            vmax=0.5,
            linewidths=0.8,
            linecolor="white",
            xticklabels=plot_target_labels,
            yticklabels=[FEATURE_LABELS[f] for f in RISK_FEATURES],
            cbar=show_cbar,
            cbar_kws={"label": "Spearman ρ"},
            ax=ax,
        )
        ax.set_title(format_model_title(alias, df), fontsize=10.5, fontweight="bold", pad=9)

    for extra_ax in flat_axes[n_models:]:
        extra_ax.axis("off")

    suffix = f" ({subset_tag})" if subset_tag else ""
    fig.suptitle(
        f"RQ2: Spearman Correlation of Zero-Token Static Risk Features with Failure & Review Benefit{suffix}\n"
        "(* p<0.05, ** p<0.01, *** p<0.001)",
        fontsize=12.5,
        fontweight="bold",
        y=1.03,
    )
    plt.tight_layout()
    fig.savefig(results_dir / "rq2_correlation_heatmap.png")
    plt.close(fig)

    # Plot 2: Feature distribution boxplots across transition categories
    fig2, axes2 = plt.subplots(
        n_models,
        len(RISK_FEATURES),
        figsize=(3.3 * len(RISK_FEATURES), 3.2 * n_models),
        squeeze=False,
    )
    for row_i, (alias, df) in enumerate(datasets.items()):
        present_groups = [g for g in TRANSITION_ORDER if (df["transition"] == g).any()]
        palette = {g: TRANSITION_COLORS[g] for g in present_groups}
        meta = get_exp_meta(alias, df)
        for col_i, feat in enumerate(RISK_FEATURES):
            ax = axes2[row_i, col_i]
            sns.boxplot(
                data=df,
                x="transition",
                y=feat,
                order=present_groups,
                hue="transition",
                palette=palette,
                legend=False,
                width=0.55,
                fliersize=3,
                ax=ax,
            )
            sns.stripplot(
                data=df,
                x="transition",
                y=feat,
                order=present_groups,
                color="#222222",
                alpha=0.4,
                size=2.8,
                jitter=0.15,
                ax=ax,
            )
            ax.set_xlabel("")
            ax.tick_params(axis="x", rotation=22, labelsize=8.2)
            if row_i == 0:
                ax.set_title(FEATURE_LABELS[feat], fontsize=10.5, fontweight="bold")
            if col_i == 0:
                ax.set_ylabel(f"{meta['compact_label']}\nValue", fontsize=9.2, fontweight="bold")
            else:
                ax.set_ylabel("")

    fig2.suptitle(
        f"RQ2: Distribution of C0 Static Risk Features by Review Outcome Group{suffix}",
        fontsize=13,
        fontweight="bold",
        y=1.01,
    )
    plt.tight_layout()
    fig2.savefig(results_dir / "rq2_feature_distributions.png")
    plt.close(fig2)

    return rq2_df


# ==============================================================================
# RQ3: Risk-Aware Adaptive Escalation Review (5-Fold CV) & Dual-Cost Pareto
# ==============================================================================


def compute_oof_logistic_risk_scores(
    df: pd.DataFrame,
    n_splits: int = 5,
    seed: int = 42,
) -> tuple[np.ndarray, str]:
    """Compute leak-free out-of-fold P(R0 = Fail | X) via Stratified K-Fold Logistic Regression."""
    X = df[RISK_FEATURES].astype(float).fillna(0.0).values
    y = df["r0_fail"].astype(int).values

    class_counts = np.bincount(y, minlength=2)
    min_class = int(class_counts.min())
    effective_splits = min(n_splits, min_class)

    if effective_splits < 2:
        return compute_weighted_risk_scores(df), "fallback_zscore (insufficient class count for CV)"

    skf = StratifiedKFold(n_splits=effective_splits, shuffle=True, random_state=seed)
    oof_scores = np.zeros(len(df), dtype=float)

    for train_idx, test_idx in skf.split(X, y):
        pipe = Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        C=1.0,
                        class_weight="balanced",
                        max_iter=1000,
                        random_state=seed,
                    ),
                ),
            ]
        )
        pipe.fit(X[train_idx], y[train_idx])
        oof_scores[test_idx] = pipe.predict_proba(X[test_idx])[:, 1]

    return oof_scores, f"{effective_splits}-fold Stratified CV LogisticRegression"


def compute_weighted_risk_scores(df: pd.DataFrame) -> np.ndarray:
    """Compute zero-training composite risk score as mean standardized (z-score) of 5 features."""
    X = df[RISK_FEATURES].astype(float).fillna(0.0).values
    means = X.mean(axis=0)
    stds = X.std(axis=0)
    stds = np.where(stds == 0, 1.0, stds)
    z = (X - means) / stds
    return z.mean(axis=1)


def simulate_threshold_sweep(
    df: pd.DataFrame,
    scores: np.ndarray,
    method_name: str,
) -> pd.DataFrame:
    """Sweep all trigger counts k=0..N sorted by descending risk score (tokens + USD cost)."""
    n = len(df)
    r0 = df["r0_pass"].astype(int).values
    r1 = df["r1_pass"].astype(int).values
    t0 = df["t0_total_tokens"].astype(float).values
    t1 = df["t1_total_tokens"].astype(float).values
    c0 = df["t0_cost_usd"].astype(float).values
    c1 = df["t1_cost_usd"].astype(float).values

    order = np.argsort(-scores, kind="mergesort")
    base_tokens = float(t0.sum())
    always_tokens = float((t0 + t1).sum())
    base_cost = float(c0.sum())
    always_cost = float((c0 + c1).sum())

    rows: list[dict[str, Any]] = []
    for k in range(0, n + 1):
        trigger = np.zeros(n, dtype=bool)
        if k > 0:
            trigger[order[:k]] = True

        eff_pass = np.where(trigger, r1, r0)
        eff_tokens = t0 + np.where(trigger, t1, 0.0)
        eff_cost = c0 + np.where(trigger, c1, 0.0)

        pass_rate = float(eff_pass.mean())
        total_tok = float(eff_tokens.sum())
        avg_tok = float(eff_tokens.mean())
        total_usd = float(eff_cost.sum())
        avg_usd_per_1k = 1000.0 * total_usd / n

        rel_tok_cost = total_tok / base_tokens if base_tokens > 0 else 1.0
        tok_saving = (
            100.0 * (always_tokens - total_tok) / (always_tokens - base_tokens)
            if always_tokens > base_tokens
            else 0.0
        )
        usd_saving = (
            100.0 * (always_cost - total_usd) / (always_cost - base_cost)
            if always_cost > base_cost
            else 0.0
        )
        threshold = float(scores[order[k - 1]]) if k > 0 else float("inf")

        rows.append(
            {
                "method": method_name,
                "k_reviewed": k,
                "review_rate": k / n,
                "threshold": threshold,
                "pass_rate": pass_rate,
                "total_tokens": total_tok,
                "avg_tokens": avg_tok,
                "relative_cost_vs_c0": rel_tok_cost,
                "review_budget_saved_pct": tok_saving,
                "total_cost_usd": total_usd,
                "avg_cost_usd_per_1k": avg_usd_per_1k,
                "usd_budget_saved_pct": usd_saving,
                "ci95_low": np.nan,
                "ci95_high": np.nan,
            }
        )

    return pd.DataFrame(rows)


def simulate_random_monte_carlo(
    df: pd.DataFrame,
    mc_runs: int = 100,
    seed: int = 42,
) -> pd.DataFrame:
    """Simulate Random-Review baseline with `mc_runs` Monte Carlo trials and 95% CI."""
    rng = np.random.default_rng(seed)
    n = len(df)
    r0 = df["r0_pass"].astype(int).values
    r1 = df["r1_pass"].astype(int).values
    t0 = df["t0_total_tokens"].astype(float).values
    t1 = df["t1_total_tokens"].astype(float).values
    c0 = df["t0_cost_usd"].astype(float).values
    c1 = df["t1_cost_usd"].astype(float).values
    base_tokens = float(t0.sum())

    if n <= 25:
        k_grid = list(range(0, n + 1))
    else:
        k_grid = sorted(set(np.round(np.linspace(0, n, 21)).astype(int).tolist()))

    rows: list[dict[str, Any]] = []
    for k in k_grid:
        pass_samples = np.zeros(mc_runs, dtype=float)
        tok_samples = np.zeros(mc_runs, dtype=float)
        usd_samples = np.zeros(mc_runs, dtype=float)
        for run_i in range(mc_runs):
            trigger = np.zeros(n, dtype=bool)
            if k > 0:
                chosen = rng.choice(n, size=k, replace=False)
                trigger[chosen] = True
            pass_samples[run_i] = float(np.where(trigger, r1, r0).mean())
            tok_samples[run_i] = float((t0 + np.where(trigger, t1, 0.0)).sum())
            usd_samples[run_i] = float((c0 + np.where(trigger, c1, 0.0)).sum())

        mean_pass = float(pass_samples.mean())
        std_pass = float(pass_samples.std(ddof=1)) if mc_runs > 1 else 0.0
        ci_low = float(np.percentile(pass_samples, 2.5))
        ci_high = float(np.percentile(pass_samples, 97.5))
        mean_tok = float(tok_samples.mean())
        mean_usd = float(usd_samples.mean())

        rows.append(
            {
                "method": f"Random-Review ({mc_runs}x MC)",
                "k_reviewed": k,
                "review_rate": k / n,
                "threshold": np.nan,
                "pass_rate": mean_pass,
                "pass_rate_std": std_pass,
                "total_tokens": mean_tok,
                "avg_tokens": mean_tok / n,
                "relative_cost_vs_c0": mean_tok / base_tokens if base_tokens > 0 else 1.0,
                "review_budget_saved_pct": 100.0 * (1.0 - k / n),
                "total_cost_usd": mean_usd,
                "avg_cost_usd_per_1k": 1000.0 * mean_usd / n,
                "usd_budget_saved_pct": 100.0 * (1.0 - k / n),
                "ci95_low": ci_low,
                "ci95_high": ci_high,
            }
        )

    return pd.DataFrame(rows)


def extract_pareto_frontier(curve_df: pd.DataFrame, x_col: str = "avg_tokens") -> pd.DataFrame:
    """Return non-dominated Pareto-optimal points (lower x_col, higher pass_rate)."""
    sorted_df = curve_df.sort_values([x_col, "pass_rate"], ascending=[True, False])
    frontier_indices: list[int] = []
    best_pass = -1.0
    for idx, row in sorted_df.iterrows():
        if row["pass_rate"] > best_pass + 1e-12:
            frontier_indices.append(idx)
            best_pass = float(row["pass_rate"])
    return sorted_df.loc[frontier_indices]


def compute_normalized_auc(curve_df: pd.DataFrame, x_col: str = "avg_tokens") -> float:
    """Normalized area under Pass@1 vs cost axis curve (higher is better)."""
    ordered = curve_df.sort_values(x_col)
    x = ordered[x_col].values
    y = ordered["pass_rate"].values
    span = float(x[-1] - x[0])
    if span <= 0:
        return float(np.mean(y))
    return float(np.trapezoid(y, x) / span)


def analyze_rq3(
    datasets: dict[str, pd.DataFrame],
    results_dir: Path,
    cv_folds: int = 5,
    mc_runs: int = 100,
    seed: int = 42,
    subset_tag: str = "",
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, np.ndarray]]:
    """Run offline RQ3 simulation, compute 4-baseline comparison, and plot Pareto frontiers."""
    all_curves: list[pd.DataFrame] = []
    baseline_rows: list[dict[str, Any]] = []
    oof_scores_by_model: dict[str, np.ndarray] = {}
    curves_by_model: dict[str, dict[str, pd.DataFrame]] = {}

    n_models = len(datasets)
    nrows, ncols = _grid_dims(n_models)
    fig, axes = plt.subplots(nrows, ncols, figsize=(6.8 * ncols, 5.1 * nrows), squeeze=False)
    flat_axes = axes.flatten()

    for idx, (alias, df) in enumerate(datasets.items()):
        ax = flat_axes[idx]
        n = len(df)
        meta = get_exp_meta(alias, df)

        lr_scores, lr_note = compute_oof_logistic_risk_scores(df, n_splits=cv_folds, seed=seed)
        z_scores = compute_weighted_risk_scores(df)
        oof_scores_by_model[alias] = lr_scores

        curve_lr = simulate_threshold_sweep(df, lr_scores, "Risk-Aware Adaptive (CV-LR)")
        curve_z = simulate_threshold_sweep(df, z_scores, "Risk-Aware Adaptive (Weighted Z)")
        curve_mc = simulate_random_monte_carlo(df, mc_runs=mc_runs, seed=seed)
        curves_by_model[alias] = {"lr": curve_lr, "z": curve_z, "mc": curve_mc}

        for c in (curve_lr, curve_z, curve_mc):
            c["model_alias"] = alias
            c["group"] = meta["group"]
            c["model_name"] = str(df["model_name"].iloc[0])
            all_curves.append(c)

        never_row = curve_lr.iloc[0]
        always_row = curve_lr.iloc[-1]

        max_pass_lr = curve_lr["pass_rate"].max()
        best_lr = curve_lr[curve_lr["pass_rate"] >= max_pass_lr - 1e-12].sort_values("avg_tokens").iloc[0]

        matching = curve_lr[curve_lr["pass_rate"] >= always_row["pass_rate"] - 1e-12]
        match_always_lr = matching.sort_values("avg_tokens").iloc[0] if len(matching) else best_lr

        max_pass_z = curve_z["pass_rate"].max()
        best_z = curve_z[curve_z["pass_rate"] >= max_pass_z - 1e-12].sort_values("avg_tokens").iloc[0]

        k50 = n // 2
        lr_at_50 = curve_lr.iloc[k50]
        z_at_50 = curve_z.iloc[k50]
        mc_at_50 = curve_mc.iloc[(curve_mc["k_reviewed"] - k50).abs().argsort().iloc[0]]

        oracle_mask = (df["r0_pass"] == 0) & (df["r1_pass"] == 1)
        oracle_pass = float(np.where(oracle_mask, df["r1_pass"], df["r0_pass"]).mean())
        oracle_avg_tok = float((df["t0_total_tokens"] + np.where(oracle_mask, df["t1_total_tokens"], 0.0)).mean())

        auc_lr_tok = compute_normalized_auc(curve_lr, "avg_tokens")
        auc_z_tok = compute_normalized_auc(curve_z, "avg_tokens")
        auc_mc_tok = compute_normalized_auc(curve_mc, "avg_tokens")
        auc_lr_usd = compute_normalized_auc(curve_lr, "avg_cost_usd_per_1k")
        auc_z_usd = compute_normalized_auc(curve_z, "avg_cost_usd_per_1k")
        auc_mc_usd = compute_normalized_auc(curve_mc, "avg_cost_usd_per_1k")

        for label, row_obj, note in [
            ("Never-Review", never_row, "0% reviewed"),
            ("Always-Review", always_row, "100% reviewed"),
            (f"Random-Review @50% ({mc_runs}x MC)", mc_at_50, f"95% CI [{mc_at_50['ci95_low']*100:.1f}%, {mc_at_50['ci95_high']*100:.1f}%]"),
            ("Adaptive CV-LR @50%", lr_at_50, lr_note),
            ("Adaptive Weighted-Z @50%", z_at_50, "Unsupervised Z-score sum"),
            ("Adaptive CV-LR (Peak Pass@1)", best_lr, f"Reviews {best_lr['review_rate']*100:.1f}% tasks"),
            ("Adaptive Weighted-Z (Peak Pass@1)", best_z, f"Reviews {best_z['review_rate']*100:.1f}% tasks"),
            ("Adaptive CV-LR (Match Always)", match_always_lr, f"Saves {match_always_lr['review_budget_saved_pct']:.1f}% review tokens"),
        ]:
            baseline_rows.append(
                {
                    "model_alias": alias,
                    "group": meta["group"],
                    "model_name": str(df["model_name"].iloc[0]),
                    "strategy": label,
                    "review_rate_pct": float(row_obj["review_rate"]) * 100.0,
                    "pass_at_1_pct": float(row_obj["pass_rate"]) * 100.0,
                    "avg_tokens_per_task": float(row_obj["avg_tokens"]),
                    "total_tokens": float(row_obj["total_tokens"]),
                    "relative_cost_vs_c0": float(row_obj["relative_cost_vs_c0"]),
                    "review_budget_saved_pct": float(row_obj["review_budget_saved_pct"]),
                    "avg_cost_usd_per_1k": float(row_obj["avg_cost_usd_per_1k"]),
                    "usd_budget_saved_pct": float(row_obj["usd_budget_saved_pct"]),
                    "auc_lr": auc_lr_tok,
                    "auc_z": auc_z_tok,
                    "auc_random": auc_mc_tok,
                    "auc_lr_usd": auc_lr_usd,
                    "auc_z_usd": auc_z_usd,
                    "auc_random_usd": auc_mc_usd,
                    "notes": note,
                }
            )

        # Per-experiment Pareto subplot
        ax.plot(
            curve_mc["avg_tokens"],
            curve_mc["pass_rate"] * 100.0,
            linestyle="--",
            color="#7F7F7F",
            linewidth=1.8,
            label=f"Random-Review ({mc_runs}× MC Mean, AUC={auc_mc_tok*100:.2f}%)",
            zorder=2,
        )
        ax.fill_between(
            curve_mc["avg_tokens"],
            curve_mc["ci95_low"] * 100.0,
            curve_mc["ci95_high"] * 100.0,
            color="#BDBDBD",
            alpha=0.32,
            label="Random-Review 95% CI",
            zorder=1,
        )
        ax.plot(
            curve_z["avg_tokens"],
            curve_z["pass_rate"] * 100.0,
            linestyle="-.",
            color="#4C78A8",
            linewidth=1.8,
            alpha=0.88,
            label=f"Adaptive Weighted-Z (AUC={auc_z_tok*100:.2f}%)",
            zorder=3,
        )
        ax.plot(
            curve_lr["avg_tokens"],
            curve_lr["pass_rate"] * 100.0,
            linestyle="-",
            color="#E45756",
            linewidth=2.2,
            alpha=0.90,
            label=f"Adaptive 5-Fold CV-LR (AUC={auc_lr_tok*100:.2f}%)",
            zorder=4,
        )
        pareto_lr = extract_pareto_frontier(curve_lr, "avg_tokens")
        ax.scatter(
            pareto_lr["avg_tokens"],
            pareto_lr["pass_rate"] * 100.0,
            color="#B22222",
            s=34,
            zorder=5,
            label="Pareto-Optimal Points (CV-LR)",
        )
        ax.scatter(
            [never_row["avg_tokens"]],
            [never_row["pass_rate"] * 100.0],
            marker="s",
            s=90,
            color="#1F77B4",
            edgecolors="black",
            linewidths=0.9,
            zorder=6,
            label=f"Never-Review ({never_row['pass_rate']*100:.1f}%)",
        )
        ax.scatter(
            [always_row["avg_tokens"]],
            [always_row["pass_rate"] * 100.0],
            marker="D",
            s=90,
            color="#FF7F0E",
            edgecolors="black",
            linewidths=0.9,
            zorder=6,
            label=f"Always-Review ({always_row['pass_rate']*100:.1f}%)",
        )
        ax.scatter(
            [oracle_avg_tok],
            [oracle_pass * 100.0],
            marker="*",
            s=170,
            color="#2CA02C",
            edgecolors="black",
            linewidths=0.7,
            zorder=7,
            label=f"Oracle Ceiling ({oracle_pass*100:.1f}%)",
        )
        ax.annotate(
            f"Peak Adaptive\n{best_lr['pass_rate']*100:.1f}% @ {best_lr['review_rate']*100:.0f}% rev",
            xy=(best_lr["avg_tokens"], best_lr["pass_rate"] * 100.0),
            xytext=(12, -26),
            textcoords="offset points",
            fontsize=8.3,
            fontweight="bold",
            color="#8B0000",
            arrowprops={"arrowstyle": "->", "color": "#8B0000", "lw": 1.0},
        )
        ax.set_title(format_model_title(alias, df), fontsize=11.0, fontweight="bold", pad=9)
        ax.set_xlabel("Average Total Tokens per Task (T0 + triggered T1)")
        ax.set_ylabel("Pass@1 Accuracy (%)")
        ax.legend(fontsize=7.6, loc="best", frameon=True)

    for extra_ax in flat_axes[n_models:]:
        extra_ax.axis("off")

    suffix = f" ({subset_tag})" if subset_tag else ""
    fig.suptitle(
        f"RQ3: Per-Strategy Accuracy–Token Pareto Frontier of Risk-Aware Adaptive Review{suffix}",
        fontsize=13,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(results_dir / "rq3_pareto_frontier.png")
    plt.close(fig)

    # Unified Cross-Strategy Dual-Axis Comparison Figure (Token Cost + Weighted USD Cost)
    fig_cmp, (ax_tok, ax_usd) = plt.subplots(1, 2, figsize=(14.5, 5.6))

    all_points_tok: list[pd.DataFrame] = []
    all_points_usd: list[pd.DataFrame] = []

    for alias, df in datasets.items():
        meta = get_exp_meta(alias, df)
        color = meta["color"]
        is_esc = "Escalation" in meta["group"]
        lw = 2.4 if is_esc else 1.7
        ls = "-" if is_esc else "--"

        c_lr = curves_by_model[alias]["lr"]
        c_z = curves_by_model[alias]["z"]
        never_r = c_lr.iloc[0]
        always_r = c_lr.iloc[-1]

        all_points_tok.append(c_lr[["avg_tokens", "pass_rate"]])
        all_points_usd.append(c_lr[["avg_cost_usd_per_1k", "pass_rate"]])
        if alias == "deepseek_thinklow":
            all_points_tok.append(c_z[["avg_tokens", "pass_rate"]])
            all_points_usd.append(c_z[["avg_cost_usd_per_1k", "pass_rate"]])

        for ax_cur, xcol in [(ax_tok, "avg_tokens"), (ax_usd, "avg_cost_usd_per_1k")]:
            ax_cur.plot(
                c_lr[xcol],
                c_lr["pass_rate"] * 100.0,
                linestyle=ls,
                color=color,
                linewidth=lw,
                alpha=0.90,
                label=f"{meta['compact_label']} (CV-LR)",
                zorder=4 if is_esc else 3,
            )
            if alias == "deepseek_thinklow":
                ax_cur.plot(
                    c_z[xcol],
                    c_z["pass_rate"] * 100.0,
                    linestyle="-.",
                    color="#9467BD",
                    linewidth=2.2,
                    alpha=0.92,
                    label=f"{meta['compact_label']} (Weighted-Z)",
                    zorder=5,
                )
            ax_cur.scatter(
                [never_r[xcol]],
                [never_r["pass_rate"] * 100.0],
                marker="o",
                s=65,
                color=color,
                edgecolors="black",
                linewidths=0.9,
                zorder=5,
            )
            ax_cur.scatter(
                [always_r[xcol]],
                [always_r["pass_rate"] * 100.0],
                marker="D",
                s=75,
                color=color,
                edgecolors="black",
                linewidths=0.9,
                zorder=5,
            )

    # Highlight Global Non-Dominated Frontier across all strategies on both axes
    global_tok_df = pd.concat(all_points_tok, ignore_index=True)
    global_tok_pf = extract_pareto_frontier(global_tok_df, "avg_tokens")
    ax_tok.plot(
        global_tok_pf["avg_tokens"],
        global_tok_pf["pass_rate"] * 100.0,
        color="#111111",
        linestyle=":",
        linewidth=2.0,
        label="Global Pareto Envelope",
        zorder=6,
    )

    global_usd_df = pd.concat(all_points_usd, ignore_index=True)
    global_usd_pf = extract_pareto_frontier(global_usd_df, "avg_cost_usd_per_1k")
    ax_usd.plot(
        global_usd_pf["avg_cost_usd_per_1k"],
        global_usd_pf["pass_rate"] * 100.0,
        color="#111111",
        linestyle=":",
        linewidth=2.0,
        label="Global Pareto Envelope",
        zorder=6,
    )

    # Annotate the two Never-Review (C0) anchor baselines explicitly on both panels
    seen_c0: set[str] = set()
    for alias, df in datasets.items():
        c0_alias = get_exp_meta(alias, df)["c0_alias"]
        if c0_alias in seen_c0:
            continue
        seen_c0.add(c0_alias)
        never_r = curves_by_model[alias]["lr"].iloc[0]
        c0_label = "Never-Review:\nQwen C0" if c0_alias == "qwen" else "Never-Review:\nDeepSeek C0"
        xy_off = (14, 10) if c0_alias == "qwen" else (14, -26)
        for ax_cur, xcol in [(ax_tok, "avg_tokens"), (ax_usd, "avg_cost_usd_per_1k")]:
            ax_cur.annotate(
                f"{c0_label} ({never_r['pass_rate']*100:.1f}%)",
                xy=(never_r[xcol], never_r["pass_rate"] * 100.0),
                xytext=xy_off,
                textcoords="offset points",
                fontsize=7.8,
                fontweight="bold",
                color="#222222",
                bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "#888888", "alpha": 0.85},
                arrowprops={"arrowstyle": "->", "color": "#444444", "lw": 0.9},
                zorder=8,
            )

    ax_tok.set_xlabel("Average Total Tokens per Task (T0 + triggered T1)")
    ax_tok.set_ylabel("Pass@1 Accuracy (%)")
    ax_tok.set_title("(a) Accuracy vs. Token Consumption", fontsize=11.5, fontweight="bold", pad=10)
    ax_tok.legend(fontsize=8.3, loc="lower right", frameon=True)

    ax_usd.set_xlabel("Weighted API Cost (USD per 1,000 Tasks)")
    ax_usd.set_ylabel("Pass@1 Accuracy (%)")
    ax_usd.set_title(
        "(b) Accuracy vs. Weighted API Economic Cost\n"
        "(Qwen3-Flash USD 0.30/1.50 vs. DeepSeek-V4-Pro USD 1.32/3.96 per 1M in/out)",
        fontsize=10.8,
        fontweight="bold",
        pad=10,
    )
    ax_usd.legend(fontsize=8.3, loc="lower right", frameon=True)

    fig_cmp.suptitle(
        f"RQ3: Unified Cross-Strategy Pareto Frontier — Same-Model vs. Risk-Aware Escalation{suffix}\n"
        "(Circle = Never-Review C0, Diamond = Always-Review C1)",
        fontsize=12.8,
        fontweight="bold",
        y=1.03,
    )
    plt.tight_layout()
    fig_cmp.savefig(results_dir / "rq3_escalation_pareto_comparison.png")
    plt.close(fig_cmp)

    curves_df = pd.concat(all_curves, ignore_index=True)
    baselines_df = pd.DataFrame(baseline_rows)
    curves_df.to_csv(results_dir / "rq3_pareto_curves.csv", index=False, encoding="utf-8-sig")
    baselines_df.to_csv(results_dir / "rq3_baselines_summary.csv", index=False, encoding="utf-8-sig")

    return baselines_df, curves_df, oof_scores_by_model


# ==============================================================================
# Master Comparison vs. Never-Review (No-Review Baselines vs. All Strategies)
# ==============================================================================


def analyze_master_vs_never_review(
    datasets: dict[str, pd.DataFrame],
    oof_scores_by_model: dict[str, np.ndarray],
    results_dir: Path,
    subset_tag: str = "",
) -> pd.DataFrame:
    """Build unified comparison table and 300 DPI chart explicitly contrasting Never-Review vs. all strategies."""
    if "qwen" not in datasets or "deepseek" not in datasets:
        return pd.DataFrame()

    qwen_df = datasets["qwen"].sort_values("task_id").reset_index(drop=True)
    ds_df = datasets["deepseek"].sort_values("task_id").reset_index(drop=True)
    task_order = qwen_df["task_id"].tolist()
    n = len(task_order)

    qwen_c0_pass = qwen_df["r0_pass"].astype(int).values
    ds_c0_pass = ds_df["r0_pass"].astype(int).values
    qwen_c0_tok = float(qwen_df["t0_total_tokens"].mean())
    ds_c0_tok = float(ds_df["t0_total_tokens"].mean())
    qwen_c0_usd = float(qwen_df["t0_cost_usd"].mean()) * 1000.0
    ds_c0_usd = float(ds_df["t0_cost_usd"].mean()) * 1000.0

    def _paired_mcnemar(cand_pass: np.ndarray, ref_pass: np.ndarray) -> float:
        b = int(np.sum((ref_pass == 0) & (cand_pass == 1)))
        c = int(np.sum((ref_pass == 1) & (cand_pass == 0)))
        return mcnemar_exact_pvalue(b, c)

    def _eval_adaptive_peak(alias: str, use_zscore: bool = False) -> tuple[np.ndarray, float, float, float]:
        df_orig = datasets[alias]
        scores = compute_weighted_risk_scores(df_orig) if use_zscore else oof_scores_by_model[alias]
        curve = simulate_threshold_sweep(df_orig, scores, "tmp")
        max_p = curve["pass_rate"].max()
        best = curve[curve["pass_rate"] >= max_p - 1e-12].sort_values("avg_tokens").iloc[0]
        k = int(best["k_reviewed"])

        order = np.argsort(-scores, kind="mergesort")
        trigger = np.zeros(len(df_orig), dtype=bool)
        if k > 0:
            trigger[order[:k]] = True
        eff_pass_orig = np.where(trigger, df_orig["r1_pass"].astype(int).values, df_orig["r0_pass"].astype(int).values)
        pass_by_tid = dict(zip(df_orig["task_id"].tolist(), eff_pass_orig.tolist()))
        aligned_pass = np.array([pass_by_tid[tid] for tid in task_order], dtype=int)
        return (
            aligned_pass,
            float(best["review_rate"]) * 100.0,
            float(best["avg_tokens"]),
            float(best["avg_cost_usd_per_1k"]),
        )

    def _aligned_c1(alias: str) -> tuple[np.ndarray, float, float]:
        df_sub = datasets[alias].set_index("task_id").loc[task_order]
        arr = df_sub["r1_pass"].astype(int).values
        avg_tok = float((df_sub["t0_total_tokens"] + df_sub["t1_total_tokens"]).mean())
        avg_usd = float((df_sub["t0_cost_usd"] + df_sub["t1_cost_usd"]).mean()) * 1000.0
        return arr, avg_tok, avg_usd

    entries: list[dict[str, Any]] = [
        {
            "strategy": "Never-Review: Qwen C0",
            "category": "Never-Review (Baseline)",
            "pass_vec": qwen_c0_pass,
            "review_rate_pct": 0.0,
            "avg_tokens": qwen_c0_tok,
            "avg_usd_1k": qwen_c0_usd,
            "color": "#5C8AB8",
        },
        {
            "strategy": "Never-Review: DeepSeek C0",
            "category": "Never-Review (Baseline)",
            "pass_vec": ds_c0_pass,
            "review_rate_pct": 0.0,
            "avg_tokens": ds_c0_tok,
            "avg_usd_1k": ds_c0_usd,
            "color": "#1F5A8A",
        },
    ]

    for alias, label, cat, col in [
        ("qwen", "Same-Model Always: Qwen→Qwen", "Same-Model Self-Review", "#999999"),
        ("deepseek", "Same-Model Always: DeepSeek→DeepSeek", "Same-Model Self-Review", "#7F7F7F"),
        ("qwen_by_deepseek", "A1 Always: Qwen→DeepSeek", "Escalation Always-Review", "#66BD63"),
        ("deepseek_thinklow", "A2 Always: DeepSeek→ThinkLow", "Escalation Always-Review", "#F46D43"),
    ]:
        if alias in datasets:
            pvec, tok, usd = _aligned_c1(alias)
            entries.append(
                {
                    "strategy": label,
                    "category": cat,
                    "pass_vec": pvec,
                    "review_rate_pct": 100.0,
                    "avg_tokens": tok,
                    "avg_usd_1k": usd,
                    "color": col,
                }
            )

    if "qwen_by_deepseek" in datasets:
        pvec, rev_pct, tok, usd = _eval_adaptive_peak("qwen_by_deepseek", use_zscore=False)
        entries.append(
            {
                "strategy": f"A1 Adaptive CV-LR (@{rev_pct:.1f}%)",
                "category": "Risk-Aware Adaptive Escalation",
                "pass_vec": pvec,
                "review_rate_pct": rev_pct,
                "avg_tokens": tok,
                "avg_usd_1k": usd,
                "color": "#1B7837",
            }
        )

    if "deepseek_thinklow" in datasets:
        pvec_lr, rev_lr, tok_lr, usd_lr = _eval_adaptive_peak("deepseek_thinklow", use_zscore=False)
        entries.append(
            {
                "strategy": f"A2 Adaptive CV-LR (@{rev_lr:.1f}%)",
                "category": "Risk-Aware Adaptive Escalation",
                "pass_vec": pvec_lr,
                "review_rate_pct": rev_lr,
                "avg_tokens": tok_lr,
                "avg_usd_1k": usd_lr,
                "color": "#D62728",
            }
        )
        pvec_z, rev_z, tok_z, usd_z = _eval_adaptive_peak("deepseek_thinklow", use_zscore=True)
        entries.append(
            {
                "strategy": f"A2 Adaptive Weighted-Z (@{rev_z:.1f}%)",
                "category": "Risk-Aware Adaptive Escalation",
                "pass_vec": pvec_z,
                "review_rate_pct": rev_z,
                "avg_tokens": tok_z,
                "avg_usd_1k": usd_z,
                "color": "#762A83",
            }
        )

    rows: list[dict[str, Any]] = []
    qwen_c0_pct = 100.0 * float(qwen_c0_pass.mean())
    ds_c0_pct = 100.0 * float(ds_c0_pass.mean())

    for e in entries:
        pvec = e["pass_vec"]
        passed = int(pvec.sum())
        pct = 100.0 * passed / n
        rows.append(
            {
                "strategy": e["strategy"],
                "category": e["category"],
                "review_rate_pct": round(e["review_rate_pct"], 1),
                "passed_tasks": passed,
                "n_tasks": n,
                "pass_at_1_pct": round(pct, 2),
                "delta_vs_qwen_never_pp": round(pct - qwen_c0_pct, 2),
                "mcnemar_p_vs_qwen_never": round(_paired_mcnemar(pvec, qwen_c0_pass), 4),
                "delta_vs_deepseek_never_pp": round(pct - ds_c0_pct, 2),
                "mcnemar_p_vs_deepseek_never": round(_paired_mcnemar(pvec, ds_c0_pass), 4),
                "avg_tokens_per_task": round(e["avg_tokens"], 1),
                "token_ratio_vs_qwen_never": round(e["avg_tokens"] / qwen_c0_tok, 2),
                "token_ratio_vs_deepseek_never": round(e["avg_tokens"] / ds_c0_tok, 2),
                "avg_cost_usd_per_1k": round(e["avg_usd_1k"], 2),
                "usd_ratio_vs_qwen_never": round(e["avg_usd_1k"] / qwen_c0_usd, 2),
                "usd_ratio_vs_deepseek_never": round(e["avg_usd_1k"] / ds_c0_usd, 2),
            }
        )

    master_df = pd.DataFrame(rows)
    # Mark Pareto-optimal strategies on Token and USD cost axes
    for col_x, col_flag in [("avg_tokens_per_task", "pareto_optimal_tokens"), ("avg_cost_usd_per_1k", "pareto_optimal_usd")]:
        pf_flags = []
        for idx_i, r_i in master_df.iterrows():
            dominated = False
            for idx_j, r_j in master_df.iterrows():
                if idx_i == idx_j:
                    continue
                if (
                    r_j[col_x] <= r_i[col_x] + 1e-9
                    and r_j["pass_at_1_pct"] >= r_i["pass_at_1_pct"] - 1e-9
                    and (r_j[col_x] < r_i[col_x] - 1e-9 or r_j["pass_at_1_pct"] > r_i["pass_at_1_pct"] + 1e-9)
                ):
                    dominated = True
                    break
            pf_flags.append(not dominated)
        master_df[col_flag] = pf_flags

    master_df.to_csv(results_dir / "master_vs_never_review.csv", index=False, encoding="utf-8-sig")

    # Plot 2-panel Master Comparison Chart: (a) Pass@1 vs Never-Review Baselines, (b) Weighted USD Cost
    fig, (ax_acc, ax_cost) = plt.subplots(1, 2, figsize=(16.5, 6.2), sharey=True)
    y_pos = np.arange(len(master_df))
    colors = [e["color"] for e in entries]

    bars_acc = ax_acc.barh(y_pos, master_df["pass_at_1_pct"], color=colors, edgecolor="#222222", height=0.64, lw=0.8)
    ax_acc.axvline(qwen_c0_pct, color="#5C8AB8", linestyle="--", linewidth=1.5, label=f"Qwen Never-Review ({qwen_c0_pct:.2f}%)")
    ax_acc.axvline(ds_c0_pct, color="#1F5A8A", linestyle=":", linewidth=1.7, label=f"DeepSeek Never-Review ({ds_c0_pct:.2f}%)")

    for i, bar in enumerate(bars_acc):
        val = master_df["pass_at_1_pct"].iloc[i]
        d_q = master_df["delta_vs_qwen_never_pp"].iloc[i]
        p_q = master_df["mcnemar_p_vs_qwen_never"].iloc[i]
        star = _sig_stars(float(p_q))
        is_pf = bool(master_df["pareto_optimal_usd"].iloc[i])
        badge = " ★Pareto" if is_pf else ""
        label_txt = f"{val:.2f}% ({d_q:+.2f} pp{star}){badge}" if i > 0 else f"{val:.2f}% (Baseline){badge}"
        ax_acc.text(
            val + 0.45,
            bar.get_y() + bar.get_height() / 2,
            label_txt,
            va="center",
            ha="left",
            fontsize=8.5,
            fontweight="bold" if is_pf else "normal",
        )

    ax_acc.set_yticks(y_pos)
    ax_acc.set_yticklabels(master_df["strategy"].tolist(), fontsize=9.2, fontweight="bold")
    ax_acc.invert_yaxis()
    ax_acc.set_xlim(0, max(54.0, float(master_df["pass_at_1_pct"].max()) + 22.0))
    ax_acc.set_xlabel("Pass@1 Accuracy (%)  [Δ shown vs. Qwen Never-Review]")
    ax_acc.set_title("(a) Code Correctness vs. Never-Review Baselines", fontsize=11.5, fontweight="bold", pad=10)
    ax_acc.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=8.6, frameon=True)

    bars_cost = ax_cost.barh(y_pos, master_df["avg_cost_usd_per_1k"], color=colors, edgecolor="#222222", height=0.64, lw=0.8)
    ax_cost.axvline(qwen_c0_usd, color="#5C8AB8", linestyle="--", linewidth=1.5, label=f"Qwen C0 (USD {qwen_c0_usd:.2f}/1K)")
    ax_cost.axvline(ds_c0_usd, color="#1F5A8A", linestyle=":", linewidth=1.7, label=f"DeepSeek C0 (USD {ds_c0_usd:.2f}/1K)")

    for i, bar in enumerate(bars_cost):
        usd = master_df["avg_cost_usd_per_1k"].iloc[i]
        tok = master_df["avg_tokens_per_task"].iloc[i]
        ax_cost.text(
            usd + 0.55,
            bar.get_y() + bar.get_height() / 2,
            f"USD {usd:.2f}/1K ({tok:,.0f} tok)",
            va="center",
            ha="left",
            fontsize=8.5,
        )

    ax_cost.set_xlim(0, float(master_df["avg_cost_usd_per_1k"].max()) * 1.50)
    ax_cost.set_xlabel("Weighted API Cost (USD per 1,000 Tasks)")
    ax_cost.set_title("(b) Economic Cost & Average Token Consumption", fontsize=11.5, fontweight="bold", pad=10)
    ax_cost.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=8.6, frameon=True)

    suffix = f" ({subset_tag})" if subset_tag else ""
    fig.suptitle(
        f"Master Comparison: Never-Review Baselines vs. Same-Model & Risk-Aware Escalation Strategies{suffix}",
        fontsize=13,
        fontweight="bold",
        y=1.01,
    )
    plt.tight_layout()
    fig.savefig(results_dir / "rq_master_vs_never_review.png")
    plt.close(fig)
    return master_df


# ==============================================================================
# Clean-Subset Sensitivity Comparison (Full 148 vs. Clean ~131)
# ==============================================================================


def build_sensitivity_table(
    full_rq1: pd.DataFrame,
    clean_rq1: pd.DataFrame,
    full_rq3: pd.DataFrame,
    clean_rq3: pd.DataFrame,
    results_dir: Path,
) -> pd.DataFrame:
    """Create side-by-side Full vs. Clean-Subset robustness table for Threats to Validity."""
    rows: list[dict[str, Any]] = []
    for _, f_r1 in full_rq1.iterrows():
        alias = str(f_r1["model_alias"])
        c_match = clean_rq1[clean_rq1["model_alias"] == alias]
        if len(c_match) == 0:
            continue
        c_r1 = c_match.iloc[0]

        def _get_peak(rq3_df: pd.DataFrame) -> tuple[float, float, float]:
            sub = rq3_df[(rq3_df["model_alias"] == alias) & (rq3_df["strategy"] == "Adaptive CV-LR (Peak Pass@1)")]
            if len(sub) == 0:
                return np.nan, np.nan, np.nan
            r = sub.iloc[0]
            return float(r["pass_at_1_pct"]), float(r["review_rate_pct"]), float(r["auc_lr"]) * 100.0

        f_peak, f_rev, f_auc = _get_peak(full_rq3)
        c_peak, c_rev, c_auc = _get_peak(clean_rq3)

        rows.append(
            {
                "model_alias": alias,
                "group": f_r1["group"],
                "full_n": int(f_r1["n_tasks"]),
                "full_c0_pct": round(float(f_r1["c0_pass_rate"]) * 100.0, 2),
                "full_c1_pct": round(float(f_r1["c1_pass_rate"]) * 100.0, 2),
                "full_delta_pp": round(float(f_r1["delta_pass_rate_pp"]), 2),
                "full_f2p": int(f_r1["fail_to_pass"]),
                "full_p2f": int(f_r1["pass_to_fail"]),
                "full_mcnemar_p": round(float(f_r1["mcnemar_p_value"]), 4),
                "full_adaptive_peak_pct": round(f_peak, 2),
                "full_adaptive_peak_rev_pct": round(f_rev, 1),
                "clean_n": int(c_r1["n_tasks"]),
                "clean_c0_pct": round(float(c_r1["c0_pass_rate"]) * 100.0, 2),
                "clean_c1_pct": round(float(c_r1["c1_pass_rate"]) * 100.0, 2),
                "clean_delta_pp": round(float(c_r1["delta_pass_rate_pp"]), 2),
                "clean_f2p": int(c_r1["fail_to_pass"]),
                "clean_p2f": int(c_r1["pass_to_fail"]),
                "clean_mcnemar_p": round(float(c_r1["mcnemar_p_value"]), 4),
                "clean_adaptive_peak_pct": round(c_peak, 2),
                "clean_adaptive_peak_rev_pct": round(c_rev, 1),
            }
        )

    sens_df = pd.DataFrame(rows)
    sens_df.to_csv(results_dir / "sensitivity_full_vs_clean.csv", index=False, encoding="utf-8-sig")
    return sens_df


# ==============================================================================
# Qualitative Case Studies (Cross-Strategy Escalation Contrast + Per-Exp Diffs)
# ==============================================================================


def generate_case_studies(
    datasets: dict[str, pd.DataFrame],
    oof_scores_by_model: dict[str, np.ndarray],
    results_dir: Path,
    max_cases_per_type: int = 3,
) -> Path:
    """Export cross-strategy blind-spot contrast diffs + per-experiment Fail->Pass / Pass->Fail diffs."""
    lines: list[str] = [
        "# Case Study: Breaking the Homologous Blind Spot via Risk-Aware Escalation Review\n",
        "This report is auto-generated from locally persisted logs (`raw_c0`, `raw_c1`, `eval`, `dataset`).\n",
    ]

    # Cache JSONL maps cleanly by filename
    c0_cache: dict[str, dict[str, dict[str, Any]]] = {}
    c1_cache: dict[str, dict[str, dict[str, Any]]] = {}
    ev_cache: dict[str, dict[str, dict[str, Any]]] = {}

    def _get_c0_map(c0_alias: str) -> dict[str, dict[str, Any]]:
        if c0_alias not in c0_cache:
            c0_cache[c0_alias] = {r["task_id"]: r for r in load_jsonl(DATA_DIR / f"raw_c0_{c0_alias}.jsonl")}
        return c0_cache[c0_alias]

    def _get_c1_map(exp_tag: str) -> dict[str, dict[str, Any]]:
        if exp_tag not in c1_cache:
            c1_cache[exp_tag] = {r["task_id"]: r for r in load_jsonl(DATA_DIR / f"raw_c1_{exp_tag}.jsonl")}
        return c1_cache[exp_tag]

    def _get_ev_map(exp_tag: str) -> dict[str, dict[str, Any]]:
        if exp_tag not in ev_cache:
            ev_cache[exp_tag] = {r["task_id"]: r for r in load_jsonl(DATA_DIR / f"eval_{exp_tag}.jsonl")}
        return ev_cache[exp_tag]

    # ------------------------------------------------------------------
    # Part 1: Cross-Strategy Contrast (Escalation Fail->Pass vs Same-Model Fail->Fail)
    # ------------------------------------------------------------------
    contrast_pairs = [
        ("qwen_by_deepseek", "qwen", "A1 (Cross-Model: Qwen→DeepSeek) vs. Phase 1 Same-Model (Qwen→Qwen)"),
        ("deepseek_thinklow", "deepseek", "A2 (System 1→2: DeepSeek→ThinkLow) vs. Phase 1 Same-Model (DeepSeek→DeepSeek)"),
    ]
    has_any_contrast = any(esc in datasets and base in datasets for esc, base, _ in contrast_pairs)

    if has_any_contrast:
        lines.append("\n---\n\n## Part 1: Breaking the Homologous Blind Spot (Escalation `Fail->Pass` vs. Same-Model `Fail->Fail`)\n")
        for esc_tag, base_tag, section_title in contrast_pairs:
            if esc_tag not in datasets or base_tag not in datasets:
                continue
            esc_df = datasets[esc_tag].copy()
            esc_df["risk_score"] = oof_scores_by_model[esc_tag]
            base_df = datasets[base_tag]

            base_f2f_ids = set(base_df[base_df["transition"] == "Fail->Fail"]["task_id"].astype(str))
            esc_rescued = esc_df[
                (esc_df["transition"] == "Fail->Pass") & (esc_df["task_id"].astype(str).isin(base_f2f_ids))
            ].sort_values("risk_score", ascending=False)

            lines.append(
                f"\n### {section_title}\n"
                f"_Found **{len(esc_rescued)}** tasks where same-model self-review (`{base_tag}`) remained `Fail->Fail`, "
                f"while escalation review (`{esc_tag}`) successfully rescued `Fail->Pass`._\n"
            )
            if len(esc_rescued) == 0:
                lines.append("_No contrasting rescue tasks observed._\n")
                continue

            c0_alias = get_exp_meta(esc_tag, esc_df)["c0_alias"]
            c0_map = _get_c0_map(c0_alias)
            base_c1_map = _get_c1_map(base_tag)
            esc_c1_map = _get_c1_map(esc_tag)
            base_ev_map = _get_ev_map(base_tag)
            esc_ev_map = _get_ev_map(esc_tag)

            for _, row in esc_rescued.head(max_cases_per_type).iterrows():
                tid = str(row["task_id"])
                c0_lines = (c0_map.get(tid, {}).get("extracted_code") or "").splitlines()
                esc_c1_lines = (esc_c1_map.get(tid, {}).get("extracted_code") or "").splitlines()
                diff_text = "\n".join(
                    difflib.unified_diff(
                        c0_lines,
                        esc_c1_lines,
                        fromfile=f"{tid} (C0: {c0_alias})",
                        tofile=f"{tid} (C1: {esc_tag})",
                        lineterm="",
                    )
                )
                r0_err = (esc_ev_map.get(tid, {}).get("r0_error") or "").strip()[-600:]
                base_r1_err = (base_ev_map.get(tid, {}).get("r1_error") or "").strip()[-600:]
                base_changed = bool(base_c1_map.get(tid, {}).get("code_changed", False))
                reas_excerpt = (esc_c1_map.get(tid, {}).get("reasoning_content") or "").strip()

                lines.append(f"#### Task `{tid}` (`{base_tag}`: `Fail->Fail` vs. `{esc_tag}`: `Fail->Pass`)\n")
                lines.append(
                    f"- **Predicted Risk Score (CV-LR)**: `{row['risk_score']:.3f}` | "
                    f"**Tokens**: `T0={int(row['t0_total_tokens'])}`, `T1={int(row['t1_total_tokens'])}` "
                    f"(Reasoning: `{int(row.get('t1_reasoning_tokens', 0))}`)\n"
                    f"- **5 Static Risk Features (C0)**: "
                    f"`CC={int(row['cyclomatic_complexity'])}`, `LOC={int(row['loc'])}`, "
                    f"`AST_Depth={int(row['ast_max_depth'])}`, `Ext_APIs={int(row['external_api_calls'])}`, "
                    f"`Ruff_Warn={int(row['ruff_warnings'])}` (`{row.get('ruff_rule_codes', '')}`)\n"
                    f"- **Same-Model Baseline (`{base_tag}`) Behavior**: `code_changed={base_changed}` (still failed unit tests)\n"
                )
                if r0_err:
                    lines.append(f"\n**Original C0 Failure Traceback (tail):**\n```text\n{r0_err}\n```\n")
                if base_r1_err:
                    lines.append(f"\n**Same-Model (`{base_tag}`) C1 Failure Traceback (tail):**\n```text\n{base_r1_err}\n```\n")
                if reas_excerpt:
                    snippet = reas_excerpt[:700] + ("..." if len(reas_excerpt) > 700 else "")
                    lines.append(f"\n**Escalation Reasoning Excerpt (`{esc_tag}`):**\n```text\n{snippet}\n```\n")
                lines.append(
                    f"\n**Winning Escalation Unified Diff (`C0 -> C1 [{esc_tag}]`):**\n```diff\n{diff_text or '(no textual diff)'}\n```\n"
                )

    # ------------------------------------------------------------------
    # Part 2: Per-Experiment Representative Fail->Pass & Pass->Fail Cases
    # ------------------------------------------------------------------
    lines.append("\n---\n\n## Part 2: Per-Experiment Representative Transitions (`Fail->Pass` & `Pass->Fail`)\n")
    for alias, df in datasets.items():
        c0_alias = get_exp_meta(alias, df)["c0_alias"]
        c0_map = _get_c0_map(c0_alias)
        c1_map = _get_c1_map(alias)
        ev_map = _get_ev_map(alias)

        work_df = df.copy()
        work_df["risk_score"] = oof_scores_by_model[alias]

        lines.append(f"\n### Experiment: {format_model_title(alias, df)} (`{alias}`, n={len(df)})\n")

        for label, mask, sort_asc in [
            ("Positive Cases (`Fail -> Pass`, Top Risk Rescued)", work_df["transition"] == "Fail->Pass", False),
            ("Negative Cases (`Pass -> Fail`, Over-Review Regression)", work_df["transition"] == "Pass->Fail", True),
        ]:
            lines.append(f"\n#### {label}\n")
            sub = work_df[mask].sort_values("risk_score", ascending=sort_asc).head(2)
            if len(sub) == 0:
                lines.append("_No tasks observed in this category in the current dataset._\n")
                continue

            for _, row in sub.iterrows():
                tid = str(row["task_id"])
                c0_code = (c0_map.get(tid, {}).get("extracted_code") or "").splitlines()
                c1_code = (c1_map.get(tid, {}).get("extracted_code") or "").splitlines()
                diff_text = "\n".join(
                    difflib.unified_diff(
                        c0_code,
                        c1_code,
                        fromfile=f"{tid} (C0: {c0_alias})",
                        tofile=f"{tid} (C1: {alias})",
                        lineterm="",
                    )
                )
                ev = ev_map.get(tid, {})
                err_key = "r0_error" if row["transition"] == "Fail->Pass" else "r1_error"
                err_label = "C0 Failure Traceback" if row["transition"] == "Fail->Pass" else "C1 Regression Traceback"
                err_snippet = (ev.get(err_key) or "").strip()[-700:]

                lines.append(f"##### Task `{tid}` (`{row['transition']}`)\n")
                lines.append(
                    f"- **Predicted Risk Score**: `{row['risk_score']:.3f}` | "
                    f"**Tokens**: `T0={int(row['t0_total_tokens'])}`, `T1={int(row['t1_total_tokens'])}`\n"
                    f"- **5 Static Risk Features (C0)**: "
                    f"`CC={int(row['cyclomatic_complexity'])}`, `LOC={int(row['loc'])}`, "
                    f"`AST_Depth={int(row['ast_max_depth'])}`, `Ext_APIs={int(row['external_api_calls'])}`, "
                    f"`Ruff_Warn={int(row['ruff_warnings'])}` (`{row.get('ruff_rule_codes', '')}`)\n"
                )
                if err_snippet:
                    lines.append(f"\n**{err_label} (tail):**\n```text\n{err_snippet}\n```\n")
                lines.append(
                    f"\n**Unified Code Diff (`C0 -> C1`):**\n```diff\n{diff_text or '(no textual diff)'}\n```\n"
                )

    out_path = results_dir / "case_studies.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 05: Run offline RQ1~RQ3 analysis, dual-cost Pareto simulation, sensitivity check, and Case Studies."
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=None,
        help="Experiment tags to analyze (default: auto-discover all data/dataset_*.csv in canonical order).",
    )
    parser.add_argument(
        "--cv-folds",
        type=int,
        default=5,
        help="Number of Stratified CV folds for RQ3 risk predictor (default: 5).",
    )
    parser.add_argument(
        "--mc-runs",
        type=int,
        default=100,
        help="Number of Monte Carlo runs for Random-Review baseline (default: 100).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for CV splits and Monte Carlo simulation (default: 42).",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=RESULTS_DIR,
        help="Directory to write tables, figures, and Case Study report (default: results/).",
    )
    parser.add_argument(
        "--clean-subset",
        action="store_true",
        help="Also run sensitivity analysis on the Windows-compatible canonical-passing clean subset (~131 tasks).",
    )
    parser.add_argument(
        "--canonical-file",
        type=Path,
        default=DATA_DIR / "canonical_eval.jsonl",
        help="Canonical check JSONL path used by --clean-subset (default: data/canonical_eval.jsonl).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    configure_plot_style()

    args.results_dir.mkdir(parents=True, exist_ok=True)
    models = discover_models(args.models)
    datasets = load_model_datasets(models)

    print(f"[05_analyze_plot] Loaded experiments: {', '.join(models)}")
    for alias, df in datasets.items():
        meta = get_exp_meta(alias, df)
        print(f"  - {alias:20s} [{meta['group']}] (C0={meta['c0_alias']} -> Rev={meta['reviewer_alias']}): n={len(df)}")

    rq1_df = analyze_rq1(datasets, args.results_dir)
    rq2_df = analyze_rq2(datasets, args.results_dir)
    rq3_baselines, _, oof_scores = analyze_rq3(
        datasets,
        args.results_dir,
        cv_folds=args.cv_folds,
        mc_runs=args.mc_runs,
        seed=args.seed,
    )
    master_df = analyze_master_vs_never_review(datasets, oof_scores, args.results_dir)
    case_path = generate_case_studies(datasets, oof_scores, args.results_dir)

    print("\n=== RQ1 Summary (Full Benchmark) ===")
    print(
        rq1_df[
            [
                "model_alias",
                "n_tasks",
                "c0_pass_rate",
                "c1_pass_rate",
                "delta_pass_rate_pp",
                "fail_to_pass",
                "pass_to_fail",
                "mcnemar_p_value",
                "token_overhead_pct",
                "usd_per_1k_always",
            ]
        ].to_string(index=False)
    )

    print("\n=== RQ2 Correlations (Initial Fail R0=0 & Review Lift Fail->Pass) ===")
    print(
        rq2_df[rq2_df["target"].isin(["r0_fail", "is_fail_to_pass"])][
            ["model_alias", "target", "feature", "spearman_rho", "spearman_p", "cliffs_delta"]
        ].to_string(index=False)
    )

    print("\n=== RQ3 Key Baselines (Token + Weighted USD Cost) ===")
    print(
        rq3_baselines[
            [
                "model_alias",
                "strategy",
                "review_rate_pct",
                "pass_at_1_pct",
                "avg_tokens_per_task",
                "avg_cost_usd_per_1k",
                "review_budget_saved_pct",
            ]
        ].to_string(index=False)
    )

    if len(master_df) > 0:
        print("\n=== Master Comparison vs. Never-Review (Full Benchmark) ===")
        print(
            master_df[
                [
                    "strategy",
                    "review_rate_pct",
                    "passed_tasks",
                    "pass_at_1_pct",
                    "delta_vs_qwen_never_pp",
                    "mcnemar_p_vs_qwen_never",
                    "delta_vs_deepseek_never_pp",
                    "mcnemar_p_vs_deepseek_never",
                    "avg_tokens_per_task",
                    "avg_cost_usd_per_1k",
                    "pareto_optimal_usd",
                ]
            ].to_string(index=False)
        )

    if args.clean_subset:
        clean_ids = load_clean_subset_ids(args.canonical_file)
        clean_dir = args.results_dir / "clean_subset"
        clean_dir.mkdir(parents=True, exist_ok=True)
        clean_datasets = load_model_datasets(models, allowed_task_ids=clean_ids)
        tag = f"Clean Subset n={len(next(iter(clean_datasets.values())))}"
        print(f"\n[05_analyze_plot] Running Sensitivity Analysis on {tag}...")
        clean_rq1 = analyze_rq1(clean_datasets, clean_dir, subset_tag=tag)
        analyze_rq2(clean_datasets, clean_dir, subset_tag=tag)
        clean_rq3, _, clean_oof = analyze_rq3(
            clean_datasets,
            clean_dir,
            cv_folds=args.cv_folds,
            mc_runs=args.mc_runs,
            seed=args.seed,
            subset_tag=tag,
        )
        analyze_master_vs_never_review(clean_datasets, clean_oof, clean_dir, subset_tag=tag)
        sens_df = build_sensitivity_table(rq1_df, clean_rq1, rq3_baselines, clean_rq3, args.results_dir)
        print("\n=== Sensitivity Analysis: Full (148) vs. Clean Subset ===")
        print(sens_df.to_string(index=False))

    print(
        f"\n[05_analyze_plot] All artifacts saved to: {args.results_dir}\n"
        f"  - Tables : rq1_summary.csv, rq2_correlations.csv, rq3_baselines_summary.csv, rq3_pareto_curves.csv"
        + (", sensitivity_full_vs_clean.csv (+ clean_subset/)" if args.clean_subset else "")
        + "\n  - Figures: rq1_transition_matrix.png, rq1_escalation_comparison.png, "
        "rq2_correlation_heatmap.png, rq2_feature_distributions.png, "
        "rq3_pareto_frontier.png, rq3_escalation_pareto_comparison.png\n"
        f"  - Report : {case_path.name}"
    )


if __name__ == "__main__":
    main()
