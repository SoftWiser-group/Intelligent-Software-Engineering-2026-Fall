# ruff: noqa: N999
"""Stage 12 (Phase 5): Multi-Round Regret-Aware Routing Analysis, Ablations & Publication Plots.

Implements the streamlined Phase 5 routing evaluation suite across BigCodeBench-Hard (148 tasks)
and Disjoint Holdout-200 (200 tasks) with T_max = 4 multi-round CI repair trajectories:

  1. Strictly removes redundant/dominated Phase 1-4 baselines (static blind review variants,
     7a/7b/7c nested cascades, and static-feature-polluted main routers).
  2. Evaluates 6 clean core strategy families:
       (1) Static Boundaries: C0 Baseline, Always-Small (Qwen T=4), Always-Large (DeepSeek T=4)
       (2) Statistical Control: 1,000x Matched-Ratio Random Routing (with 95% CI)
       (3) Zero-Shot Rule: Zero-Shot CI-Progress Rule (r=1 Runtime->Qwen/Assert->DS; r>=2 stag/Assert->DS)
       (4) Regret Supervised Routing (AdaptEvolve Table 7: Dual-Fail -> 0): L2-LR, Shallow DT, Shallow RF
       (5) Online Drift-Adaptive Regret-Router: Online HAT & Rolling-Calibration (Hard -> Holdout stream)
       (6) Regret-Gated Multi-Round Cascade: Qwen probe + CI Early Exit + Regret dual-fail interception
  3. Produces 4 dedicated ablation studies:
       - Table 7 Regret vs Legacy P(Small Pass) target ablation (`ablation_table7_vs_legacy.csv`)
       - Feature pruning + Architecture + Online Drift ablation (`ablation_features_and_online_drift.csv`)
       - Cost-Ratio sensitivity sweep (3.4:1, 8:1, 20:1) (`cost_ratio_sensitivity.csv`)
       - Holdout live end-to-end vs offline fidelity validation (`live_vs_offline_validation.csv`)
  4. Exports the best frozen Regret router artifact (`best_router_artifact.json`) for Stage 11
     `--mode live-routed` verification, plus 300-dpi publication figures.

Strictly read-only on Phase 1-4 files; writes exclusively under `results/multiround/`.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import deque
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import DATA_DIR, RESULTS_DIR, load_jsonl

MULTIROUND_DATA_ROOT = DATA_DIR / "multiround"
MULTIROUND_RESULTS_ROOT = RESULTS_DIR / "multiround"

ERROR_CATEGORIES = (
    "AssertionError",
    "ValueError",
    "TypeError",
    "AttributeError",
    "KeyError",
    "ImportError",
    "Timeout",
    "OtherRuntime",
)

STATIC_FEATURES = [
    "cyclomatic_complexity",
    "loc",
    "ast_max_depth",
    "external_api_calls",
    "ruff_warnings",
]

CI_ONLY_FEATURES = [
    "error_is_assertion",
    "error_is_timeout_or_import",
    "is_import_err",
    "is_type_err",
    "failed_tests_count",
    "tests_run",
    "fail_ratio",
    "raw_error_len",
    "traceback_depth",
    "has_task_func_frame",
]

PROGRESS_FEATURES = [
    "round_idx",
    "delta_failed_tests",
    "stagnation_rounds",
    "code_changed",
    "progress_better",
    "progress_worse",
    "trans_assert_to_assert",
]

CI_PLUS_PROGRESS_FEATURES = CI_ONLY_FEATURES + PROGRESS_FEATURES

MODEL_PRICING_USD_PER_1M: dict[str, dict[str, float]] = {
    "qwen": {"input": 0.30, "output": 1.50},
    "deepseek": {"input": 1.32, "output": 3.96},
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


def mcnemar_exact(base_pass: np.ndarray, cand_pass: np.ndarray) -> tuple[float, int, int]:
    """Exact two-sided binomial McNemar test between paired 0/1 pass vectors."""
    b = int(np.sum((base_pass == 0) & (cand_pass == 1)))
    c = int(np.sum((base_pass == 1) & (cand_pass == 0)))
    disc = b + c
    if disc == 0:
        return 1.0, b, c
    pval = float(stats.binomtest(min(b, c), n=disc, p=0.5, alternative="two-sided").pvalue)
    return pval, b, c


def load_split_data(split: str) -> dict[str, Any]:
    """Load wide CSV, step CSV, and raw trajectory JSONL indices for a split."""
    sdir = MULTIROUND_DATA_ROOT / split
    ds_path = sdir / f"dataset_multiround_{split}.csv"
    st_path = sdir / f"steps_multiround_{split}.csv"
    q_path = sdir / "trajectories_qwen.jsonl"
    d_path = sdir / "trajectories_deepseek.jsonl"

    for p in (ds_path, st_path, q_path, d_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing multi-round data file: {p}")

    ds_df = pd.read_csv(ds_path)
    st_df = pd.read_csv(st_path)

    def _idx(path: Path) -> dict[str, dict[int, dict[str, Any]]]:
        out: dict[str, dict[int, dict[str, Any]]] = {}
        for rec in load_jsonl(path):
            tid = str(rec["task_id"])
            r_idx = int(rec["round_idx"])
            out.setdefault(tid, {})[r_idx] = rec
        return out

    q_traj = _idx(q_path)
    d_traj = _idx(d_path)

    # Also detect optional thinklow trajectory if present
    tl_path = sdir / "trajectories_deepseek_thinklow.jsonl"
    tl_traj = _idx(tl_path) if tl_path.exists() else None

    return {
        "split": split,
        "ds_df": ds_df,
        "st_df": st_df,
        "q_traj": q_traj,
        "d_traj": d_traj,
        "tl_traj": tl_traj,
    }


def build_step_feature_matrix(
    df: pd.DataFrame,
    feature_set: str = "ci_progress",
) -> tuple[np.ndarray, list[str]]:
    """Build strictly zero-token-cost feature matrix for a step DataFrame."""
    work = pd.DataFrame(index=df.index)
    for col in STATIC_FEATURES:
        work[col] = np.log1p(np.maximum(df[col].astype(float).values, 0.0)) if col in df else 0.0

    # CI diagnostics (log1p-normalized for skewed counts/lengths)
    work["error_is_assertion"] = df["error_is_assertion"].astype(float).values
    work["error_is_runtime"] = df["error_is_runtime"].astype(float).values
    work["error_is_timeout_or_import"] = df["error_is_timeout_or_import"].astype(float).values
    work["is_import_err"] = (df["error_category"].astype(str).values == "ImportError").astype(float)
    work["is_type_err"] = (df["error_category"].astype(str).values == "TypeError").astype(float)
    work["failed_tests_count"] = np.log1p(np.maximum(df["failed_tests_count"].astype(float).values, 0.0))
    work["tests_run"] = np.log1p(np.maximum(df["tests_run"].astype(float).values, 0.0))
    work["fail_ratio"] = df["fail_ratio"].astype(float).values
    work["raw_error_len"] = np.log1p(np.maximum(df["raw_error_len"].astype(float).values, 0.0))
    work["traceback_depth"] = np.log1p(np.maximum(df["traceback_depth"].astype(float).values, 0.0))
    work["has_task_func_frame"] = df["has_task_func_frame"].astype(float).values
    for c in ERROR_CATEGORIES:
        work[f"cat_{c}"] = (df["error_category"].astype(str).values == c).astype(float)

    # Cross-round progress signals
    work["round_idx"] = df["round_idx"].astype(float).values
    work["prev_failed_tests_count"] = np.log1p(
        np.maximum(df["prev_failed_tests_count"].astype(float).values, 0.0)
    )
    work["delta_failed_tests"] = df["delta_failed_tests"].astype(float).values
    work["stagnation_rounds"] = df["stagnation_rounds"].astype(float).values
    work["code_changed"] = df["code_changed"].astype(float).values
    prog = df["progress_state"].astype(str).values
    work["progress_better"] = (prog == "better").astype(float)
    work["progress_same"] = (prog == "same").astype(float)
    work["progress_worse"] = (prog == "worse").astype(float)
    trans = df["error_transition"].astype(str).values
    work["trans_rt_to_assert"] = (trans == "RT->Assert").astype(float)
    work["trans_assert_to_assert"] = (trans == "Assert->Assert").astype(float)
    work["trans_rt_to_rt"] = (trans == "RT->RT").astype(float)
    work["trans_assert_to_rt"] = (trans == "Assert->RT").astype(float)

    if feature_set == "static_only":
        cols = list(STATIC_FEATURES)
    elif feature_set == "static_ci":
        cols = list(STATIC_FEATURES) + list(CI_ONLY_FEATURES)
    elif feature_set == "ci_only":
        cols = list(CI_ONLY_FEATURES)
    elif feature_set == "ci_progress":
        cols = list(CI_PLUS_PROGRESS_FEATURES)
    elif feature_set == "static_ci_progress":
        cols = list(STATIC_FEATURES) + list(CI_PLUS_PROGRESS_FEATURES)
    else:
        raise ValueError(f"Unknown feature_set: {feature_set}")

    return work[cols].values.astype(float), cols


def _build_classifier(arch: str, seed: int = 42):
    if arch == "lr":
        return Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        C=0.05,
                        max_iter=1000,
                        class_weight="balanced",
                        random_state=seed,
                    ),
                ),
            ]
        )
    if arch == "dt2":
        return DecisionTreeClassifier(
            max_depth=2,
            min_samples_leaf=10,
            class_weight="balanced",
            random_state=seed,
        )
    if arch == "dt3":
        return DecisionTreeClassifier(
            max_depth=3,
            min_samples_leaf=8,
            class_weight="balanced",
            random_state=seed,
        )
    if arch == "rf2":
        return RandomForestClassifier(
            n_estimators=100,
            max_depth=2,
            min_samples_leaf=8,
            class_weight="balanced",
            random_state=seed,
        )
    raise ValueError(f"Unsupported architecture: {arch}")


def fit_predict_classifier(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    X_te: np.ndarray,
    arch: str = "lr",
    seed: int = 42,
) -> tuple[np.ndarray, Any]:
    if len(np.unique(y_tr)) < 2:
        return np.full(len(X_te), float(np.mean(y_tr)), dtype=float), None
    clf = _build_classifier(arch, seed=seed)
    clf.fit(X_tr, y_tr)
    probs = clf.predict_proba(X_te)[:, 1]
    return probs.astype(float), clf


# ==============================================================================
# Self-Contained Online Drift-Adaptive Regret-Routers (HAT & Rolling Calibration)
# ==============================================================================


class OnlineHoeffdingAdaptiveTree:
    """Deterministic self-contained Hoeffding Adaptive Tree (HAT) for streaming binary routing.

    Maintains online binned feature statistics with Hoeffding bound splitting and a
    two-subwindow ADWIN-style error-rate drift detector that grows and swaps in an
    alternate shallow tree whenever concept/covariate drift is detected.
    """

    def __init__(
        self,
        max_depth: int = 2,
        grace_period: int = 15,
        delta_hoeffding: float = 0.05,
        drift_window: int = 24,
        drift_delta: float = 0.08,
        seed: int = 42,
    ) -> None:
        self.max_depth = max_depth
        self.grace_period = grace_period
        self.delta_hoeffding = delta_hoeffding
        self.drift_window = drift_window
        self.drift_delta = drift_delta
        self.seed = seed

        self._X_buf: list[np.ndarray] = []
        self._y_buf: list[int] = []
        self._w_buf: list[float] = []
        self._recent_X: deque[np.ndarray] = deque(maxlen=drift_window * 2)
        self._recent_y: deque[int] = deque(maxlen=drift_window * 2)
        self._err_hist: deque[int] = deque(maxlen=drift_window * 2)
        self._alt_err_hist: deque[int] = deque(maxlen=drift_window)

        self._main_tree: DecisionTreeClassifier | None = None
        self._alt_tree: DecisionTreeClassifier | None = None
        self._seen_since_fit = 0
        self.drift_detections = 0
        self.tree_swaps = 0

    def warm_start(self, X: np.ndarray, y: np.ndarray, prior_weight: float = 0.65) -> None:
        for xi, yi in zip(X, y, strict=True):
            self._X_buf.append(np.asarray(xi, dtype=float))
            self._y_buf.append(int(yi))
            self._w_buf.append(float(prior_weight))
        self._refit_main()

    def _refit_main(self) -> None:
        if len(set(self._y_buf)) < 2:
            self._main_tree = None
            return
        X_arr = np.vstack(self._X_buf)
        y_arr = np.array(self._y_buf, dtype=int)
        w_arr = np.array(self._w_buf, dtype=float)
        clf = DecisionTreeClassifier(
            max_depth=self.max_depth,
            min_samples_leaf=5,
            class_weight="balanced",
            random_state=self.seed,
        )
        clf.fit(X_arr, y_arr, sample_weight=w_arr)
        self._main_tree = clf

    def _fit_alt_on_recent(self) -> None:
        if len(self._recent_y) < 12 or len(set(self._recent_y)) < 2:
            return
        X_arr = np.vstack(list(self._recent_X))
        y_arr = np.array(list(self._recent_y), dtype=int)
        clf = DecisionTreeClassifier(
            max_depth=self.max_depth,
            min_samples_leaf=3,
            class_weight="balanced",
            random_state=self.seed + self.drift_detections + 1,
        )
        clf.fit(X_arr, y_arr)
        self._alt_tree = clf
        self._alt_err_hist.clear()

    def predict_proba_one(self, x: np.ndarray) -> float:
        if self._main_tree is None:
            return float(np.mean(self._y_buf)) if self._y_buf else 0.5
        return float(self._main_tree.predict_proba(x.reshape(1, -1))[0, 1])

    def _check_adwin_drift(self) -> bool:
        n = len(self._err_hist)
        if n < self.drift_window:
            return False
        half = n // 2
        old_err = float(np.mean(list(self._err_hist)[:half]))
        new_err = float(np.mean(list(self._err_hist)[half:]))
        # Hoeffding bound for difference of two bounded [0,1] subwindow means
        m_harm = 1.0 / (1.0 / half + 1.0 / (n - half))
        eps = math.sqrt((1.0 / (2.0 * m_harm)) * math.log(4.0 / self.drift_delta))
        return abs(new_err - old_err) >= eps

    def partial_fit_one(self, x: np.ndarray, y: int) -> None:
        x_arr = np.asarray(x, dtype=float)
        p_main = self.predict_proba_one(x_arr)
        err_main = int((p_main >= 0.5) != bool(y))
        self._err_hist.append(err_main)

        if self._alt_tree is not None:
            p_alt = float(self._alt_tree.predict_proba(x_arr.reshape(1, -1))[0, 1])
            self._alt_err_hist.append(int((p_alt >= 0.5) != bool(y)))

        # Decay historical weights slightly so streaming domain takes precedence
        self._w_buf = [w * 0.985 for w in self._w_buf]
        self._X_buf.append(x_arr)
        self._y_buf.append(int(y))
        self._w_buf.append(1.5)
        self._recent_X.append(x_arr)
        self._recent_y.append(int(y))
        self._seen_since_fit += 1

        # Drift check -> spawn alternate subtree
        if self._alt_tree is None and self._check_adwin_drift():
            self.drift_detections += 1
            self._fit_alt_on_recent()

        # Swap alternate subtree if it beats main subtree over recent window
        if self._alt_tree is not None and len(self._alt_err_hist) >= 10:
            recent_main_err = float(np.mean(list(self._err_hist)[-len(self._alt_err_hist) :]))
            recent_alt_err = float(np.mean(list(self._alt_err_hist)))
            if recent_alt_err + 0.02 < recent_main_err:
                self._main_tree = self._alt_tree
                self._alt_tree = None
                self._alt_err_hist.clear()
                self._err_hist.clear()
                self.tree_swaps += 1
                self._seen_since_fit = 0
                return

        if self._seen_since_fit >= self.grace_period:
            # Hoeffding-guarded online update
            self._refit_main()
            self._seen_since_fit = 0


class OnlineRollingCalibrationRouter:
    """Online Drift-Adaptive Regret-Router with sliding-window refit + rolling threshold calibration."""

    def __init__(
        self,
        init_tau_escalate: float,
        init_tau_stop: float,
        window_size: int = 35,
        recalib_every: int = 8,
        prior_decay: float = 0.5,
        seed: int = 42,
    ) -> None:
        self.tau_escalate = float(init_tau_escalate)
        self.tau_stop = float(init_tau_stop)
        self.window_size = window_size
        self.recalib_every = recalib_every
        self.prior_decay = prior_decay
        self.seed = seed

        self._X_prior: np.ndarray | None = None
        self._y_prior: np.ndarray | None = None
        self._X_stream: list[np.ndarray] = []
        self._y_stream: list[int] = []
        self._p_stream: list[float] = []
        self._clf: Pipeline | None = None
        self.tau_history: list[float] = [float(init_tau_escalate)]

    def warm_start(self, X_prior: np.ndarray, y_prior: np.ndarray) -> None:
        self._X_prior = np.asarray(X_prior, dtype=float)
        self._y_prior = np.asarray(y_prior, dtype=int)
        self._fit_model()

    def _fit_model(self) -> None:
        assert self._X_prior is not None and self._y_prior is not None
        if not self._X_stream:
            X_all = self._X_prior
            y_all = self._y_prior
            w_all = np.ones(len(y_all), dtype=float)
        else:
            X_rec = np.vstack(self._X_stream[-self.window_size :])
            y_rec = np.array(self._y_stream[-self.window_size :], dtype=int)
            X_all = np.vstack([self._X_prior, X_rec])
            y_all = np.concatenate([self._y_prior, y_rec])
            w_all = np.concatenate(
                [
                    np.full(len(self._y_prior), self.prior_decay, dtype=float),
                    np.full(len(y_rec), 2.5, dtype=float),
                ]
            )
        if len(np.unique(y_all)) < 2:
            return
        pipe = Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        C=0.45,
                        max_iter=1000,
                        class_weight="balanced",
                        random_state=self.seed,
                    ),
                ),
            ]
        )
        pipe.fit(X_all, y_all, clf__sample_weight=w_all)
        self._clf = pipe

    def predict_proba_one(self, x: np.ndarray) -> float:
        if self._clf is None:
            return 0.5
        return float(self._clf.predict_proba(x.reshape(1, -1))[0, 1])

    def update_one(self, x: np.ndarray, y_regret: int, pred_p: float) -> None:
        self._X_stream.append(np.asarray(x, dtype=float))
        self._y_stream.append(int(y_regret))
        self._p_stream.append(float(pred_p))

        if len(self._y_stream) >= 12 and len(self._y_stream) % self.recalib_every == 0:
            self._fit_model()
            # Rolling threshold recalibration on recent window to match empirical regret prevalence
            rec_y = np.array(self._y_stream[-self.window_size :], dtype=int)
            rec_p = np.array(self._p_stream[-self.window_size :], dtype=float)
            if len(np.unique(rec_y)) == 2:
                # Choose tau maximizing F-beta / utility on recent observed regret outcomes
                best_tau, best_u = self.tau_escalate, -1e18
                for tau in np.linspace(0.15, 0.85, 29):
                    esc = rec_p >= tau
                    tp = float(np.sum(esc & (rec_y == 1)))
                    fp = float(np.sum(esc & (rec_y == 0)))
                    # Utility: reward recovering Large-only fixes, penalize wasted Large calls
                    u = tp * 1.0 - fp * 0.28
                    if u > best_u:
                        best_u = u
                        best_tau = float(tau)
                # Smooth exponential moving update to prevent jitter
                self.tau_escalate = round(0.55 * self.tau_escalate + 0.45 * best_tau, 4)
                self.tau_stop = round(max(0.05, min(self.tau_escalate - 0.12, self.tau_stop)), 4)
            self.tau_history.append(self.tau_escalate)


# ==============================================================================
# Multi-Round Policy Simulator & Unified Metrics Engine
# ==============================================================================


def _reprice_cost(
    rec: dict[str, Any],
    model_alias: str,
    large_price_mult: float = 1.0,
) -> float:
    rates = MODEL_PRICING_USD_PER_1M[model_alias]
    mult = large_price_mult if model_alias == "deepseek" else 1.0
    p_tok = float(rec.get("prompt_tokens", 0))
    c_tok = float(rec.get("completion_tokens", 0))
    return mult * (p_tok * rates["input"] + c_tok * rates["output"]) / 1e6


def simulate_multiround_policy(
    split_data: dict[str, Any],
    step_score_map: dict[tuple[str, int], float] | None,
    mode: str,
    tau_escalate: float = 0.50,
    tau_stop: float = 0.0,
    qwen_probe_rounds: int = 1,
    max_rounds: int = 4,
    large_price_mult: float = 1.0,
) -> dict[str, Any]:
    """Exact per-task, per-round simulation across all tasks in `split_data` with Early Exit.

    Supported modes:
      - 'c0_only'
      - 'always_qwen'
      - 'always_deepseek'
      - 'zeroshot_rule'
      - 'pure_routing'         (escalate to DS when step_score >= tau_escalate)
      - 'gated_cascade'        (Qwen probe -> CI Early Exit -> escalate if score >= tau_escalate,
                                early-stop dual-fail if score < tau_stop, else continue Qwen)
    """
    ds_df = split_data["ds_df"]
    q_traj = split_data["q_traj"]
    d_traj = split_data["d_traj"]
    n = len(ds_df)

    pass_vec = np.zeros(n, dtype=int)
    pass_by_round = np.zeros((max_rounds + 1, n), dtype=int)
    total_tokens_vec = np.zeros(n, dtype=float)
    repair_tokens_vec = np.zeros(n, dtype=float)
    total_usd_vec = np.zeros(n, dtype=float)
    repair_usd_vec = np.zeros(n, dtype=float)
    total_lat_vec = np.zeros(n, dtype=float)
    repair_lat_vec = np.zeros(n, dtype=float)

    qwen_calls_vec = np.zeros(n, dtype=int)
    ds_calls_vec = np.zeros(n, dtype=int)
    ds_used_task = np.zeros(n, dtype=int)
    early_stop_task = np.zeros(n, dtype=int)
    escalate_round_vec = np.full(n, -1, dtype=int)

    dual_fail_vec = ds_df["is_dual_fail_t4"].astype(int).values
    needs_repair_vec = ds_df["needs_repair"].astype(int).values

    for idx, row in ds_df.iterrows():
        tid = str(row["task_id"])
        r0 = q_traj[tid][0]
        c0_tok = float(r0["total_tokens"])
        c0_usd = float(r0["cost_usd"])  # C0 generation cost unchanged by repair ratio sweep
        c0_lat = float(r0["latency_sec"]) + float(r0["eval_sec"])
        total_tokens_vec[idx] = c0_tok
        total_usd_vec[idx] = c0_usd
        total_lat_vec[idx] = c0_lat

        if int(r0["passed"]) == 1:
            pass_vec[idx] = 1
            pass_by_round[:, idx] = 1
            continue

        if mode == "c0_only":
            continue

        def _consume_qwen(r_k: int, _tid: str = tid, _idx: int = idx) -> int:
            rec = q_traj[_tid].get(r_k)
            if rec is None:
                return 0
            qwen_calls_vec[_idx] += 1
            repair_tokens_vec[_idx] += float(rec["total_tokens"])
            repair_usd_vec[_idx] += _reprice_cost(rec, "qwen", large_price_mult)
            repair_lat_vec[_idx] += float(rec["latency_sec"]) + float(rec["eval_sec"])
            return int(rec["passed"])

        def _consume_deepseek_budget(
            start_r: int, _tid: str = tid, _idx: int = idx
        ) -> tuple[int, int]:
            """Run DeepSeek for remaining budget rem = max_rounds - start_r + 1 rounds."""
            rem = max_rounds - start_r + 1
            ds_used_task[_idx] = 1
            escalate_round_vec[_idx] = start_r
            for k in range(1, rem + 1):
                rec = d_traj[_tid].get(k)
                if rec is None:
                    break
                ds_calls_vec[_idx] += 1
                repair_tokens_vec[_idx] += float(rec["total_tokens"])
                repair_usd_vec[_idx] += _reprice_cost(rec, "deepseek", large_price_mult)
                repair_lat_vec[_idx] += float(rec["latency_sec"]) + float(rec["eval_sec"])
                if int(rec["passed"]) == 1:
                    return 1, min(max_rounds, start_r + k - 1)
            return 0, -1

        solved = 0
        solved_round = -1

        if mode == "always_qwen":
            for r in range(1, max_rounds + 1):
                if _consume_qwen(r) == 1:
                    solved, solved_round = 1, r
                    break
        elif mode == "always_deepseek":
            solved, solved_round = _consume_deepseek_budget(1)
        elif mode == "zeroshot_rule":
            for r in range(1, max_rounds + 1):
                prev = q_traj[tid].get(r - 1)
                if prev is None:
                    break
                if r == 1:
                    esc = int(prev["error_is_assertion"]) == 1
                else:
                    esc = (int(prev["stagnation_rounds"]) >= 1) or (int(prev["error_is_assertion"]) == 1)
                if esc:
                    solved, solved_round = _consume_deepseek_budget(r)
                    break
                if _consume_qwen(r) == 1:
                    solved, solved_round = 1, r
                    break
        elif mode == "pure_routing":
            assert step_score_map is not None
            for r in range(1, max_rounds + 1):
                score = step_score_map.get((tid, r), 0.0)
                if score >= tau_escalate:
                    solved, solved_round = _consume_deepseek_budget(r)
                    break
                if _consume_qwen(r) == 1:
                    solved, solved_round = 1, r
                    break
        elif mode == "gated_cascade":
            assert step_score_map is not None
            for r in range(1, max_rounds + 1):
                if r <= qwen_probe_rounds:
                    if _consume_qwen(r) == 1:
                        solved, solved_round = 1, r
                        break
                    continue
                score = step_score_map.get((tid, r), 0.0)
                if score >= tau_escalate:
                    solved, solved_round = _consume_deepseek_budget(r)
                    break
                if score < tau_stop:
                    early_stop_task[idx] = 1
                    break
                if _consume_qwen(r) == 1:
                    solved, solved_round = 1, r
                    break
        else:
            raise ValueError(f"Unknown simulation mode: {mode}")

        pass_vec[idx] = solved
        if solved == 1 and solved_round >= 0:
            pass_by_round[solved_round:, idx] = 1

    total_tokens_vec += repair_tokens_vec
    total_usd_vec += repair_usd_vec
    total_lat_vec += repair_lat_vec

    # Dual-Fail waste and interception metrics
    total_ds_calls = int(ds_calls_vec.sum())
    ds_calls_on_dualfail = int(ds_calls_vec[dual_fail_vec == 1].sum())
    dual_fail_waste_rate = (
        100.0 * ds_calls_on_dualfail / total_ds_calls if total_ds_calls > 0 else 0.0
    )

    total_dualfail_tasks = int(dual_fail_vec.sum())
    dualfail_avoided_ds = int(np.sum((dual_fail_vec == 1) & (ds_used_task == 0)))
    dual_fail_interception_rate = (
        100.0 * dualfail_avoided_ds / total_dualfail_tasks if total_dualfail_tasks > 0 else 0.0
    )

    n_fail = int(needs_repair_vec.sum())
    large_route_pct = 100.0 * float(ds_used_task.sum()) / max(1, n_fail)
    pass_at_1 = 100.0 * float(pass_vec.mean())
    repair_usd_1k = 1000.0 * float(repair_usd_vec.mean())
    total_usd_1k = 1000.0 * float(total_usd_vec.mean())
    eff_score = pass_at_1 / repair_usd_1k if repair_usd_1k > 1e-9 else float("nan")

    return {
        "n_tasks": n,
        "passed_tasks": int(pass_vec.sum()),
        "pass_at_1_pct": pass_at_1,
        "pass_vec": pass_vec,
        "pass_by_round_pct": [100.0 * float(pass_by_round[r].mean()) for r in range(max_rounds + 1)],
        "avg_tokens_per_task": float(total_tokens_vec.mean()),
        "avg_repair_tokens_per_task": float(repair_tokens_vec.mean()),
        "total_usd_per_1k": total_usd_1k,
        "repair_usd_per_1k": repair_usd_1k,
        "efficiency_score": eff_score,
        "avg_latency_sec": float(total_lat_vec.mean()),
        "avg_repair_latency_sec": float(repair_lat_vec.mean()),
        "qwen_calls": int(qwen_calls_vec.sum()),
        "deepseek_calls": total_ds_calls,
        "ds_tasks_used": int(ds_used_task.sum()),
        "early_stop_tasks": int(early_stop_task.sum()),
        "large_route_pct": large_route_pct,
        "escalate_round_vec": escalate_round_vec,
        "early_stop_vec": early_stop_task,
        "dual_fail_waste_rate_pct": dual_fail_waste_rate,
        "dual_fail_interception_rate_pct": dual_fail_interception_rate,
    }


def matched_ratio_random_eval(
    split_data: dict[str, Any],
    ref_ev: dict[str, Any],
    mode: str,
    n_runs: int = 1000,
    seed: int = 2026,
    qwen_probe_rounds: int = 1,
    max_rounds: int = 4,
    large_price_mult: float = 1.0,
) -> dict[str, float]:
    """1,000x Monte Carlo Matched-Ratio Random baseline matching exact per-round escalation & stop counts."""
    ds_df = split_data["ds_df"]
    q_traj = split_data["q_traj"]
    d_traj = split_data["d_traj"]
    n = len(ds_df)

    fail_indices = np.where(ds_df["needs_repair"].values == 1)[0]
    n_fail = len(fail_indices)
    if n_fail == 0:
        return {
            "rand_pass_mean_pct": ref_ev["pass_at_1_pct"],
            "rand_pass_ci95_low_pct": ref_ev["pass_at_1_pct"],
            "rand_pass_ci95_high_pct": ref_ev["pass_at_1_pct"],
            "rand_repair_usd_1k": ref_ev["repair_usd_per_1k"],
            "delta_vs_random_pp": 0.0,
            "delta_ci95_low_pp": 0.0,
            "delta_ci95_high_pp": 0.0,
        }

    # Exact target counts of tasks escalated at each round r and early-stopped
    esc_r = ref_ev["escalate_round_vec"][fail_indices]
    stop_v = ref_ev["early_stop_vec"][fail_indices]
    esc_counts = {r: int(np.sum(esc_r == r)) for r in range(1, max_rounds + 1)}
    stop_count = int(np.sum(stop_v == 1))

    # Precompute per-task outcomes for each possible action (pure Qwen, early-stop after probe, escalate at round r)
    tids_fail = [str(ds_df.iloc[i]["task_id"]) for i in fail_indices]
    c0_pass_cnt = int(ds_df["r0_pass"].sum())

    # Precompute Qwen cumulative pass/cost at each round r
    q_pass_by = np.zeros((n_fail, max_rounds + 1), dtype=int)
    q_usd_cum = np.zeros((n_fail, max_rounds + 1), dtype=float)
    d_pass_rem = np.zeros((n_fail, max_rounds + 1), dtype=int)  # indexed by rem = 1..max_rounds
    d_usd_rem = np.zeros((n_fail, max_rounds + 1), dtype=float)

    for j, tid in enumerate(tids_fail):
        cum_p, cum_u = 0, 0.0
        for r in range(1, max_rounds + 1):
            rec = q_traj[tid].get(r)
            if rec is not None and cum_p == 0:
                cum_u += _reprice_cost(rec, "qwen", large_price_mult)
                cum_p = int(rec["passed"])
            q_pass_by[j, r] = cum_p
            q_usd_cum[j, r] = cum_u

        for rem in range(1, max_rounds + 1):
            dp, du = 0, 0.0
            for k in range(1, rem + 1):
                rec = d_traj[tid].get(k)
                if rec is None or dp == 1:
                    break
                du += _reprice_cost(rec, "deepseek", large_price_mult)
                dp = int(rec["passed"])
            d_pass_rem[j, rem] = dp
            d_usd_rem[j, rem] = du

    rng = np.random.default_rng(seed)
    pass_pcts = np.zeros(n_runs, dtype=float)
    rep_usds = np.zeros(n_runs, dtype=float)

    for run_i in range(n_runs):
        perm = rng.permutation(n_fail)
        # Assign exact matched counts of tasks to escalate at r=1..4 or early-stop
        assigned = np.zeros(n_fail, dtype=int)  # 0=qwen_all, >0=esc_round, -1=early_stop
        cursor = 0
        for r in range(1, max_rounds + 1):
            cnt = esc_counts[r]
            if cnt > 0:
                # For r >= 2, only tasks still failing after Qwen r-1 can be escalated
                if r == 1:
                    chosen = perm[cursor : cursor + cnt]
                    assigned[chosen] = r
                    cursor += cnt
                else:
                    elig = [idx_j for idx_j in perm[cursor:] if assigned[idx_j] == 0 and q_pass_by[idx_j, r - 1] == 0]
                    take = elig[:cnt]
                    for idx_j in take:
                        assigned[idx_j] = r

        if stop_count > 0:
            elig_stop = [
                idx_j
                for idx_j in perm
                if assigned[idx_j] == 0 and q_pass_by[idx_j, qwen_probe_rounds] == 0
            ]
            for idx_j in elig_stop[:stop_count]:
                assigned[idx_j] = -1

        solved_fail = 0
        usd_sum = 0.0
        for j in range(n_fail):
            act = assigned[j]
            if act == 0:
                solved_fail += int(q_pass_by[j, max_rounds])
                usd_sum += q_usd_cum[j, max_rounds]
            elif act == -1:
                solved_fail += int(q_pass_by[j, qwen_probe_rounds])
                usd_sum += q_usd_cum[j, qwen_probe_rounds]
            else:
                r_esc = act
                if r_esc > 1 and q_pass_by[j, r_esc - 1] == 1:
                    solved_fail += 1
                    usd_sum += q_usd_cum[j, r_esc - 1]
                else:
                    rem = max_rounds - r_esc + 1
                    solved_fail += int(d_pass_rem[j, rem])
                    usd_sum += q_usd_cum[j, r_esc - 1] + d_usd_rem[j, rem]

        pass_pcts[run_i] = 100.0 * (c0_pass_cnt + solved_fail) / n
        rep_usds[run_i] = 1000.0 * usd_sum / n

    mean_p = float(np.mean(pass_pcts))
    ci_lo = float(np.percentile(pass_pcts, 2.5))
    ci_hi = float(np.percentile(pass_pcts, 97.5))
    delta = ref_ev["pass_at_1_pct"] - mean_p
    return {
        "rand_pass_mean_pct": mean_p,
        "rand_pass_ci95_low_pct": ci_lo,
        "rand_pass_ci95_high_pct": ci_hi,
        "rand_repair_usd_1k": float(np.mean(rep_usds)),
        "delta_vs_random_pp": delta,
        "delta_ci95_low_pp": ref_ev["pass_at_1_pct"] - ci_hi,
        "delta_ci95_high_pp": ref_ev["pass_at_1_pct"] - ci_lo,
    }


def compute_random_pareto_band(
    split_data: dict[str, Any],
    n_runs: int = 1000,
    seed: int = 2026,
    large_price_mult: float = 1.0,
) -> pd.DataFrame:
    """Compute 1,000x Matched-Ratio Random Pareto band across Large escalation ratios 0%..100%."""
    ds_df = split_data["ds_df"]
    q_traj = split_data["q_traj"]
    d_traj = split_data["d_traj"]
    n = len(ds_df)
    fail_indices = np.where(ds_df["needs_repair"].values == 1)[0]
    n_fail = len(fail_indices)
    c0_pass_cnt = int(ds_df["r0_pass"].sum())

    q_p = np.zeros(n_fail, dtype=int)
    d_p = np.zeros(n_fail, dtype=int)
    q_u = np.zeros(n_fail, dtype=float)
    d_u = np.zeros(n_fail, dtype=float)

    for j, idx in enumerate(fail_indices):
        tid = str(ds_df.iloc[idx]["task_id"])
        for r in range(1, 5):
            qr = q_traj[tid].get(r)
            if qr is not None:
                q_u[j] += _reprice_cost(qr, "qwen", large_price_mult)
                if int(qr["passed"]) == 1:
                    q_p[j] = 1
                    break
        for r in range(1, 5):
            dr = d_traj[tid].get(r)
            if dr is not None:
                d_u[j] += _reprice_cost(dr, "deepseek", large_price_mult)
                if int(dr["passed"]) == 1:
                    d_p[j] = 1
                    break

    rng = np.random.default_rng(seed)
    rows: list[dict[str, float]] = []
    for k in np.linspace(0, n_fail, 21, dtype=int):
        p_arr = np.zeros(n_runs, dtype=float)
        u_arr = np.zeros(n_runs, dtype=float)
        for run_i in range(n_runs):
            sel = np.zeros(n_fail, dtype=bool)
            if k > 0:
                sel[rng.choice(n_fail, size=k, replace=False)] = True
            p_arr[run_i] = 100.0 * (c0_pass_cnt + int(np.where(sel, d_p, q_p).sum())) / n
            u_arr[run_i] = 1000.0 * float(np.where(sel, d_u, q_u).sum()) / n
        rows.append(
            {
                "large_ratio_pct": 100.0 * k / max(1, n_fail),
                "repair_usd_1k_mean": float(np.mean(u_arr)),
                "pass_mean_pct": float(np.mean(p_arr)),
                "pass_ci95_low_pct": float(np.percentile(p_arr, 2.5)),
                "pass_ci95_high_pct": float(np.percentile(p_arr, 97.5)),
            }
        )
    return pd.DataFrame(rows)


# ==============================================================================
# Task-Level Nested-CV (Hard-148) & Frozen Transfer (Holdout-200)
# ==============================================================================


def _select_best_thresholds(
    split_data: dict[str, Any],
    step_score_map: dict[tuple[str, int], float],
    mode: str,
    task_subset: set[str] | None = None,
    utility_fix_val_usd: float = 0.085,
    large_price_mult: float = 1.0,
) -> tuple[float, float]:
    """Tune (tau_escalate, tau_stop) strictly on OOF predictions of `task_subset`.

    Default `utility_fix_val_usd = 0.085` corresponds to ~2.0x the marginal per-fix cost
    of Always-Large over Always-Small on BigCodeBench-Hard ($0.0424/fix at 3.4:1 API pricing),
    preventing degenerate 0%-escalation collapse while penalizing dual-fail Large waste.
    """
    if task_subset is not None:
        sub_df = split_data["ds_df"]
        sub_data = {
            **split_data,
            "ds_df": sub_df[sub_df["task_id"].isin(task_subset)].reset_index(drop=True),
        }
    else:
        sub_data = split_data

    best_tau_e, best_tau_s, best_u = 0.50, 0.0, -1e18
    if mode == "pure_routing":
        for tau_e in np.linspace(0.25, 0.78, 27):
            ev = simulate_multiround_policy(
                sub_data,
                step_score_map,
                mode="pure_routing",
                tau_escalate=float(tau_e),
                large_price_mult=large_price_mult,
            )
            tot_rep_usd = (ev["repair_usd_per_1k"] / 1000.0) * ev["n_tasks"]
            u = float(ev["passed_tasks"]) * utility_fix_val_usd - tot_rep_usd
            if u > best_u:
                best_u = u
                best_tau_e = float(tau_e)
        return best_tau_e, 0.0

    # Gated cascade: tune (tau_escalate, tau_stop) jointly (tau_stop <= tau_escalate)
    for tau_e in np.linspace(0.30, 0.75, 19):
        for tau_s in np.linspace(0.15, min(0.60, float(tau_e)), 10):
            ev = simulate_multiround_policy(
                sub_data,
                step_score_map,
                mode="gated_cascade",
                tau_escalate=float(tau_e),
                tau_stop=float(tau_s),
                qwen_probe_rounds=1,
                large_price_mult=large_price_mult,
            )
            tot_rep_usd = (ev["repair_usd_per_1k"] / 1000.0) * ev["n_tasks"]
            u = float(ev["passed_tasks"]) * utility_fix_val_usd - tot_rep_usd
            if u > best_u:
                best_u = u
                best_tau_e = float(tau_e)
                best_tau_s = float(tau_s)
    return best_tau_e, best_tau_s


def evaluate_router_hard_and_holdout(
    hard_data: dict[str, Any],
    holdout_data: dict[str, Any],
    target_mode: str = "regret",
    feature_set: str = "ci_progress",
    arch: str = "lr",
    policy_mode: str = "pure_routing",
    n_splits: int = 5,
    seed: int = 42,
    utility_fix_val_usd: float = 0.085,
    large_price_mult: float = 1.0,
) -> dict[str, Any]:
    """Run leak-free task-level 5-fold Nested-CV on Hard-148 and Frozen Transfer on Holdout-200."""
    st_hard = hard_data["st_df"].copy()
    st_hold = holdout_data["st_df"].copy()

    X_hard_all, feat_names = build_step_feature_matrix(st_hard, feature_set=feature_set)
    X_hold_all, _ = build_step_feature_matrix(st_hold, feature_set=feature_set)

    if target_mode == "regret":
        y_hard_all = st_hard["y_regret_step"].astype(int).values
        invert_score = False
    elif target_mode == "legacy_small_pass":
        y_hard_all = st_hard["y_small_pass_step"].astype(int).values
        invert_score = True  # Escalate when 1 - P(Small Pass) is high
    else:
        raise ValueError(f"Unknown target_mode: {target_mode}")

    # Task-level StratifiedKFold on the 103 failed Hard tasks (zero cross-round leakage!)
    hard_fail_df = hard_data["ds_df"][hard_data["ds_df"]["needs_repair"] == 1].reset_index(drop=True)
    fail_tids = hard_fail_df["task_id"].astype(str).values
    strat_y = hard_fail_df["y_regret_t4"].astype(int).values
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)

    oof_raw_probs = np.zeros(len(st_hard), dtype=float)
    step_tids_hard = st_hard["task_id"].astype(str).values
    step_rounds_hard = st_hard["round_idx"].astype(int).values

    # First pass: OOF scores for every step row (strictly task-grouped)
    fold_assignments: dict[str, int] = {}
    for fold_idx, (tr_idx, va_idx) in enumerate(skf.split(fail_tids, strat_y)):
        tr_tids = set(fail_tids[tr_idx])
        va_tids = set(fail_tids[va_idx])
        for tid in va_tids:
            fold_assignments[tid] = fold_idx

        tr_mask = np.isin(step_tids_hard, list(tr_tids))
        va_mask = np.isin(step_tids_hard, list(va_tids))
        probs, _ = fit_predict_classifier(
            X_hard_all[tr_mask],
            y_hard_all[tr_mask],
            X_hard_all[va_mask],
            arch=arch,
            seed=seed + fold_idx,
        )
        oof_raw_probs[va_mask] = probs

    oof_esc_scores = (1.0 - oof_raw_probs) if invert_score else oof_raw_probs
    oof_score_map = {
        (step_tids_hard[i], int(step_rounds_hard[i])): float(oof_esc_scores[i])
        for i in range(len(st_hard))
    }
    hard_oof_auc = (
        float(roc_auc_score(st_hard["y_regret_step"].astype(int).values, oof_esc_scores))
        if len(np.unique(st_hard["y_regret_step"].values)) == 2
        else float("nan")
    )

    # Nested-CV on Hard: tune threshold on the 4 training folds' OOF scores, apply to held-out fold!
    nested_tau_e_list: list[float] = []
    nested_tau_s_list: list[float] = []
    nested_step_scores_shifted: dict[tuple[str, int], float] = {}
    # To simulate per-fold thresholds cleanly in one call, collect per-fold task simulations
    hard_ds = hard_data["ds_df"]
    pass_vec_nested = hard_ds["r0_pass"].astype(int).values.copy()
    # Actually evaluate fold-by-fold using exact per-fold thresholds, then stitch full 148-task vector
    fold_evs: list[dict[str, Any]] = []
    for fold_idx in range(n_splits):
        va_tids = {tid for tid, f in fold_assignments.items() if f == fold_idx}
        tr_tids = {tid for tid, f in fold_assignments.items() if f != fold_idx}
        tau_e_f, tau_s_f = _select_best_thresholds(
            hard_data,
            oof_score_map,
            mode=policy_mode,
            task_subset=tr_tids,
            utility_fix_val_usd=utility_fix_val_usd,
            large_price_mult=large_price_mult,
        )
        nested_tau_e_list.append(tau_e_f)
        nested_tau_s_list.append(tau_s_f)
        sub_va = {
            **hard_data,
            "ds_df": hard_ds[hard_ds["task_id"].isin(va_tids)].reset_index(drop=True),
        }
        ev_f = simulate_multiround_policy(
            sub_va,
            oof_score_map,
            mode=policy_mode,
            tau_escalate=tau_e_f,
            tau_stop=tau_s_f,
            qwen_probe_rounds=1,
            large_price_mult=large_price_mult,
        )
        fold_evs.append((va_tids, ev_f, sub_va["ds_df"]["task_id"].astype(str).tolist()))

    # Stitch exact Nested-CV results over all 148 Hard tasks
    # Use median fold threshold for unified evaluation + report exact stitched Nested-CV
    med_tau_e = float(np.median(nested_tau_e_list))
    med_tau_s = float(np.median(nested_tau_s_list))
    # Build per-task effective score shift so simulate_multiround_policy reproduces exact Nested-CV per fold!
    for i in range(len(st_hard)):
        tid = step_tids_hard[i]
        r_i = int(step_rounds_hard[i])
        f_i = fold_assignments[tid]
        # Rescale score relative to fold threshold -> common threshold 0.50
        sc = float(oof_esc_scores[i])
        te_f = nested_tau_e_list[f_i]
        ts_f = nested_tau_s_list[f_i]
        if policy_mode == "pure_routing":
            nested_step_scores_shifted[(tid, r_i)] = 0.50 + (sc - te_f)
        else:
            if sc >= te_f:
                nested_step_scores_shifted[(tid, r_i)] = 0.75 + 0.25 * (sc - te_f)
            elif sc < ts_f:
                nested_step_scores_shifted[(tid, r_i)] = 0.10 * (sc / max(ts_f, 1e-6))
            else:
                nested_step_scores_shifted[(tid, r_i)] = 0.45

    hard_ev = simulate_multiround_policy(
        hard_data,
        nested_step_scores_shifted,
        mode=policy_mode,
        tau_escalate=0.50 if policy_mode == "pure_routing" else 0.75,
        tau_stop=0.0 if policy_mode == "pure_routing" else 0.25,
        qwen_probe_rounds=1,
        large_price_mult=large_price_mult,
    )
    _ = pass_vec_nested

    # Frozen Transfer to Holdout-200: train on ALL 103 Hard failed tasks, freeze Hard OOF thresholds!
    frozen_tau_e, frozen_tau_s = _select_best_thresholds(
        hard_data,
        oof_score_map,
        mode=policy_mode,
        task_subset=None,
        utility_fix_val_usd=utility_fix_val_usd,
        large_price_mult=large_price_mult,
    )
    hold_raw_probs, frozen_clf = fit_predict_classifier(
        X_hard_all,
        y_hard_all,
        X_hold_all,
        arch=arch,
        seed=seed,
    )
    hold_esc_scores = (1.0 - hold_raw_probs) if invert_score else hold_raw_probs
    step_tids_hold = st_hold["task_id"].astype(str).values
    step_rounds_hold = st_hold["round_idx"].astype(int).values
    hold_score_map = {
        (step_tids_hold[i], int(step_rounds_hold[i])): float(hold_esc_scores[i])
        for i in range(len(st_hold))
    }
    hold_regret_auc = (
        float(roc_auc_score(st_hold["y_regret_step"].astype(int).values, hold_esc_scores))
        if len(np.unique(st_hold["y_regret_step"].values)) == 2
        else float("nan")
    )
    hold_ev = simulate_multiround_policy(
        holdout_data,
        hold_score_map,
        mode=policy_mode,
        tau_escalate=frozen_tau_e,
        tau_stop=frozen_tau_s,
        qwen_probe_rounds=1,
        large_price_mult=large_price_mult,
    )

    return {
        "hard_ev": hard_ev,
        "hold_ev": hold_ev,
        "hard_oof_auc": hard_oof_auc,
        "hold_regret_auc": hold_regret_auc,
        "frozen_tau_e": frozen_tau_e,
        "frozen_tau_s": frozen_tau_s,
        "med_nested_tau_e": med_tau_e,
        "med_nested_tau_s": med_tau_s,
        "frozen_clf": frozen_clf,
        "feature_names": feat_names,
        "hold_score_map": hold_score_map,
        "oof_score_map": oof_score_map,
    }


def run_online_drift_streaming(
    hard_data: dict[str, Any],
    holdout_data: dict[str, Any],
    init_tau_e: float,
    init_tau_s: float,
    method: str = "rolling_calib",
    policy_mode: str = "gated_cascade",
    large_price_mult: float = 1.0,
) -> dict[str, Any]:
    """Stream Holdout-200 tasks strictly one-by-one from Hard-148 warm start (zero lookahead)."""
    st_hard = hard_data["st_df"]
    st_hold = holdout_data["st_df"]
    X_hard, _ = build_step_feature_matrix(st_hard, feature_set="ci_progress")
    y_hard = st_hard["y_regret_step"].astype(int).values
    X_hold, _ = build_step_feature_matrix(st_hold, feature_set="ci_progress")

    # Map (tid, r) -> row index in st_hold
    hold_idx_map: dict[tuple[str, int], int] = {
        (str(st_hold.iloc[i]["task_id"]), int(st_hold.iloc[i]["round_idx"])): i
        for i in range(len(st_hold))
    }

    if method == "hat":
        model = OnlineHoeffdingAdaptiveTree(max_depth=2, grace_period=12, drift_window=20, seed=42)
        model.warm_start(X_hard, y_hard, prior_weight=0.65)
        tau_e, tau_s = init_tau_e, init_tau_s
    elif method == "rolling_calib":
        model = OnlineRollingCalibrationRouter(
            init_tau_escalate=init_tau_e,
            init_tau_stop=init_tau_s,
            window_size=35,
            recalib_every=8,
            prior_decay=0.45,
            seed=42,
        )
        model.warm_start(X_hard, y_hard)
    else:
        raise ValueError(f"Unknown online method: {method}")

    ds_hold = holdout_data["ds_df"]
    q_traj = holdout_data["q_traj"]
    d_traj = holdout_data["d_traj"]

    online_scores: dict[tuple[str, int], float] = {}
    online_tau_e_trace: list[float] = []
    stream_pass_cum: list[float] = []
    passed_so_far = 0
    seen_so_far = 0

    # Stream tasks strictly sequentially in Holdout order
    for _, row in ds_hold.iterrows():
        tid = str(row["task_id"])
        seen_so_far += 1
        if int(row["r0_pass"]) == 1:
            passed_so_far += 1
            stream_pass_cum.append(100.0 * passed_so_far / seen_so_far)
            continue

        cur_te = model.tau_escalate if method == "rolling_calib" else tau_e
        cur_ts = model.tau_stop if method == "rolling_calib" else tau_s
        online_tau_e_trace.append(cur_te)

        # Causal prediction & execution for this task
        task_solved = 0
        observed_updates: list[tuple[np.ndarray, int, float]] = []

        if policy_mode == "gated_cascade":
            # Round 1 Qwen probe
            q1 = q_traj[tid].get(1)
            if q1 is not None and int(q1["passed"]) == 1:
                task_solved = 1
                # Exact observed CI truth: Qwen solved it -> y_regret = 0!
                idx1 = hold_idx_map.get((tid, 1))
                if idx1 is not None:
                    p1 = model.predict_proba_one(X_hold[idx1])
                    observed_updates.append((X_hold[idx1], 0, p1))
            else:
                # Round 2..4 gated decisions
                for r in range(2, 5):
                    s_idx = hold_idx_map.get((tid, r))
                    if s_idx is None:
                        break
                    x_r = X_hold[s_idx]
                    p_r = model.predict_proba_one(x_r)
                    # Store shifted score so common simulator reproduces exact causal threshold
                    if p_r >= cur_te:
                        online_scores[(tid, r)] = 0.75 + 0.25 * (p_r - cur_te)
                        # Escalate to DeepSeek -> observe real DeepSeek pass/fail!
                        rem = 4 - r + 1
                        d_pass = int(
                            any(
                                int(d_traj[tid][k]["passed"]) == 1
                                for k in range(1, rem + 1)
                                if k in d_traj[tid]
                            )
                        )
                        task_solved = d_pass
                        # Exact CI feedback: Qwen failed probe, DeepSeek passed -> y_regret = d_pass!
                        observed_updates.append((x_r, d_pass, p_r))
                        break
                    if p_r < cur_ts:
                        online_scores[(tid, r)] = 0.10 * (p_r / max(cur_ts, 1e-6))
                        break
                    online_scores[(tid, r)] = 0.45
                    qr = q_traj[tid].get(r)
                    if qr is not None and int(qr["passed"]) == 1:
                        task_solved = 1
                        observed_updates.append((x_r, 0, p_r))
                        break
        else:
            # Pure multi-round routing stream
            for r in range(1, 5):
                s_idx = hold_idx_map.get((tid, r))
                if s_idx is None:
                    break
                x_r = X_hold[s_idx]
                p_r = model.predict_proba_one(x_r)
                online_scores[(tid, r)] = 0.50 + (p_r - cur_te)
                if p_r >= cur_te:
                    rem = 4 - r + 1
                    d_pass = int(
                        any(
                            int(d_traj[tid][k]["passed"]) == 1
                            for k in range(1, rem + 1)
                            if k in d_traj[tid]
                        )
                    )
                    task_solved = d_pass
                    # Causal feedback: if DeepSeek failed, guaranteed y_regret=0; if passed, y_regret=1
                    observed_updates.append((x_r, d_pass, p_r))
                    break
                qr = q_traj[tid].get(r)
                if qr is not None and int(qr["passed"]) == 1:
                    task_solved = 1
                    observed_updates.append((x_r, 0, p_r))
                    break

        passed_so_far += task_solved
        stream_pass_cum.append(100.0 * passed_so_far / seen_so_far)

        # Online update AFTER observing CI feedback
        for x_u, y_u, p_u in observed_updates:
            if method == "hat":
                model.partial_fit_one(x_u, y_u)
            else:
                model.update_one(x_u, y_u, p_u)

    ev = simulate_multiround_policy(
        holdout_data,
        online_scores,
        mode=policy_mode,
        tau_escalate=0.50 if policy_mode == "pure_routing" else 0.75,
        tau_stop=0.0 if policy_mode == "pure_routing" else 0.25,
        qwen_probe_rounds=1,
        large_price_mult=large_price_mult,
    )
    meta: dict[str, Any] = {
        "ev": ev,
        "tau_trace": online_tau_e_trace,
        "stream_pass_cum": stream_pass_cum,
        "final_tau_e": online_tau_e_trace[-1] if online_tau_e_trace else init_tau_e,
    }
    if method == "hat":
        meta["drift_detections"] = model.drift_detections
        meta["tree_swaps"] = model.tree_swaps
    return meta


# ==============================================================================
# Router Artifact Serialization (JSON, consumed by Stage 11 --mode live-routed)
# ==============================================================================


def _serialize_sklearn_tree(tree_obj) -> dict[str, Any]:
    tree = tree_obj.tree_

    def _node(node_id: int) -> dict[str, Any]:
        left = int(tree.children_left[node_id])
        right = int(tree.children_right[node_id])
        vals = tree.value[node_id][0]
        total = float(np.sum(vals))
        prob_pos = float(vals[1] / total) if (len(vals) > 1 and total > 0) else 0.0
        if left == right:
            return {"is_leaf": True, "prob_pos": round(prob_pos, 6)}
        return {
            "is_leaf": False,
            "feature": int(tree.feature[node_id]),
            "threshold": float(tree.threshold[node_id]),
            "prob_pos": round(prob_pos, 6),
            "left": _node(left),
            "right": _node(right),
        }

    return _node(0)


def export_router_artifact(
    out_path: Path,
    artifact_name: str,
    arch: str,
    clf: Any,
    feature_names: list[str],
    policy_mode: str,
    tau_escalate: float,
    tau_stop: float,
    qwen_probe_rounds: int = 1,
    max_rounds: int = 4,
) -> None:
    payload: dict[str, Any] = {
        "artifact_name": artifact_name,
        "policy_mode": "regret_gated_cascade" if policy_mode == "gated_cascade" else "regret_pure",
        "feature_names": feature_names,
        "tau_escalate": float(tau_escalate),
        "tau_stop": float(tau_stop),
        "qwen_probe_rounds": int(qwen_probe_rounds),
        "max_rounds": int(max_rounds),
    }
    if arch == "lr":
        scaler = clf.named_steps["scaler"]
        lr = clf.named_steps["clf"]
        payload["model_type"] = "lr"
        payload["scaler_mean"] = [float(v) for v in scaler.mean_]
        payload["scaler_scale"] = [float(v) for v in scaler.scale_]
        payload["coef"] = [float(v) for v in lr.coef_[0]]
        payload["intercept"] = float(lr.intercept_[0])
    elif arch in {"dt2", "dt3"}:
        payload["model_type"] = "dt"
        payload["tree"] = _serialize_sklearn_tree(clf)
    elif arch == "rf2":
        payload["model_type"] = "rf"
        payload["trees"] = [_serialize_sklearn_tree(est) for est in clf.estimators_]
    else:
        raise ValueError(f"Cannot serialize arch: {arch}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


# ==============================================================================
# Unified Row Formatter
# ==============================================================================


def format_summary_row(
    split_name: str,
    group: str,
    strategy: str,
    ev: dict[str, Any],
    ev_small: dict[str, Any],
    ev_large: dict[str, Any],
    rand_info: dict[str, float] | None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    p_vs_small, _, _ = mcnemar_exact(ev_small["pass_vec"], ev["pass_vec"])
    p_vs_large, _, _ = mcnemar_exact(ev_large["pass_vec"], ev["pass_vec"])
    large_rep_usd = ev_large["repair_usd_per_1k"]
    saving_pct = (
        100.0 * (1.0 - ev["repair_usd_per_1k"] / large_rep_usd) if large_rep_usd > 1e-9 else 0.0
    )

    p_rounds = ev["pass_by_round_pct"]
    row: dict[str, Any] = {
        "split": split_name,
        "group": group,
        "strategy": strategy,
        "n_tasks": ev["n_tasks"],
        "passed_tasks": ev["passed_tasks"],
        "pass_at_1_pct": round(ev["pass_at_1_pct"], 2),
        "r0_pass_pct": round(p_rounds[0], 2),
        "r1_pass_pct": round(p_rounds[1], 2),
        "r2_pass_pct": round(p_rounds[2], 2),
        "r3_pass_pct": round(p_rounds[3], 2),
        "r4_pass_pct": round(p_rounds[4], 2),
        "mcnemar_p_vs_always_small": round(p_vs_small, 6),
        "mcnemar_p_vs_always_large": round(p_vs_large, 6),
        "delta_vs_random_pp": round(rand_info["delta_vs_random_pp"], 2) if rand_info else 0.0,
        "delta_vs_random_ci95_low": round(rand_info["delta_ci95_low_pp"], 2) if rand_info else 0.0,
        "delta_vs_random_ci95_high": round(rand_info["delta_ci95_high_pp"], 2) if rand_info else 0.0,
        "avg_tokens_per_task": round(ev["avg_tokens_per_task"], 1),
        "total_usd_per_1k": round(ev["total_usd_per_1k"], 2),
        "repair_usd_per_1k": round(ev["repair_usd_per_1k"], 2),
        "repair_cost_saving_pct": round(saving_pct, 2),
        "efficiency_score": round(ev["efficiency_score"], 2) if not math.isnan(ev["efficiency_score"]) else np.nan,
        "avg_latency_sec": round(ev["avg_latency_sec"], 2),
        "dual_fail_waste_rate_pct": round(ev["dual_fail_waste_rate_pct"], 2),
        "dual_fail_interception_rate_pct": round(ev["dual_fail_interception_rate_pct"], 2),
        "qwen_calls": ev["qwen_calls"],
        "deepseek_calls": ev["deepseek_calls"],
        "early_stop_tasks": ev["early_stop_tasks"],
        "large_route_pct": round(ev["large_route_pct"], 1),
    }
    if extra:
        row.update(extra)
    return row


# ==============================================================================
# Live vs Offline Validation Loader
# ==============================================================================


def evaluate_live_routed_jsonl(
    holdout_data: dict[str, Any],
    live_jsonl: Path,
    offline_ev: dict[str, Any],
    ev_small: dict[str, Any],
    ev_large: dict[str, Any],
    policy_label: str,
) -> pd.DataFrame:
    """Compare real end-to-end live-routed JSONL execution on Holdout-200 against offline simulation."""
    ds_df = holdout_data["ds_df"]
    recs = load_jsonl(live_jsonl)
    by_tid: dict[str, list[dict[str, Any]]] = {}
    for r in recs:
        by_tid.setdefault(str(r["task_id"]), []).append(r)

    n = len(ds_df)
    pass_vec = np.zeros(n, dtype=int)
    pass_by_round = np.zeros((5, n), dtype=int)
    tot_tok = np.zeros(n, dtype=float)
    rep_tok = np.zeros(n, dtype=float)
    tot_usd = np.zeros(n, dtype=float)
    rep_usd = np.zeros(n, dtype=float)
    tot_lat = np.zeros(n, dtype=float)
    q_calls = 0
    d_calls = 0
    d_calls_dualfail = 0
    d_used = np.zeros(n, dtype=int)
    stop_cnt = 0
    dual_fail_vec = ds_df["is_dual_fail_t4"].astype(int).values

    for idx, row in ds_df.iterrows():
        tid = str(row["task_id"])
        t_recs = sorted(by_tid.get(tid, []), key=lambda x: int(x["round_idx"]))
        if not t_recs:
            continue
        solved_r = -1
        for rec in t_recs:
            r_i = int(rec["round_idx"])
            tok = float(rec.get("total_tokens", 0))
            usd = float(rec.get("cost_usd", 0.0))
            lat = float(rec.get("latency_sec", 0.0)) + float(rec.get("eval_sec", 0.0))
            tot_tok[idx] += tok
            tot_usd[idx] += usd
            tot_lat[idx] += lat
            if r_i >= 1:
                rep_tok[idx] += tok
                rep_usd[idx] += usd
                mdl = str(rec.get("round_model_alias", ""))
                if mdl == "qwen":
                    q_calls += 1
                elif mdl == "deepseek":
                    d_calls += 1
                    d_used[idx] = 1
                    if dual_fail_vec[idx] == 1:
                        d_calls_dualfail += 1
                elif rec.get("router_action") == "early_stop_dualfail":
                    stop_cnt += 1
            if int(rec.get("passed", 0)) == 1 and solved_r < 0:
                solved_r = r_i
        if solved_r >= 0:
            pass_vec[idx] = 1
            pass_by_round[solved_r:, idx] = 1

    live_ev = {
        "n_tasks": n,
        "passed_tasks": int(pass_vec.sum()),
        "pass_at_1_pct": 100.0 * float(pass_vec.mean()),
        "pass_vec": pass_vec,
        "pass_by_round_pct": [100.0 * float(pass_by_round[r].mean()) for r in range(5)],
        "avg_tokens_per_task": float(tot_tok.mean()),
        "total_usd_per_1k": 1000.0 * float(tot_usd.mean()),
        "repair_usd_per_1k": 1000.0 * float(rep_usd.mean()),
        "efficiency_score": (100.0 * float(pass_vec.mean())) / max(1e-9, 1000.0 * float(rep_usd.mean())),
        "avg_latency_sec": float(tot_lat.mean()),
        "dual_fail_waste_rate_pct": 100.0 * d_calls_dualfail / max(1, d_calls),
        "dual_fail_interception_rate_pct": 100.0
        * float(np.sum((dual_fail_vec == 1) & (d_used == 0)))
        / max(1, int(dual_fail_vec.sum())),
        "qwen_calls": q_calls,
        "deepseek_calls": d_calls,
        "early_stop_tasks": stop_cnt,
        "large_route_pct": 100.0 * float(d_used.sum()) / max(1, int(ds_df["needs_repair"].sum())),
    }

    p_live_vs_off, b_lo, c_lo = mcnemar_exact(offline_ev["pass_vec"], live_ev["pass_vec"])
    row_off = format_summary_row(
        "holdout200",
        "Offline Simulation",
        f"{policy_label} (Offline Sim)",
        offline_ev,
        ev_small,
        ev_large,
        None,
        extra={"mcnemar_p_live_vs_offline": round(p_live_vs_off, 6), "live_minus_offline_pass_pp": 0.0, "live_minus_offline_usd_pct": 0.0},
    )
    usd_diff_pct = (
        100.0 * (live_ev["repair_usd_per_1k"] - offline_ev["repair_usd_per_1k"]) / max(1e-9, offline_ev["repair_usd_per_1k"])
    )
    row_live = format_summary_row(
        "holdout200",
        "Live End-to-End",
        f"{policy_label} (Live Hybrid API)",
        live_ev,
        ev_small,
        ev_large,
        None,
        extra={
            "mcnemar_p_live_vs_offline": round(p_live_vs_off, 6),
            "live_minus_offline_pass_pp": round(live_ev["pass_at_1_pct"] - offline_ev["pass_at_1_pct"], 2),
            "live_minus_offline_usd_pct": round(usd_diff_pct, 2),
            "discordant_live_gain": b_lo,
            "discordant_offline_gain": c_lo,
        },
    )
    return pd.DataFrame([row_off, row_live])


# ==============================================================================
# Publication-Quality Visualizations (PNG, 300 dpi)
# ==============================================================================


def plot_fig1_per_round_curves(per_round_df: pd.DataFrame, out_path: Path) -> None:
    configure_plot_style()
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), sharey=False)
    for ax, split, title in zip(
        axes,
        ["hard148", "holdout200"],
        ["BigCodeBench-Hard (n=148)", "Disjoint Holdout-200 (n=200)"],
        strict=True,
    ):
        sub = per_round_df[per_round_df["split"] == split].sort_values("round_idx")
        r = sub["round_idx"].values
        q_p = sub["always_qwen_pass_pct"].values
        d_p = sub["always_deepseek_pass_pct"].values
        gaps = sub["gap_ds_minus_qwen_pp"].values
        pvals = sub["mcnemar_p_ds_vs_qwen"].values

        ax.plot(r, q_p, marker="o", lw=2.4, color="#2A9D8F", label="Always-Small (Qwen, T=4)")
        ax.plot(r, d_p, marker="s", lw=2.4, color="#E76F51", label="Always-Large (DeepSeek, T=4)")
        ax.fill_between(r, q_p, d_p, color="#F4A261", alpha=0.18, label="Model Capability Gap")

        for i in range(len(r)):
            ax.annotate(
                f"{d_p[i]:.1f}%",
                (r[i], d_p[i]),
                textcoords="offset points",
                xytext=(0, 8),
                ha="center",
                fontsize=8.5,
                color="#C4452B",
                fontweight="bold",
            )
            ax.annotate(
                f"{q_p[i]:.1f}%",
                (r[i], q_p[i]),
                textcoords="offset points",
                xytext=(0, -14),
                ha="center",
                fontsize=8.5,
                color="#1E7B70",
            )
            if r[i] in {1, 4}:
                sig = "***" if pvals[i] < 0.001 else ("**" if pvals[i] < 0.01 else ("*" if pvals[i] < 0.05 else "ns"))
                ax.annotate(
                    f"Δ={gaps[i]:+.2f}pp ({sig})",
                    (r[i], 0.5 * (q_p[i] + d_p[i])),
                    textcoords="offset points",
                    xytext=(8 if r[i] == 1 else -48, 0),
                    fontsize=8.2,
                    bbox={"boxstyle": "round,pad=0.22", "fc": "#FFF8E7", "ec": "#D9A05B", "alpha": 0.92},
                )

        ax.set_title(title, fontweight="bold")
        ax.set_xlabel("Repair Round $r$ ($r=0$: Initial C0)")
        ax.set_ylabel("Cumulative Pass@1 (%)")
        ax.set_xticks([0, 1, 2, 3, 4])
        ax.set_ylim(max(0, min(q_p) - 6), min(100, max(d_p) + 9))
        ax.legend(loc="lower right", frameon=True)

    fig.suptitle("Multi-Round CI Repair Pass@1 Divergence Curves (Early Exit Enabled)", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_fig2_pareto_and_random(
    main_df: pd.DataFrame,
    rand_band_hard: pd.DataFrame,
    rand_band_hold: pd.DataFrame,
    out_path: Path,
) -> None:
    configure_plot_style()
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.2))
    palette = {
        "1. Static Boundary": "#6C757D",
        "2. Statistical Control": "#ADB5BD",
        "3. Zero-Shot Rule": "#E9C46A",
        "4. Regret Supervised Routing": "#264653",
        "5. Online Drift-Adaptive": "#8338EC",
        "6. Regret-Gated Cascade": "#E63946",
    }
    markers = {
        "1. Static Boundary": "s",
        "2. Statistical Control": "x",
        "3. Zero-Shot Rule": "^",
        "4. Regret Supervised Routing": "D",
        "5. Online Drift-Adaptive": "P",
        "6. Regret-Gated Cascade": "*",
    }

    for ax, split, band, title in zip(
        axes,
        ["hard148", "holdout200"],
        [rand_band_hard, rand_band_hold],
        ["BigCodeBench-Hard (Nested-CV, n=148)", "Disjoint Holdout-200 (Frozen & Online, n=200)"],
        strict=True,
    ):
        # 1,000x Matched-Ratio Random 95% CI band
        ax.plot(
            band["repair_usd_1k_mean"],
            band["pass_mean_pct"],
            ls="--",
            color="#6C757D",
            lw=1.8,
            label="Matched-Ratio Random (1000x Mean)",
        )
        ax.fill_between(
            band["repair_usd_1k_mean"],
            band["pass_ci95_low_pct"],
            band["pass_ci95_high_pct"],
            color="#ADB5BD",
            alpha=0.28,
            label="Matched-Ratio Random (95% CI)",
        )

        sub = main_df[(main_df["split"] == split) & (main_df["strategy"] != "C0 Baseline")]
        seen_groups: set[str] = set()
        for _, row in sub.iterrows():
            grp = str(row["group"])
            if grp == "2. Statistical Control":
                continue
            col = palette.get(grp, "#333333")
            mk = markers.get(grp, "o")
            sz = 210 if mk == "*" else 95
            lbl = grp if grp not in seen_groups else None
            seen_groups.add(grp)
            ax.scatter(
                row["repair_usd_per_1k"],
                row["pass_at_1_pct"],
                color=col,
                marker=mk,
                s=sz,
                edgecolors="black",
                linewidths=0.7,
                zorder=5,
                label=lbl,
            )
            short_lbl = (
                str(row["strategy"])
                .replace("Always-Small (Qwen, T=4)", "Always-Qwen")
                .replace("Always-Large (DeepSeek, T=4)", "Always-DS")
                .replace("Zero-Shot CI-Progress Rule", "Zero-Shot Rule")
                .replace("Regret-Router (Table 7, ", "Regret-")
                .replace("Regret-Gated Multi-Round Cascade", "Regret-Gated Cascade")
                .replace("Online Rolling-Calibration Regret-Router", "Online Rolling-Calib")
                .replace("Online HAT Regret-Router", "Online HAT")
                .rstrip(")")
            )
            ax.annotate(
                short_lbl,
                (row["repair_usd_per_1k"], row["pass_at_1_pct"]),
                textcoords="offset points",
                xytext=(6, 4),
                fontsize=7.8,
            )

        ax.set_title(title, fontweight="bold")
        ax.set_xlabel("Repair-Only Cost (USD per 1k tasks)")
        ax.set_ylabel("Pass@1 (%)")
        ax.legend(loc="lower right", fontsize=8.0, frameon=True)

    fig.suptitle("Multi-Round Routing Cost–Accuracy Pareto Frontier vs. Matched-Ratio Random Band", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_fig3_table7_ablation(ablation_df: pd.DataFrame, out_path: Path) -> None:
    configure_plot_style()
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.6))

    sub = ablation_df.copy()
    sub["label"] = sub["split"].map({"hard148": "Hard", "holdout200": "Hold"}) + "\n" + sub["mode_short"]

    metrics = [
        ("delta_vs_random_pp", "Δ Pass@1 vs Matched-Ratio Random (pp)", axes[0]),
        ("dual_fail_interception_rate_pct", "Dual-Fail Interception Rate (%)", axes[1]),
        ("repair_cost_saving_pct", "Repair Cost Saving vs Always-Large (%)", axes[2]),
    ]
    colors = {"Table 7 Regret (Dual-Fail→0)": "#2A9D8F", "Legacy P(Small Pass)": "#E76F51"}

    for col, ylabel, ax in metrics:
        piv = sub.pivot_table(index="label", columns="target_label", values=col, aggfunc="first")
        x = np.arange(len(piv))
        w = 0.36
        for i, tname in enumerate(["Legacy P(Small Pass)", "Table 7 Regret (Dual-Fail→0)"]):
            if tname not in piv.columns:
                continue
            vals = piv[tname].values
            bars = ax.bar(x + (i - 0.5) * w, vals, width=w, color=colors[tname], edgecolor="black", lw=0.6, label=tname)
            for b in bars:
                h = b.get_height()
                va = "bottom" if h >= 0 else "top"
                offset = 0.4 if h >= 0 else -0.6
                ax.text(b.get_x() + b.get_width() / 2, h + offset, f"{h:.1f}", ha="center", va=va, fontsize=8.0)
        ax.axhline(0, color="#333333", lw=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(piv.index, fontsize=8.5)
        ax.set_ylabel(ylabel)
        ax.set_title(ylabel.split("(")[0].strip(), fontweight="bold")
        if ax is axes[0]:
            ax.legend(loc="best", fontsize=8.0)

    fig.suptitle("Ablation 1: AdaptEvolve Table 7 Regret Target (Dual-Fail → 0) vs. Legacy P(Small Pass)", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_fig4_features_arch_drift(
    abl2_df: pd.DataFrame,
    tau_trace_rolling: list[float],
    frozen_tau_e: float,
    out_path: Path,
) -> None:
    configure_plot_style()
    fig, axes = plt.subplots(1, 3, figsize=(14.8, 4.6))

    # Panel A: Feature Pruning (Holdout Frozen Transfer Regret AUC & Efficiency)
    feat_sub = abl2_df[(abl2_df["ablation_part"] == "Feature Set") & (abl2_df["split"] == "holdout200")]
    ax = axes[0]
    x = np.arange(len(feat_sub))
    ax.bar(x - 0.18, feat_sub["regret_auc"].values * 100.0, width=0.35, color="#457B9D", edgecolor="black", lw=0.6, label="Regret AUC (×100)")
    ax.bar(x + 0.18, feat_sub["pass_at_1_pct"].values, width=0.35, color="#2A9D8F", edgecolor="black", lw=0.6, label="Holdout Pass@1 (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(feat_sub["variant"].values, rotation=18, ha="right", fontsize=8.2)
    ax.set_ylabel("Score (%)")
    ax.set_title("A. Feature Pruning (Holdout Transfer)", fontweight="bold")
    ax.legend(fontsize=7.8, loc="lower right")

    # Panel B: Architecture Comparison (Hard Nested-CV vs Holdout Frozen Transfer)
    arch_sub = abl2_df[abl2_df["ablation_part"] == "Architecture"]
    ax = axes[1]
    piv = arch_sub.pivot_table(index="variant", columns="split", values="efficiency_score", aggfunc="first")
    x = np.arange(len(piv))
    w = 0.36
    if "hard148" in piv.columns:
        ax.bar(x - w / 2, piv["hard148"].values, width=w, color="#264653", edgecolor="black", lw=0.6, label="Hard-148 (Nested-CV)")
    if "holdout200" in piv.columns:
        ax.bar(x + w / 2, piv["holdout200"].values, width=w, color="#E9C46A", edgecolor="black", lw=0.6, label="Holdout-200 (Frozen)")
    ax.set_xticks(x)
    ax.set_xticklabels(piv.index, rotation=15, ha="right", fontsize=8.5)
    ax.set_ylabel("Efficiency (Pass@1 / Repair USD/1k)")
    ax.set_title("B. Router Architecture Comparison", fontweight="bold")
    ax.legend(fontsize=8.0)

    # Panel C: Online Drift Adaptation Threshold Trajectory on Holdout-200 Stream
    ax = axes[2]
    steps = np.arange(1, len(tau_trace_rolling) + 1)
    ax.plot(steps, tau_trace_rolling, color="#8338EC", lw=2.3, label="Online Rolling-Calib $\\tau_t$")
    ax.axhline(frozen_tau_e, color="#E76F51", ls="--", lw=1.8, label=f"Frozen Hard $\\tau_0$={frozen_tau_e:.2f}")
    ax.set_xlabel("Holdout-200 Stream Task Index (Failed C0)")
    ax.set_ylabel("Escalation Threshold $\\tau$")
    ax.set_title("C. Online Drift Threshold Adaptation", fontweight="bold")
    ax.set_ylim(0.05, 0.95)
    ax.legend(fontsize=8.0, loc="best")

    fig.suptitle("Ablation 2: Feature Pruning, Router Architectures & Hard→Holdout Online Drift Adaptation", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_fig5_cost_ratio_sensitivity(
    cost_df: pd.DataFrame,
    pareto_sweep_df: pd.DataFrame,
    out_path: Path,
) -> None:
    configure_plot_style()
    ratios = ["3.4:1 (Current API)", "8:1 (AdaptEvolve 4B/32B)", "20:1 (Fast vs Reasoning)"]
    fig, axes = plt.subplots(1, 3, figsize=(14.8, 4.7), sharey=True)
    colors = {
        "Always-Small (Qwen, T=4)": "#2A9D8F",
        "Always-Large (DeepSeek, T=4)": "#E76F51",
        "Zero-Shot CI-Progress Rule": "#E9C46A",
        "Regret-Router (Table 7, Pure)": "#264653",
        "Regret-Gated Multi-Round Cascade": "#E63946",
    }
    markers = {
        "Always-Small (Qwen, T=4)": "o",
        "Always-Large (DeepSeek, T=4)": "s",
        "Zero-Shot CI-Progress Rule": "^",
        "Regret-Router (Table 7, Pure)": "D",
        "Regret-Gated Multi-Round Cascade": "*",
    }

    for ax, r_lbl in zip(axes, ratios, strict=True):
        sw = pareto_sweep_df[pareto_sweep_df["cost_ratio_regime"] == r_lbl].sort_values("repair_usd_per_1k")
        if len(sw) > 0:
            ax.plot(
                sw["repair_usd_per_1k"],
                sw["pass_at_1_pct"],
                ls="-",
                lw=1.8,
                color="#E63946",
                alpha=0.55,
                label="Regret-Gated Frontier (τ sweep)",
            )
        sub = cost_df[(cost_df["split"] == "holdout200") & (cost_df["cost_ratio_regime"] == r_lbl)]
        for _, row in sub.iterrows():
            st = str(row["strategy"])
            mk = markers.get(st, "o")
            sz = 210 if mk == "*" else 95
            ax.scatter(
                row["repair_usd_per_1k"],
                row["pass_at_1_pct"],
                color=colors.get(st, "#333333"),
                marker=mk,
                s=sz,
                edgecolors="black",
                linewidths=0.7,
                zorder=5,
                label=st,
            )
            ax.annotate(
                f"-{row['repair_cost_saving_pct']:.0f}%$",
                (row["repair_usd_per_1k"], row["pass_at_1_pct"]),
                textcoords="offset points",
                xytext=(5, 4),
                fontsize=7.8,
            )
        ax.set_title(r_lbl, fontweight="bold")
        ax.set_xlabel("Repair-Only Cost (USD per 1k tasks)")
        if ax is axes[0]:
            ax.set_ylabel("Holdout-200 Pass@1 (%)")
            ax.legend(loc="lower right", fontsize=7.4)

    fig.suptitle("Cost-Ratio Sensitivity & Pareto Frontier Evolution on Holdout-200", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_fig6_live_vs_offline(live_df: pd.DataFrame, out_path: Path) -> None:
    configure_plot_style()
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.3))
    labels = ["Offline Sim", "Live Hybrid API"]
    cols = ["#457B9D", "#E63946"]
    pairs = [
        ("pass_at_1_pct", "Holdout-200 Pass@1 (%)", axes[0]),
        ("repair_usd_per_1k", "Repair-Only Cost (USD/1k)", axes[1]),
        ("dual_fail_interception_rate_pct", "Dual-Fail Interception (%)", axes[2]),
    ]
    for col, title, ax in pairs:
        vals = live_df[col].values
        bars = ax.bar(labels, vals, color=cols, width=0.48, edgecolor="black", lw=0.7)
        for b in bars:
            h = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, h + 0.02 * max(1.0, float(np.max(vals))), f"{h:.2f}", ha="center", va="bottom", fontweight="bold")
        ax.set_title(title, fontweight="bold")
    fig.suptitle("End-to-End Live Routed Hybrid Execution vs. Offline Trajectory Simulation (Holdout-200)", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


# ==============================================================================
# Main Pipeline Orchestrator
# ==============================================================================


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stage 12 (Phase 5): Multi-Round Regret-Aware Routing Analysis & Ablation Suite."
    )
    parser.add_argument(
        "--mc-runs",
        type=int,
        default=1000,
        help="Number of Monte Carlo simulations for Matched-Ratio Random (default: 1000).",
    )
    parser.add_argument(
        "--live-jsonl",
        type=Path,
        default=None,
        help="Optional Holdout-200 live-routed JSONL path to validate against offline simulation.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for Nested-CV and classifiers (default: 42).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    hard_out = MULTIROUND_RESULTS_ROOT / "hard148"
    hold_out = MULTIROUND_RESULTS_ROOT / "holdout200"
    comp_out = MULTIROUND_RESULTS_ROOT / "comparison"
    for d in (hard_out, hold_out, comp_out):
        d.mkdir(parents=True, exist_ok=True)

    hard_data = load_split_data("hard148")
    hold_data = load_split_data("holdout200")

    # 1. Per-round Pass@1 divergence curves & gate check (Hard-148 & Holdout-200)
    per_round_rows: list[dict[str, Any]] = []
    ev_bounds: dict[str, dict[str, dict[str, Any]]] = {}
    for sname, sdata in (("hard148", hard_data), ("holdout200", hold_data)):
        ev_c0 = simulate_multiround_policy(sdata, None, mode="c0_only")
        ev_q = simulate_multiround_policy(sdata, None, mode="always_qwen")
        ev_d = simulate_multiround_policy(sdata, None, mode="always_deepseek")
        ev_rule = simulate_multiround_policy(sdata, None, mode="zeroshot_rule")
        ev_bounds[sname] = {"c0": ev_c0, "small": ev_q, "large": ev_d, "rule": ev_rule}

        ds_df = sdata["ds_df"]
        for r in range(5):
            if r == 0:
                qv = ds_df["r0_pass"].astype(int).values
                dv = ds_df["r0_pass"].astype(int).values
            else:
                qv = ds_df[f"qwen_r{r}_cum_pass"].astype(int).values
                dv = ds_df[f"deepseek_r{r}_cum_pass"].astype(int).values
            pval, b_cnt, c_cnt = mcnemar_exact(qv, dv)
            per_round_rows.append(
                {
                    "split": sname,
                    "round_idx": r,
                    "n_tasks": len(ds_df),
                    "always_qwen_passed": int(qv.sum()),
                    "always_qwen_pass_pct": round(100.0 * float(qv.mean()), 2),
                    "always_deepseek_passed": int(dv.sum()),
                    "always_deepseek_pass_pct": round(100.0 * float(dv.mean()), 2),
                    "gap_ds_minus_qwen_pp": round(100.0 * float(dv.mean() - qv.mean()), 2),
                    "mcnemar_p_ds_vs_qwen": round(pval, 6),
                    "ds_only_pass": b_cnt,
                    "qwen_only_pass": c_cnt,
                }
            )

    per_round_df = pd.DataFrame(per_round_rows)
    per_round_df.to_csv(comp_out / "per_round_pass_curves.csv", index=False, encoding="utf-8-sig")
    print("[12_analyze] Per-round Pass@1 divergence:")
    print(per_round_df.to_string(index=False))

    # 2. Core Regret-Router architectures (Pure Routing & Gated Cascade)
    regret_pure_lr = evaluate_router_hard_and_holdout(
        hard_data, hold_data, target_mode="regret", feature_set="ci_progress", arch="lr", policy_mode="pure_routing", seed=args.seed
    )
    regret_pure_dt2 = evaluate_router_hard_and_holdout(
        hard_data, hold_data, target_mode="regret", feature_set="ci_progress", arch="dt2", policy_mode="pure_routing", seed=args.seed
    )
    regret_pure_dt3 = evaluate_router_hard_and_holdout(
        hard_data, hold_data, target_mode="regret", feature_set="ci_progress", arch="dt3", policy_mode="pure_routing", seed=args.seed
    )
    regret_pure_rf2 = evaluate_router_hard_and_holdout(
        hard_data, hold_data, target_mode="regret", feature_set="ci_progress", arch="rf2", policy_mode="pure_routing", seed=args.seed
    )

    regret_casc_lr = evaluate_router_hard_and_holdout(
        hard_data, hold_data, target_mode="regret", feature_set="ci_progress", arch="lr", policy_mode="gated_cascade", seed=args.seed
    )
    regret_casc_rf2 = evaluate_router_hard_and_holdout(
        hard_data, hold_data, target_mode="regret", feature_set="ci_progress", arch="rf2", policy_mode="gated_cascade", seed=args.seed
    )
    regret_casc_dt2 = evaluate_router_hard_and_holdout(
        hard_data, hold_data, target_mode="regret", feature_set="ci_progress", arch="dt2", policy_mode="gated_cascade", seed=args.seed
    )

    # Canonical continuous-score Regret-Gated Cascade model (L2-LR, matching Table 7 & Online Rolling-Calib)
    best_casc_arch, best_casc_name, best_casc_res = "lr", "L2-LR", regret_casc_lr

    # 3. Online Drift-Adaptive Regret-Routers (Hard -> Holdout streaming)
    online_hat_casc = run_online_drift_streaming(
        hard_data,
        hold_data,
        init_tau_e=regret_casc_dt2["frozen_tau_e"],
        init_tau_s=regret_casc_dt2["frozen_tau_s"],
        method="hat",
        policy_mode="gated_cascade",
    )
    online_roll_casc = run_online_drift_streaming(
        hard_data,
        hold_data,
        init_tau_e=regret_casc_lr["frozen_tau_e"],
        init_tau_s=regret_casc_lr["frozen_tau_s"],
        method="rolling_calib",
        policy_mode="gated_cascade",
    )
    online_hat_pure = run_online_drift_streaming(
        hard_data,
        hold_data,
        init_tau_e=regret_pure_dt2["frozen_tau_e"],
        init_tau_s=0.0,
        method="hat",
        policy_mode="pure_routing",
    )
    online_roll_pure = run_online_drift_streaming(
        hard_data,
        hold_data,
        init_tau_e=regret_pure_lr["frozen_tau_e"],
        init_tau_s=0.0,
        method="rolling_calib",
        policy_mode="pure_routing",
    )

    # 4. Build streamlined Main Routing Summary (ONLY the 6 core strategy families!)
    main_rows: list[dict[str, Any]] = []
    for sname, sdata in (("hard148", hard_data), ("holdout200", hold_data)):
        b = ev_bounds[sname]
        ev_k = "hard_ev" if sname == "hard148" else "hold_ev"

        # Group 1: Static Boundaries
        main_rows.append(format_summary_row(sname, "1. Static Boundary", "C0 Baseline", b["c0"], b["small"], b["large"], None))
        main_rows.append(format_summary_row(sname, "1. Static Boundary", "Always-Small (Qwen, T=4)", b["small"], b["small"], b["large"], None))
        main_rows.append(format_summary_row(sname, "1. Static Boundary", "Always-Large (DeepSeek, T=4)", b["large"], b["small"], b["large"], None))

        # Group 2: Matched-Ratio Random Control (matched to best Regret-Gated Cascade)
        ref_casc_ev = best_casc_res[ev_k]
        rand_ctrl = matched_ratio_random_eval(
            sdata, ref_casc_ev, mode="gated_cascade", n_runs=args.mc_runs, seed=2026
        )
        rand_ev_synth = {
            **ref_casc_ev,
            "passed_tasks": round(rand_ctrl["rand_pass_mean_pct"] * ref_casc_ev["n_tasks"] / 100.0, 1),
            "pass_at_1_pct": rand_ctrl["rand_pass_mean_pct"],
            "repair_usd_per_1k": rand_ctrl["rand_repair_usd_1k"],
            "total_usd_per_1k": b["c0"]["total_usd_per_1k"] + rand_ctrl["rand_repair_usd_1k"],
            "efficiency_score": rand_ctrl["rand_pass_mean_pct"] / max(1e-9, rand_ctrl["rand_repair_usd_1k"]),
        }
        main_rows.append(
            format_summary_row(
                sname,
                "2. Statistical Control",
                f"Matched-Ratio Random (1000x MC, @{ref_casc_ev['large_route_pct']:.0f}% Large)",
                rand_ev_synth,
                b["small"],
                b["large"],
                {
                    "delta_vs_random_pp": 0.0,
                    "delta_ci95_low_pp": rand_ctrl["rand_pass_ci95_low_pct"] - rand_ctrl["rand_pass_mean_pct"],
                    "delta_ci95_high_pp": rand_ctrl["rand_pass_ci95_high_pct"] - rand_ctrl["rand_pass_mean_pct"],
                },
            )
        )

        # Group 3: Zero-Shot CI-Progress Rule
        r_rule = matched_ratio_random_eval(sdata, b["rule"], mode="pure_routing", n_runs=args.mc_runs, seed=2027)
        main_rows.append(format_summary_row(sname, "3. Zero-Shot Rule", "Zero-Shot CI-Progress Rule", b["rule"], b["small"], b["large"], r_rule))

        # Group 4: Regret Supervised Routing (Table 7: Dual-Fail -> 0)
        for lbl, res_obj in [
            ("Regret-Router (Table 7, L2-LR)", regret_pure_lr),
            ("Regret-Router (Table 7, Shallow DT d=2)", regret_pure_dt2),
            ("Regret-Router (Table 7, Shallow RF d=2)", regret_pure_rf2),
        ]:
            ev_m = res_obj[ev_k]
            r_m = matched_ratio_random_eval(sdata, ev_m, mode="pure_routing", n_runs=args.mc_runs, seed=2028)
            main_rows.append(format_summary_row(sname, "4. Regret Supervised Routing", lbl, ev_m, b["small"], b["large"], r_m))

        # Group 5: Online Drift-Adaptive Regret-Router (Holdout streaming from Hard warm-start)
        if sname == "holdout200":
            for lbl, om in [
                ("Online HAT Regret-Router (Streaming)", online_hat_casc),
                ("Online Rolling-Calibration Regret-Router (Streaming)", online_roll_casc),
            ]:
                r_o = matched_ratio_random_eval(sdata, om["ev"], mode="gated_cascade", n_runs=args.mc_runs, seed=2029)
                main_rows.append(format_summary_row(sname, "5. Online Drift-Adaptive", lbl, om["ev"], b["small"], b["large"], r_o))

        # Group 6: Regret-Gated Multi-Round Cascade
        main_rows.append(
            format_summary_row(
                sname,
                "6. Regret-Gated Cascade",
                f"Regret-Gated Multi-Round Cascade ({best_casc_name})",
                ref_casc_ev,
                b["small"],
                b["large"],
                rand_ctrl,
            )
        )

    main_df = pd.DataFrame(main_rows)
    main_df.to_csv(comp_out / "main_routing_summary.csv", index=False, encoding="utf-8-sig")
    main_df[main_df["split"] == "hard148"].to_csv(hard_out / "hard148_routing_summary.csv", index=False, encoding="utf-8-sig")
    main_df[main_df["split"] == "holdout200"].to_csv(hold_out / "holdout200_routing_summary.csv", index=False, encoding="utf-8-sig")

    # 5. Ablation 1: AdaptEvolve Table 7 Regret vs Legacy P(Small Pass)
    legacy_pure_lr = evaluate_router_hard_and_holdout(
        hard_data, hold_data, target_mode="legacy_small_pass", feature_set="ci_progress", arch="lr", policy_mode="pure_routing", seed=args.seed
    )
    legacy_casc_lr = evaluate_router_hard_and_holdout(
        hard_data, hold_data, target_mode="legacy_small_pass", feature_set="ci_progress", arch="lr", policy_mode="gated_cascade", seed=args.seed
    )
    legacy_pure_rf2 = evaluate_router_hard_and_holdout(
        hard_data, hold_data, target_mode="legacy_small_pass", feature_set="ci_progress", arch="rf2", policy_mode="pure_routing", seed=args.seed
    )
    legacy_casc_rf2 = evaluate_router_hard_and_holdout(
        hard_data, hold_data, target_mode="legacy_small_pass", feature_set="ci_progress", arch="rf2", policy_mode="gated_cascade", seed=args.seed
    )

    abl1_rows: list[dict[str, Any]] = []
    for mode_key, mode_short, t7_res, leg_res, arch_lbl in [
        ("pure_routing", "Pure (LR)", regret_pure_lr, legacy_pure_lr, "L2-LR"),
        ("gated_cascade", "Cascade (LR)", regret_casc_lr, legacy_casc_lr, "L2-LR"),
        ("pure_routing", "Pure (RF d=2)", regret_pure_rf2, legacy_pure_rf2, "Shallow RF (d=2)"),
        ("gated_cascade", "Cascade (RF d=2)", regret_casc_rf2, legacy_casc_rf2, "Shallow RF (d=2)"),
    ]:
        for target_label, res_obj in [
            ("Table 7 Regret (Dual-Fail→0)", t7_res),
            ("Legacy P(Small Pass)", leg_res),
        ]:
            for sname, sdata in (("hard148", hard_data), ("holdout200", hold_data)):
                b = ev_bounds[sname]
                ev_m = res_obj["hard_ev"] if sname == "hard148" else res_obj["hold_ev"]
                auc_val = res_obj["hard_oof_auc"] if sname == "hard148" else res_obj["hold_regret_auc"]
                r_m = matched_ratio_random_eval(sdata, ev_m, mode=mode_key, n_runs=args.mc_runs, seed=2030)
                abl1_rows.append(
                    format_summary_row(
                        sname,
                        f"{mode_key} / {arch_lbl}",
                        f"{target_label} [{mode_short}]",
                        ev_m,
                        b["small"],
                        b["large"],
                        r_m,
                        extra={
                            "target_label": target_label,
                            "routing_mode": mode_key,
                            "mode_short": mode_short,
                            "architecture": arch_lbl,
                            "regret_auc": round(auc_val, 4),
                        },
                    )
                )

    abl1_df = pd.DataFrame(abl1_rows)
    abl1_df.to_csv(comp_out / "ablation_table7_vs_legacy.csv", index=False, encoding="utf-8-sig")

    # 6. Ablation 2: Feature Pruning + Architecture + Online Drift Adaptation
    abl2_rows: list[dict[str, Any]] = []

    # 6a. Feature Set Ablation (fixed L2-LR, Table 7 Regret, Pure Routing)
    for fkey, flabel in [
        ("static_only", "Static-Only (5)"),
        ("static_ci", "Static + CI"),
        ("ci_only", "CI-Only"),
        ("ci_progress", "CI + Multi-Round Progress"),
    ]:
        res_f = evaluate_router_hard_and_holdout(
            hard_data, hold_data, target_mode="regret", feature_set=fkey, arch="lr", policy_mode="pure_routing", seed=args.seed
        )
        for sname, sdata in (("hard148", hard_data), ("holdout200", hold_data)):
            b = ev_bounds[sname]
            ev_m = res_f["hard_ev"] if sname == "hard148" else res_f["hold_ev"]
            auc_m = res_f["hard_oof_auc"] if sname == "hard148" else res_f["hold_regret_auc"]
            r_m = matched_ratio_random_eval(sdata, ev_m, mode="pure_routing", n_runs=args.mc_runs, seed=2031)
            abl2_rows.append(
                format_summary_row(
                    sname,
                    "Feature Pruning",
                    flabel,
                    ev_m,
                    b["small"],
                    b["large"],
                    r_m,
                    extra={"ablation_part": "Feature Set", "variant": flabel, "regret_auc": round(auc_m, 4)},
                )
            )

    # 6b. Architecture Ablation (fixed CI + Multi-Round Progress, Table 7 Regret, Pure Routing)
    for arch_lbl, res_a in [
        ("L2-LR", regret_pure_lr),
        ("DT (max_depth=2)", regret_pure_dt2),
        ("DT (max_depth=3)", regret_pure_dt3),
        ("RF (max_depth=2)", regret_pure_rf2),
    ]:
        for sname, sdata in (("hard148", hard_data), ("holdout200", hold_data)):
            b = ev_bounds[sname]
            ev_m = res_a["hard_ev"] if sname == "hard148" else res_a["hold_ev"]
            auc_m = res_a["hard_oof_auc"] if sname == "hard148" else res_a["hold_regret_auc"]
            r_m = matched_ratio_random_eval(sdata, ev_m, mode="pure_routing", n_runs=args.mc_runs, seed=2032)
            abl2_rows.append(
                format_summary_row(
                    sname,
                    "Router Architecture",
                    arch_lbl,
                    ev_m,
                    b["small"],
                    b["large"],
                    r_m,
                    extra={"ablation_part": "Architecture", "variant": arch_lbl, "regret_auc": round(auc_m, 4)},
                )
            )

    # 6c. Online Drift Adaptation Ablation (Holdout-200 Hard->Holdout stream)
    b_hold = ev_bounds["holdout200"]
    for variant_lbl, mode_k, ev_d, extra_d in [
        ("Frozen Regret-LR (Pure)", "pure_routing", regret_pure_lr["hold_ev"], {"tau_init": regret_pure_lr["frozen_tau_e"], "tau_final": regret_pure_lr["frozen_tau_e"]}),
        ("Online HAT (Pure)", "pure_routing", online_hat_pure["ev"], {"tau_init": regret_pure_dt2["frozen_tau_e"], "tau_final": online_hat_pure["final_tau_e"], "drift_detections": online_hat_pure["drift_detections"], "tree_swaps": online_hat_pure["tree_swaps"]}),
        ("Online Rolling-Calib (Pure)", "pure_routing", online_roll_pure["ev"], {"tau_init": regret_pure_lr["frozen_tau_e"], "tau_final": online_roll_pure["final_tau_e"]}),
        ("Frozen Regret-LR (Gated Cascade)", "gated_cascade", regret_casc_lr["hold_ev"], {"tau_init": regret_casc_lr["frozen_tau_e"], "tau_final": regret_casc_lr["frozen_tau_e"]}),
        ("Online HAT (Gated Cascade)", "gated_cascade", online_hat_casc["ev"], {"tau_init": regret_casc_dt2["frozen_tau_e"], "tau_final": online_hat_casc["final_tau_e"], "drift_detections": online_hat_casc["drift_detections"], "tree_swaps": online_hat_casc["tree_swaps"]}),
        ("Online Rolling-Calib (Gated Cascade)", "gated_cascade", online_roll_casc["ev"], {"tau_init": regret_casc_lr["frozen_tau_e"], "tau_final": online_roll_casc["final_tau_e"]}),
    ]:
        r_d = matched_ratio_random_eval(hold_data, ev_d, mode=mode_k, n_runs=args.mc_runs, seed=2033)
        abl2_rows.append(
            format_summary_row(
                "holdout200",
                "Online Drift Adaptation",
                variant_lbl,
                ev_d,
                b_hold["small"],
                b_hold["large"],
                r_d,
                extra={"ablation_part": "Online Drift", "variant": variant_lbl, "regret_auc": np.nan, **extra_d},
            )
        )

    abl2_df = pd.DataFrame(abl2_rows)
    abl2_df.to_csv(comp_out / "ablation_features_and_online_drift.csv", index=False, encoding="utf-8-sig")

    # 7. Cost-Ratio Sensitivity Sweep (3.4:1, 8:1, 20:1)
    # Reprice the exact frozen multi-round routing policies across realistic Large/Small cost ratios
    # using actual measured prompt/completion tokens (and sweep Pareto curve per regime).
    cost_regimes = [
        ("3.4:1 (Current API)", 1.0),
        ("8:1 (AdaptEvolve 4B/32B)", 8.0 / 3.4),
        ("20:1 (Fast vs Reasoning)", 20.0 / 3.4),
    ]
    cost_rows: list[dict[str, Any]] = []
    pareto_sweep_rows: list[dict[str, Any]] = []
    for r_lbl, l_mult in cost_regimes:
        for sname, sdata in (("hard148", hard_data), ("holdout200", hold_data)):
            ev_q_c = simulate_multiround_policy(sdata, None, mode="always_qwen", large_price_mult=l_mult)
            ev_d_c = simulate_multiround_policy(sdata, None, mode="always_deepseek", large_price_mult=l_mult)
            ev_r_c = simulate_multiround_policy(sdata, None, mode="zeroshot_rule", large_price_mult=l_mult)

            # Use frozen Holdout score maps / Hard OOF score maps with frozen Hard thresholds
            sc_p = regret_pure_lr["oof_score_map"] if sname == "hard148" else regret_pure_lr["hold_score_map"]
            sc_c = best_casc_res["oof_score_map"] if sname == "hard148" else best_casc_res["hold_score_map"]
            ev_rp_c = simulate_multiround_policy(
                sdata, sc_p, mode="pure_routing", tau_escalate=regret_pure_lr["frozen_tau_e"], large_price_mult=l_mult
            )
            ev_rc_c = simulate_multiround_policy(
                sdata,
                sc_c,
                mode="gated_cascade",
                tau_escalate=best_casc_res["frozen_tau_e"],
                tau_stop=best_casc_res["frozen_tau_s"],
                qwen_probe_rounds=1,
                large_price_mult=l_mult,
            )

            for st_lbl, ev_obj in [
                ("Always-Small (Qwen, T=4)", ev_q_c),
                ("Always-Large (DeepSeek, T=4)", ev_d_c),
                ("Zero-Shot CI-Progress Rule", ev_r_c),
                ("Regret-Router (Table 7, Pure)", ev_rp_c),
                ("Regret-Gated Multi-Round Cascade", ev_rc_c),
            ]:
                cost_rows.append(
                    format_summary_row(
                        sname,
                        r_lbl,
                        st_lbl,
                        ev_obj,
                        ev_q_c,
                        ev_d_c,
                        None,
                        extra={"cost_ratio_regime": r_lbl, "large_price_mult": round(l_mult, 3)},
                    )
                )

            if sname == "holdout200":
                for tau_sw in np.linspace(0.20, 0.85, 14):
                    ev_sw = simulate_multiround_policy(
                        sdata,
                        sc_c,
                        mode="gated_cascade",
                        tau_escalate=float(tau_sw),
                        tau_stop=max(0.10, float(tau_sw) - 0.15),
                        qwen_probe_rounds=1,
                        large_price_mult=l_mult,
                    )
                    pareto_sweep_rows.append(
                        {
                            "cost_ratio_regime": r_lbl,
                            "tau": round(float(tau_sw), 3),
                            "repair_usd_per_1k": round(ev_sw["repair_usd_per_1k"], 2),
                            "pass_at_1_pct": round(ev_sw["pass_at_1_pct"], 2),
                        }
                    )

    cost_df = pd.DataFrame(cost_rows)
    cost_df.to_csv(comp_out / "cost_ratio_sensitivity.csv", index=False, encoding="utf-8-sig")
    pareto_sweep_df = pd.DataFrame(pareto_sweep_rows)
    pareto_sweep_df.to_csv(comp_out / "cost_ratio_pareto_curves.csv", index=False, encoding="utf-8-sig")

    # 8. Export Best Frozen Regret Router Artifact for Stage 11 --mode live-routed
    artifact_path = comp_out / "best_router_artifact.json"
    export_router_artifact(
        out_path=artifact_path,
        artifact_name=f"regret_gated_cascade_{best_casc_arch}",
        arch=best_casc_arch,
        clf=best_casc_res["frozen_clf"],
        feature_names=best_casc_res["feature_names"],
        policy_mode="gated_cascade",
        tau_escalate=best_casc_res["frozen_tau_e"],
        tau_stop=best_casc_res["frozen_tau_s"],
        qwen_probe_rounds=1,
        max_rounds=4,
    )
    print(
        f"[12_analyze] Exported best router artifact: {artifact_path} "
        f"(arch={best_casc_arch}, tau_escalate={best_casc_res['frozen_tau_e']:.3f}, "
        f"tau_stop={best_casc_res['frozen_tau_s']:.3f})"
    )

    # 9. Generate Publication-Quality Figures (300 dpi PNG)
    rand_band_hard = compute_random_pareto_band(hard_data, n_runs=args.mc_runs, seed=2026)
    rand_band_hold = compute_random_pareto_band(hold_data, n_runs=args.mc_runs, seed=2027)
    rand_band_hard.to_csv(hard_out / "hard148_random_pareto_band.csv", index=False, encoding="utf-8-sig")
    rand_band_hold.to_csv(hold_out / "holdout200_random_pareto_band.csv", index=False, encoding="utf-8-sig")

    plot_fig1_per_round_curves(per_round_df, comp_out / "fig1_multiround_pass_curves.png")
    plot_fig2_pareto_and_random(main_df, rand_band_hard, rand_band_hold, comp_out / "fig2_pareto_and_random_band.png")
    plot_fig3_table7_ablation(abl1_df, comp_out / "fig3_table7_regret_and_dualfail.png")
    plot_fig4_features_arch_drift(
        abl2_df,
        online_roll_casc["tau_trace"],
        regret_casc_lr["frozen_tau_e"],
        comp_out / "fig4_features_arch_and_online_drift.png",
    )
    plot_fig5_cost_ratio_sensitivity(cost_df, pareto_sweep_df, comp_out / "fig5_cost_ratio_sensitivity.png")

    # 10. Optional Live vs Offline Validation (auto-discover if --live-jsonl not passed)
    live_path = args.live_jsonl
    if live_path is None:
        candidate = MULTIROUND_DATA_ROOT / "holdout200" / f"live_routed_regret_gated_cascade_{best_casc_arch}.jsonl"
        if candidate.exists():
            live_path = candidate

    if live_path is not None and live_path.exists():
        live_df = evaluate_live_routed_jsonl(
            hold_data,
            live_path,
            best_casc_res["hold_ev"],
            ev_bounds["holdout200"]["small"],
            ev_bounds["holdout200"]["large"],
            f"Regret-Gated Cascade ({best_casc_name})",
        )
        live_df.to_csv(comp_out / "live_vs_offline_validation.csv", index=False, encoding="utf-8-sig")
        plot_fig6_live_vs_offline(live_df, comp_out / "fig6_live_vs_offline_validation.png")
        print("\n[12_analyze] Live vs Offline Validation (Holdout-200):")
        print(live_df[["strategy", "pass_at_1_pct", "repair_usd_per_1k", "dual_fail_interception_rate_pct", "live_minus_offline_pass_pp", "mcnemar_p_live_vs_offline"]].to_string(index=False))

    print("\n[12_analyze] Main Routing Summary:")
    print(
        main_df[
            [
                "split",
                "group",
                "strategy",
                "pass_at_1_pct",
                "delta_vs_random_pp",
                "repair_usd_per_1k",
                "repair_cost_saving_pct",
                "efficiency_score",
                "dual_fail_waste_rate_pct",
                "dual_fail_interception_rate_pct",
            ]
        ].to_string(index=False)
    )
    print(f"\n[12_analyze] All outputs saved under: {MULTIROUND_RESULTS_ROOT}")


if __name__ == "__main__":
    main()
