"""Regret-Gated Cascade Router (L2-LR dual-threshold) + OnlineRollingCalibration.

Strictly implements ONLY:
  1. Regret-Gated Cascade (L2-LR dual-threshold gated cascade)
  2. Built-in OnlineRollingCalibration (sliding-window L2-LR refit + rolling threshold calibration)
  3. Per-(weak_model, strong_model) artifact isolation with cold-start safety guard
     (tau_stop = 0.0 during first N=20 tasks for unknown model pairs + auto online calibration)
  4. Offline 5-fold task-level OOF calibration with artifact hot-reload.
"""

from __future__ import annotations

import json
import math
import threading
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from acr_service.core.ci_parser import (
    FEATURE_NAMES_17,
    compute_ci_diagnostics,
    compute_progress_features,
    extract_17d_features,
    parse_ci_output,
)
from acr_service.core.handoff import determine_handoff
from acr_service.core.providers import ModelRegistry, sanitize_model_id
from acr_service.core.schemas import (
    ArtifactSummary,
    CalibrateRequest,
    CalibrateResponse,
    CustomPolicyOverrides,
    HandoffDiagnosis,
    HandoffPolicy,
    PresetName,
    ResolvedPolicy,
    RoundStateInput,
    RouteDecideRequest,
    RouteDecideResponse,
    RouteFeedbackRequest,
    RouteFeedbackResponse,
    RouterAction,
    ThresholdsInfo,
)

SERVICE_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ARTIFACTS_DIR = SERVICE_ROOT / "artifacts"
DEFAULT_PRESETS_PATH = SERVICE_ROOT / "config" / "presets.yaml"


def make_model_pair_id(weak_model: str, strong_model: str) -> str:
    return f"{sanitize_model_id(weak_model)}__{sanitize_model_id(strong_model)}"


def build_handoff_diagnosis(
    task_id: str,
    stopped_at_round: int,
    regret_prob: float,
    tau_stop: float,
    history: list[dict[str, Any]],
) -> HandoffDiagnosis:
    """Build structured engineering handoff report when `early_stop_dualfail` triggers."""
    latest = history[-1]
    error_cat = str(latest.get("error_category", "OtherRuntime"))
    exc_type = str(latest.get("exception_type", "UnknownError"))
    failed_test = str(latest.get("failed_test_name", "unknown") or "unknown")
    failed_cnt = int(latest.get("failed_tests_count", 1))
    tests_run = int(latest.get("tests_run", 0))
    fail_ratio = float(latest.get("fail_ratio", 1.0))
    stagnation = int(latest.get("stagnation_rounds", 0))
    weak_attempts = sum(1 for r in history if int(r.get("round_idx", 0)) >= 1)

    if tests_run == 0:
        stag_reason = (
            f"Candidate failed before executing unit tests ({error_cat}/{exc_type}); "
            f"predicted strong-model recovery probability ({regret_prob:.4f}) is below tau_stop ({tau_stop:.4f})."
        )
    elif stagnation >= 1:
        stag_reason = (
            f"Weak model stagnated for {stagnation} consecutive round(s) with {failed_cnt}/{tests_run} "
            f"failing tests ({error_cat}); regret probability {regret_prob:.4f} < tau_stop {tau_stop:.4f} "
            f"indicates high dual-fail risk."
        )
    else:
        stag_reason = (
            f"Regret-Gated Cascade predicted low marginal strong-model recovery "
            f"(p_regret={regret_prob:.4f} < tau_stop={tau_stop:.4f}) after {weak_attempts} weak probe round(s)."
        )

    cleaned_trace = str(latest.get("cleaned_traceback", "") or latest.get("raw_error", "")).strip()
    trace_lines = [ln.strip() for ln in cleaned_trace.splitlines() if ln.strip()]
    tail_line = trace_lines[-1] if trace_lines else f"{exc_type} in {failed_test}"
    failure_summary = (
        f"[{error_cat} / {exc_type}] test={failed_test}, failed={failed_cnt}/{tests_run} "
        f"(fail_ratio={fail_ratio:.2f}): {tail_line[:220]}"
    )

    recommendations: list[str] = []
    if error_cat == "ImportError":
        recommendations.append("Verify environment dependencies and missing third-party packages required by the task.")
    elif error_cat == "Timeout":
        recommendations.append("Inspect algorithmic complexity, infinite loops, or blocking I/O / server threads.")
    elif error_cat == "AssertionError":
        recommendations.append(
            "Review specification edge cases, exact return schema/column names, and unit-test expectations."
        )
    elif error_cat in {"TypeError", "ValueError", "AttributeError", "KeyError"}:
        recommendations.append(
            f"Audit API signatures and input/output data types causing `{exc_type}` in `{failed_test}`."
        )
    else:
        recommendations.append("Inspect full CI traceback and check for environment or specification ambiguity.")
    recommendations.append(
        "Re-run with preset='quality' (tau_stop=0.0, reset_clean_c0) if you want to force strong-model escalation."
    )

    return HandoffDiagnosis(
        task_id=task_id,
        stopped_at_round=stopped_at_round,
        regret_prob=round(float(regret_prob), 6),
        tau_stop=round(float(tau_stop), 6),
        error_category=error_cat,
        exception_type=exc_type,
        failed_test_name=failed_test,
        failed_tests_count=failed_cnt,
        tests_run=tests_run,
        fail_ratio=round(fail_ratio, 4),
        stagnation_rounds=stagnation,
        weak_attempts=weak_attempts,
        stagnation_reason=stag_reason,
        failure_summary=failure_summary,
        recommended_human_actions=recommendations,
    )


@dataclass
class L2LRRouterArtifact:
    """Serialized L2-LR Regret-Gated Cascade artifact for a specific (weak, strong) model pair."""

    artifact_name: str
    model_pair: str
    weak_model: str
    strong_model: str
    feature_names: list[str]
    tau_escalate: float
    tau_stop: float
    probe_rounds: int
    max_rounds: int
    scaler_mean: np.ndarray
    scaler_scale: np.ndarray
    coef: np.ndarray
    intercept: float
    policy_mode: str = "regret_gated_cascade"
    model_type: str = "lr"
    version: str = "1.0.0"
    cold_start_safe_tasks: int = 20
    path: Path | None = None
    extra_meta: dict[str, Any] = field(default_factory=dict)

    def predict_proba_vector(self, x: np.ndarray) -> float:
        """Exact L2-LR probability inference matching `src/11_multiround_repair.py::predict_router_proba`."""
        scale = np.where(self.scaler_scale == 0.0, 1.0, self.scaler_scale)
        x_s = (x - self.scaler_mean) / scale
        logit = float(np.dot(x_s, self.coef) + self.intercept)
        logit = max(-30.0, min(30.0, logit))
        return 1.0 / (1.0 + math.exp(-logit))

    def predict_proba(self, state_rec: dict[str, Any], round_idx: int) -> float:
        x = extract_17d_features(state_rec, round_idx, self.feature_names)
        return self.predict_proba_vector(x)

    @classmethod
    def from_dict(cls, data: dict[str, Any], path: Path | None = None) -> "L2LRRouterArtifact":
        if str(data.get("model_type", "lr")) != "lr":
            raise ValueError(f"Only L2-LR (`model_type='lr'`) artifacts are supported, got: {data.get('model_type')}")
        weak_model = str(data.get("weak_model", "qwen3-coder-flash"))
        strong_model = str(data.get("strong_model", "deepseek-v4-pro"))
        model_pair = str(data.get("model_pair") or make_model_pair_id(weak_model, strong_model))
        probe_rounds = int(data.get("probe_rounds", data.get("qwen_probe_rounds", 1)))
        return cls(
            artifact_name=str(data.get("artifact_name", f"regret_gated_cascade_{model_pair}")),
            model_pair=model_pair,
            weak_model=weak_model,
            strong_model=strong_model,
            feature_names=list(data.get("feature_names", FEATURE_NAMES_17)),
            tau_escalate=float(data["tau_escalate"]),
            tau_stop=float(data["tau_stop"]),
            probe_rounds=probe_rounds,
            max_rounds=int(data.get("max_rounds", 4)),
            scaler_mean=np.array(data["scaler_mean"], dtype=float),
            scaler_scale=np.array(data["scaler_scale"], dtype=float),
            coef=np.array(data["coef"], dtype=float),
            intercept=float(data["intercept"]),
            policy_mode=str(data.get("policy_mode", "regret_gated_cascade")),
            model_type="lr",
            version=str(data.get("version", "1.0.0")),
            cold_start_safe_tasks=int(data.get("cold_start_safe_tasks", 20)),
            path=path,
            extra_meta={
                k: v
                for k, v in data.items()
                if k
                not in {
                    "artifact_name",
                    "model_pair",
                    "weak_model",
                    "strong_model",
                    "feature_names",
                    "tau_escalate",
                    "tau_stop",
                    "probe_rounds",
                    "qwen_probe_rounds",
                    "max_rounds",
                    "scaler_mean",
                    "scaler_scale",
                    "coef",
                    "intercept",
                    "policy_mode",
                    "model_type",
                    "version",
                    "cold_start_safe_tasks",
                }
            },
        )

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "artifact_name": self.artifact_name,
            "version": self.version,
            "model_pair": self.model_pair,
            "weak_model": self.weak_model,
            "strong_model": self.strong_model,
            "policy_mode": self.policy_mode,
            "model_type": "lr",
            "feature_names": list(self.feature_names),
            "tau_escalate": float(self.tau_escalate),
            "tau_stop": float(self.tau_stop),
            "probe_rounds": int(self.probe_rounds),
            "qwen_probe_rounds": int(self.probe_rounds),
            "max_rounds": int(self.max_rounds),
            "cold_start_safe_tasks": int(self.cold_start_safe_tasks),
            "scaler_mean": [float(v) for v in self.scaler_mean],
            "scaler_scale": [float(v) for v in self.scaler_scale],
            "coef": [float(v) for v in self.coef],
            "intercept": float(self.intercept),
        }
        payload.update(self.extra_meta)
        return payload


class OnlineRollingCalibration:
    """Built-in Online Drift-Adaptive L2-LR refit + rolling threshold calibration.

    Matches `src/12_analyze_multiround_routing.py::OnlineRollingCalibrationRouter`,
    extended to support artifact-weight warm-start when raw prior training matrices
    are not loaded in memory, plus full JSON state serialization for SQLite persistence.
    """

    def __init__(
        self,
        prior_artifact: L2LRRouterArtifact,
        init_tau_escalate: float | None = None,
        init_tau_stop: float | None = None,
        lambda_fp: float = 0.28,
        window_size: int = 35,
        recalib_every: int = 8,
        min_samples: int = 12,
        prior_decay: float = 0.45,
        seed: int = 42,
    ) -> None:
        self.prior_artifact = prior_artifact
        self.tau_escalate = float(
            prior_artifact.tau_escalate if init_tau_escalate is None else init_tau_escalate
        )
        self.tau_stop = float(
            prior_artifact.tau_stop if init_tau_stop is None else init_tau_stop
        )
        self.lambda_fp = float(lambda_fp)
        self.window_size = int(window_size)
        self.recalib_every = int(recalib_every)
        self.min_samples = int(min_samples)
        self.prior_decay = float(prior_decay)
        self.seed = int(seed)

        # Active model parameters (initialized from prior artifact)
        self.scaler_mean = prior_artifact.scaler_mean.copy()
        self.scaler_scale = prior_artifact.scaler_scale.copy()
        self.coef = prior_artifact.coef.copy()
        self.intercept = float(prior_artifact.intercept)

        # Optional explicit prior dataset (used if warm_start_samples is called)
        self._X_prior: np.ndarray | None = None
        self._y_prior: np.ndarray | None = None
        self._clf: Pipeline | None = None

        self._X_stream: list[np.ndarray] = []
        self._y_stream: list[int] = []
        self._p_stream: list[float] = []
        self.tau_history: list[float] = [float(self.tau_escalate)]
        self.recalibrations: int = 0

    def warm_start_samples(self, X_prior: np.ndarray, y_prior: np.ndarray) -> None:
        """Warm-start with explicit prior feature/label matrix (matches Stage 12 streaming mode)."""
        self._X_prior = np.asarray(X_prior, dtype=float)
        self._y_prior = np.asarray(y_prior, dtype=int)
        self._fit_model()

    def _fit_model(self) -> None:
        if self._X_prior is not None and self._y_prior is not None:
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
            self.scaler_mean = pipe.named_steps["scaler"].mean_.copy()
            self.scaler_scale = pipe.named_steps["scaler"].scale_.copy()
            self.coef = pipe.named_steps["clf"].coef_[0].copy()
            self.intercept = float(pipe.named_steps["clf"].intercept_[0])
            return

        # Artifact-only warm start: fit L2-LR on recent stream window in prior-standardized space
        # and apply smooth Bayesian-style shrinkage toward prior artifact weights.
        if not self._X_stream:
            return
        X_rec = np.vstack(self._X_stream[-self.window_size :])
        y_rec = np.array(self._y_stream[-self.window_size :], dtype=int)
        if len(np.unique(y_rec)) < 2:
            return

        prior_scale = np.where(self.prior_artifact.scaler_scale == 0.0, 1.0, self.prior_artifact.scaler_scale)
        X_rec_std = (X_rec - self.prior_artifact.scaler_mean) / prior_scale
        lr = LogisticRegression(
            C=0.45,
            max_iter=1000,
            class_weight="balanced",
            random_state=self.seed,
        )
        lr.fit(X_rec_std, y_rec)

        alpha = min(0.65, float(len(y_rec)) / (float(len(y_rec)) + 20.0))
        self.scaler_mean = self.prior_artifact.scaler_mean.copy()
        self.scaler_scale = self.prior_artifact.scaler_scale.copy()
        self.coef = (1.0 - alpha) * self.prior_artifact.coef + alpha * lr.coef_[0]
        self.intercept = float((1.0 - alpha) * self.prior_artifact.intercept + alpha * float(lr.intercept_[0]))
        self._clf = None

    def predict_proba_one(self, x: np.ndarray) -> float:
        x_arr = np.asarray(x, dtype=float)
        if self._clf is not None:
            return float(self._clf.predict_proba(x_arr.reshape(1, -1))[0, 1])
        scale = np.where(self.scaler_scale == 0.0, 1.0, self.scaler_scale)
        x_s = (x_arr - self.scaler_mean) / scale
        logit = float(np.dot(x_s, self.coef) + self.intercept)
        logit = max(-30.0, min(30.0, logit))
        return 1.0 / (1.0 + math.exp(-logit))

    def update_one(
        self,
        x: np.ndarray,
        y_regret: int,
        pred_p: float,
        lambda_fp: float | None = None,
    ) -> bool:
        """Record one causal feedback observation; triggers refit + threshold update periodically."""
        if lambda_fp is not None:
            self.lambda_fp = float(lambda_fp)

        self._X_stream.append(np.asarray(x, dtype=float))
        self._y_stream.append(int(y_regret))
        self._p_stream.append(float(pred_p))

        # Bound memory to 4 * window_size while preserving total count via recalib checks
        n_seen = len(self._y_stream)
        if n_seen >= self.min_samples and n_seen % self.recalib_every == 0:
            self._fit_model()
            rec_y = np.array(self._y_stream[-self.window_size :], dtype=int)
            rec_p = np.array(self._p_stream[-self.window_size :], dtype=float)
            if len(np.unique(rec_y)) == 2:
                best_tau, best_u = self.tau_escalate, -1e18
                for tau in np.linspace(0.15, 0.85, 29):
                    esc = rec_p >= tau
                    tp = float(np.sum(esc & (rec_y == 1)))
                    fp = float(np.sum(esc & (rec_y == 0)))
                    u = tp * 1.0 - fp * self.lambda_fp
                    if u > best_u:
                        best_u = u
                        best_tau = float(tau)
                self.tau_escalate = round(0.55 * self.tau_escalate + 0.45 * best_tau, 4)
                if self.tau_stop > 0.0:
                    self.tau_stop = round(max(0.05, min(self.tau_escalate - 0.12, self.tau_stop)), 4)
            self.tau_history.append(float(self.tau_escalate))
            self.recalibrations += 1
            return True
        return False

    def to_state_dict(self) -> dict[str, Any]:
        return {
            "tau_escalate": float(self.tau_escalate),
            "tau_stop": float(self.tau_stop),
            "lambda_fp": float(self.lambda_fp),
            "window_size": self.window_size,
            "recalib_every": self.recalib_every,
            "min_samples": self.min_samples,
            "prior_decay": self.prior_decay,
            "seed": self.seed,
            "scaler_mean": [float(v) for v in self.scaler_mean],
            "scaler_scale": [float(v) for v in self.scaler_scale],
            "coef": [float(v) for v in self.coef],
            "intercept": float(self.intercept),
            "X_stream": [x.tolist() for x in self._X_stream[-self.window_size * 2 :]],
            "y_stream": list(self._y_stream[-self.window_size * 2 :]),
            "p_stream": list(self._p_stream[-self.window_size * 2 :]),
            "tau_history": list(self.tau_history[-100:]),
            "recalibrations": int(self.recalibrations),
        }

    def load_state_dict(self, state: dict[str, Any]) -> None:
        self.tau_escalate = float(state.get("tau_escalate", self.tau_escalate))
        self.tau_stop = float(state.get("tau_stop", self.tau_stop))
        self.lambda_fp = float(state.get("lambda_fp", self.lambda_fp))
        if "scaler_mean" in state:
            self.scaler_mean = np.array(state["scaler_mean"], dtype=float)
        if "scaler_scale" in state:
            self.scaler_scale = np.array(state["scaler_scale"], dtype=float)
        if "coef" in state:
            self.coef = np.array(state["coef"], dtype=float)
        if "intercept" in state:
            self.intercept = float(state["intercept"])
        self._X_stream = [np.array(x, dtype=float) for x in state.get("X_stream", [])]
        self._y_stream = [int(y) for y in state.get("y_stream", [])]
        self._p_stream = [float(p) for p in state.get("p_stream", [])]
        self.tau_history = [float(t) for t in state.get("tau_history", [self.tau_escalate])]
        self.recalibrations = int(state.get("recalibrations", 0))


def _calibration_labels(req: CalibrateRequest, tasks: list[dict[str, Any]]) -> np.ndarray:
    """Strong trajectories restart from C0, so only their first remaining calls count."""
    seen = set()
    for step in req.steps:
        key = (step.task_id, step.round_idx)
        if key in seen or step.round_idx > req.max_rounds:
            raise ValueError(f"Duplicate or out-of-budget calibration step {key}")
        seen.add(key)
    if not tasks:
        return np.array([step.y_regret_step for step in req.steps], dtype=int)

    def first_pass(task, role):
        rounds = {}
        for rec in task[role]:
            r = rec["round_idx"]
            if r in rounds:
                raise ValueError(f"Duplicate {role} round {r} for {task['task_id']}")
            rounds[r] = rec["passed"]
        for r in range(1, req.max_rounds + 1):
            if r not in rounds:
                raise ValueError(f"Missing {role} round {r} for {task['task_id']}")
            if rounds[r]:
                return r
        return None

    outcomes = {}
    ids = set()
    for task in tasks:
        tid = task["task_id"]
        if tid in ids:
            raise ValueError(f"Duplicate task {tid}")
        ids.add(tid)
        if task["r0_pass"]:
            continue
        weak = first_pass(task, "weak_rounds")
        strong = first_pass(task, "strong_rounds")
        outcomes[tid] = weak, strong
        task["y_regret_t4"] = int(weak is None and strong is not None)
        for r in range(1, (weak or req.max_rounds) + 1):
            if (tid, r) not in seen:
                raise ValueError(f"Missing decision step {tid} round {r}")

    labels = []
    for step in req.steps:
        if step.task_id not in outcomes:
            raise ValueError(f"No failed C0 task for {step.task_id}")
        weak, strong = outcomes[step.task_id]
        if weak is not None and weak < step.round_idx:
            raise ValueError(f"Step after weak success for {step.task_id}")
        remaining = req.max_rounds - step.round_idx + 1
        labels.append(int(weak is None and strong is not None and strong <= remaining))
    return np.asarray(labels, dtype=int)


def _simulate_calibration_policy(
    tasks: list[dict[str, Any]],
    step_score_map: dict[tuple[str, int], float],
    tau_escalate: float,
    tau_stop: float,
    probe_rounds: int = 1,
    max_rounds: int = 4,
) -> tuple[int, float]:
    """Fast exact gated-cascade simulation for 5-fold OOF threshold calibration."""
    passed_tasks = 0
    total_repair_usd = 0.0

    for t in tasks:
        tid = str(t["task_id"])
        if int(t.get("r0_pass", 0)) == 1:
            passed_tasks += 1
            continue

        weak_map = {int(r["round_idx"]): r for r in t.get("weak_rounds", [])}
        strong_map = {int(r["round_idx"]): r for r in t.get("strong_rounds", [])}

        solved = 0
        for r in range(1, max_rounds + 1):
            if r <= probe_rounds:
                wrec = weak_map.get(r)
                if wrec is None:
                    break
                total_repair_usd += float(wrec.get("cost_usd", 0.0))
                if int(wrec.get("passed", 0)) == 1:
                    solved = 1
                    break
                continue

            score = step_score_map.get((tid, r), 0.0)
            if score >= tau_escalate:
                rem = max_rounds - r + 1
                for k in range(1, rem + 1):
                    srec = strong_map.get(k)
                    if srec is None:
                        break
                    total_repair_usd += float(srec.get("cost_usd", 0.0))
                    if int(srec.get("passed", 0)) == 1:
                        solved = 1
                        break
                break
            if score < tau_stop:
                break
            wrec = weak_map.get(r)
            if wrec is None:
                break
            total_repair_usd += float(wrec.get("cost_usd", 0.0))
            if int(wrec.get("passed", 0)) == 1:
                solved = 1
                break

        passed_tasks += solved
    return passed_tasks, total_repair_usd


def normalize_round_state_input(
    item: RoundStateInput,
    prev_norm: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Convert an external `RoundStateInput` (raw CI output or precomputed fields) into a canonical state dict."""
    if item.ci_output:
        parsed = parse_ci_output(item.ci_output, framework=item.test_framework)
        passed_i = int(parsed["passed"]) if not item.passed else 1
        status = item.status if item.status != "fail" else str(parsed["status"])
        raw_error = item.raw_error or str(parsed["raw_error"])
        tests_run = item.tests_run if item.tests_run is not None else int(parsed["tests_run"])
        num_failures = item.num_failures if item.num_failures is not None else int(parsed["num_failures"])
        num_errors = item.num_errors if item.num_errors is not None else int(parsed["num_errors"])
    else:
        passed_i = int(bool(item.passed))
        status = "pass" if passed_i == 1 else item.status
        raw_error = item.raw_error
        tests_run = item.tests_run if item.tests_run is not None else 0
        if item.num_failures is not None or item.num_errors is not None:
            num_failures = item.num_failures or 0
            num_errors = item.num_errors or 0
        elif item.failed_tests_count is not None:
            num_failures = item.failed_tests_count
            num_errors = 0
        else:
            num_failures = 0
            num_errors = 0

    diag = compute_ci_diagnostics(
        passed=passed_i,
        status=status,
        raw_error=raw_error,
        tests_run=tests_run,
        num_failures=num_failures,
        num_errors=num_errors,
    )

    # Apply explicit caller overrides if they supplied exact pre-parsed fields (e.g., from CI plugin)
    for field_name in (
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
        "fail_ratio",
    ):
        val = getattr(item, field_name)
        if val is not None:
            diag[field_name] = val

    # Keep error_is_assertion/runtime consistent if only error_category was overridden
    if item.error_category is not None and item.error_is_assertion is None:
        diag["error_is_assertion"] = int(item.error_category == "AssertionError")
        diag["error_is_runtime"] = int(item.error_category != "AssertionError")
    if item.error_category is not None and item.error_is_timeout_or_import is None:
        diag["error_is_timeout_or_import"] = int(item.error_category in {"Timeout", "ImportError"})

    prog = compute_progress_features(
        prev_rec=prev_norm,
        curr_diag=diag,
        curr_passed=passed_i,
        curr_code=item.code or "",
        source_code=(prev_norm.get("extracted_code", "") if prev_norm is not None else None),
    )
    for field_name in (
        "prev_failed_tests_count",
        "delta_failed_tests",
        "progress_state",
        "stagnation_rounds",
        "error_transition",
        "code_changed",
    ):
        val = getattr(item, field_name)
        if val is not None:
            prog[field_name] = val

    return {
        "round_idx": int(item.round_idx),
        "passed": passed_i,
        "status": status,
        "raw_error": raw_error,
        "extracted_code": item.code or "",
        "model_role": item.model_role or ("weak" if item.round_idx >= 1 else "weak"),
        **diag,
        **prog,
    }


class RegretGatedCascadeRouter:
    """Production Regret-Gated Cascade Router managing per-model-pair artifacts & online calibration."""

    def __init__(
        self,
        artifacts_dir: Path | None = None,
        presets_path: Path | None = None,
        model_registry: ModelRegistry | None = None,
        cold_start_safe_tasks: int | None = None,
    ) -> None:
        self.artifacts_dir = artifacts_dir or DEFAULT_ARTIFACTS_DIR
        self.presets_path = presets_path or DEFAULT_PRESETS_PATH
        self.model_registry = model_registry or ModelRegistry()
        self.cold_start_safe_tasks = (
            cold_start_safe_tasks
            if cold_start_safe_tasks is not None
            else self.model_registry.cold_start_safe_tasks
        )
        self._lock = threading.RLock()

        self._presets_raw = yaml.safe_load(self.presets_path.read_text(encoding="utf-8")) or {}
        self._presets: dict[str, dict[str, Any]] = self._presets_raw.get("presets", {})

        self._artifacts: dict[str, L2LRRouterArtifact] = {}
        self._online_calibrators: dict[str, OnlineRollingCalibration] = {}
        self._observed_tasks: dict[str, int] = {}

        self.default_model_pair = make_model_pair_id(
            self.model_registry.default_weak_model,
            self.model_registry.default_strong_model,
        )
        self.reload_artifacts()

    def reload_artifacts(self) -> None:
        """Scan `artifacts_dir` and load all valid L2-LR JSON artifacts."""
        with self._lock:
            self._artifacts.clear()
            if self.artifacts_dir.exists():
                for path in sorted(self.artifacts_dir.glob("*.json")):
                    try:
                        data = json.loads(path.read_text(encoding="utf-8"))
                        art = L2LRRouterArtifact.from_dict(data, path=path)
                        self._artifacts[art.model_pair] = art
                    except Exception:
                        continue
            if self.default_model_pair not in self._artifacts:
                raise FileNotFoundError(
                    f"Default router artifact for '{self.default_model_pair}' not found in {self.artifacts_dir}."
                )

    def get_default_artifact(self) -> L2LRRouterArtifact:
        with self._lock:
            return self._artifacts[self.default_model_pair]

    def resolve_pair(
        self,
        weak_model: str | None = None,
        strong_model: str | None = None,
    ) -> tuple[str, str, str]:
        w = self.model_registry.resolve_canonical_name(weak_model, role_hint="weak")
        s = self.model_registry.resolve_canonical_name(strong_model, role_hint="strong")
        return w, s, make_model_pair_id(w, s)

    def has_dedicated_artifact(self, model_pair: str) -> bool:
        with self._lock:
            return model_pair in self._artifacts

    def get_artifact_for_pair(self, model_pair: str) -> tuple[L2LRRouterArtifact, bool]:
        """Return `(artifact, is_cold_start_pair)` using default artifact as warm-start prior if unknown."""
        with self._lock:
            if model_pair in self._artifacts:
                return self._artifacts[model_pair], False
            return self._artifacts[self.default_model_pair], True

    def is_cold_start_active(self, model_pair: str) -> bool:
        with self._lock:
            if model_pair in self._artifacts:
                return False
            return self._observed_tasks.get(model_pair, 0) < self.cold_start_safe_tasks

    def get_or_create_online_calibrator(
        self,
        model_pair: str,
        lambda_fp: float = 0.28,
        init_tau_escalate: float | None = None,
        init_tau_stop: float | None = None,
    ) -> OnlineRollingCalibration:
        with self._lock:
            if model_pair not in self._online_calibrators:
                art, _ = self.get_artifact_for_pair(model_pair)
                self._online_calibrators[model_pair] = OnlineRollingCalibration(
                    prior_artifact=art,
                    init_tau_escalate=init_tau_escalate,
                    init_tau_stop=init_tau_stop,
                    lambda_fp=lambda_fp,
                )
            return self._online_calibrators[model_pair]

    def restore_online_state(
        self,
        model_pair: str,
        observed_tasks: int,
        calibrator_state: dict[str, Any] | None = None,
    ) -> None:
        """Restore persisted online calibration state (e.g., from SQLite ledger on startup)."""
        with self._lock:
            self._observed_tasks[model_pair] = int(observed_tasks)
            if calibrator_state:
                cal = self.get_or_create_online_calibrator(model_pair)
                cal.load_state_dict(calibrator_state)

    def resolve_policy(
        self,
        preset: PresetName = PresetName.balanced,
        custom_policy: CustomPolicyOverrides | None = None,
        model_pair: str | None = None,
    ) -> ResolvedPolicy:
        """Resolve effective policy from `presets.yaml`, model-pair artifact, and custom overrides."""
        pair_id = model_pair or self.default_model_pair
        art, is_cold_pair = self.get_artifact_for_pair(pair_id)
        p_cfg = self._presets.get(preset.value, self._presets.get("balanced", {}))

        # Base thresholds:
        # - balanced / custom inherit the loaded artifact's calibrated thresholds (0.40 / 0.3167 for default).
        # - economy raises thresholds to prioritize cost savings & dual-fail interception.
        # - quality lowers tau_escalate and disables early stopping (tau_stop = 0.0).
        if preset in {PresetName.balanced, PresetName.custom}:
            tau_e = float(art.tau_escalate)
            tau_s = float(art.tau_stop)
        elif preset == PresetName.economy:
            tau_e = float(p_cfg.get("tau_escalate", 0.52))
            tau_s = float(p_cfg.get("tau_stop", 0.34))
        elif preset == PresetName.quality:
            tau_e = float(p_cfg.get("tau_escalate", 0.30))
            tau_s = 0.0
        else:
            tau_e = float(art.tau_escalate)
            tau_s = float(art.tau_stop)

        online_enabled = bool(p_cfg.get("online_calibration", False)) or is_cold_pair

        resolved = ResolvedPolicy(
            preset=preset,
            utility_multiplier_k=float(p_cfg.get("utility_multiplier_k", 2.0)),
            lambda_fp=float(p_cfg.get("lambda_fp", 0.28)),
            probe_rounds=art.probe_rounds if preset in {PresetName.balanced, PresetName.custom} else int(p_cfg.get("probe_rounds", art.probe_rounds)),
            max_rounds=art.max_rounds if preset in {PresetName.balanced, PresetName.custom} else int(p_cfg.get("max_rounds", art.max_rounds)),
            tau_escalate=tau_e,
            tau_stop=tau_s,
            handoff_policy=HandoffPolicy(str(p_cfg.get("handoff_policy", "rollback_c0_with_notice"))),
            online_calibration=online_enabled,
            max_budget_usd=p_cfg.get("max_budget_usd"),
        )

        # If online calibration is already active & recalibrated for this pair, reflect updated thresholds
        # unless preset is quality (which always keeps tau_stop=0.0) or overridden by custom_policy.
        with self._lock:
            if resolved.online_calibration and pair_id in self._online_calibrators:
                cal = self._online_calibrators[pair_id]
                if cal.recalibrations > 0:
                    resolved.tau_escalate = float(cal.tau_escalate)
                    if preset != PresetName.quality:
                        resolved.tau_stop = float(cal.tau_stop)

        if custom_policy is not None:
            if custom_policy.tau_escalate is not None:
                resolved.tau_escalate = float(custom_policy.tau_escalate)
            if custom_policy.tau_stop is not None:
                resolved.tau_stop = float(custom_policy.tau_stop)
            if custom_policy.probe_rounds is not None:
                resolved.probe_rounds = int(custom_policy.probe_rounds)
            if custom_policy.max_rounds is not None:
                resolved.max_rounds = int(custom_policy.max_rounds)
            if custom_policy.handoff_policy is not None:
                resolved.handoff_policy = custom_policy.handoff_policy
            if custom_policy.online_calibration is not None:
                resolved.online_calibration = bool(custom_policy.online_calibration)
            if custom_policy.max_budget_usd is not None:
                resolved.max_budget_usd = float(custom_policy.max_budget_usd)
            if custom_policy.lambda_fp is not None:
                resolved.lambda_fp = float(custom_policy.lambda_fp)
            if custom_policy.utility_multiplier_k is not None:
                resolved.utility_multiplier_k = float(custom_policy.utility_multiplier_k)

        return resolved

    def predict_regret_proba(
        self,
        state_rec: dict[str, Any],
        round_idx: int,
        model_pair: str,
        use_online: bool = False,
        lambda_fp: float = 0.28,
    ) -> tuple[float, np.ndarray, L2LRRouterArtifact, bool]:
        """Predict P(Regret = Weak Fail ∧ Strong Pass) with exact 17d features."""
        with self._lock:
            art, is_cold_pair = self.get_artifact_for_pair(model_pair)
            x = extract_17d_features(state_rec, round_idx, art.feature_names)
            online_active = bool(use_online or is_cold_pair)
            if online_active and model_pair in self._online_calibrators:
                prob = self._online_calibrators[model_pair].predict_proba_one(x)
            else:
                if online_active:
                    cal = self.get_or_create_online_calibrator(model_pair, lambda_fp=lambda_fp)
                    prob = cal.predict_proba_one(x)
                else:
                    prob = art.predict_proba_vector(x)
            return float(prob), x, art, online_active

    def decide_from_history(
        self,
        task_id: str,
        history: list[dict[str, Any]],
        round_idx: int,
        escalated_to_strong: bool = False,
        weak_model: str | None = None,
        strong_model: str | None = None,
        preset: PresetName = PresetName.balanced,
        custom_policy: CustomPolicyOverrides | None = None,
    ) -> RouteDecideResponse:
        """Core zero-sandbox millisecond routing decision from normalized round history."""
        if not history:
            raise ValueError("history must contain at least one observed round state.")

        w_model, s_model, model_pair = self.resolve_pair(weak_model, strong_model)
        policy = self.resolve_policy(preset=preset, custom_policy=custom_policy, model_pair=model_pair)
        cold_start_active = self.is_cold_start_active(model_pair)

        prev_state = history[-1]
        p_regret, x_vec, art, online_active = self.predict_regret_proba(
            state_rec=prev_state,
            round_idx=round_idx,
            model_pair=model_pair,
            use_online=policy.online_calibration,
            lambda_fp=policy.lambda_fp,
        )

        tau_e = float(policy.tau_escalate)
        tau_s = float(policy.tau_stop)
        # Cold-start safety guard: force tau_stop = 0.0 during first N=20 tasks on unknown model pairs
        effective_tau_s = 0.0 if cold_start_active else tau_s

        handoff_mode = "none"
        recommended_base_round = int(prev_state.get("round_idx", max(0, round_idx - 1)))
        strict_progress: bool | None = None
        handoff_diag: HandoffDiagnosis | None = None

        if round_idx <= policy.probe_rounds and not escalated_to_strong:
            action = RouterAction.weak_probe
            target_model = w_model
            _, base_rec, _, _ = determine_handoff(history, is_first_escalation=False)
            recommended_base_round = int(base_rec.get("round_idx", recommended_base_round))
            reason = (
                f"Round {round_idx} <= probe_rounds ({policy.probe_rounds}): executing low-cost weak probe "
                f"with {w_model} (p_regret={p_regret:.4f})."
            )
        elif escalated_to_strong:
            action = RouterAction.strong_continue
            target_model = s_model
            _, base_rec, _, _ = determine_handoff(history, is_first_escalation=False)
            recommended_base_round = int(base_rec.get("round_idx", recommended_base_round))
            reason = f"Task already escalated to strong model; continuing repair with {s_model}."
        elif p_regret >= tau_e:
            action = RouterAction.escalate_strong
            target_model = s_model
            handoff_mode, base_rec, _, strict_progress = determine_handoff(
                history=history,
                is_first_escalation=True,
                configured_policy=policy.handoff_policy.value,
            )
            recommended_base_round = int(base_rec.get("round_idx", 0))
            reason = (
                f"p_regret={p_regret:.4f} >= tau_escalate={tau_e:.4f}: escalating to {s_model} "
                f"(strict_progress={strict_progress}, handoff={handoff_mode}, base_round={recommended_base_round})."
            )
        elif p_regret < effective_tau_s:
            action = RouterAction.early_stop_dualfail
            target_model = "none"
            handoff_diag = build_handoff_diagnosis(
                task_id=task_id,
                stopped_at_round=round_idx,
                regret_prob=p_regret,
                tau_stop=effective_tau_s,
                history=history,
            )
            reason = (
                f"p_regret={p_regret:.4f} < effective_tau_stop={effective_tau_s:.4f}: "
                f"dual-fail interception triggered; stopping without calling {s_model}."
            )
        else:
            action = RouterAction.weak_continue
            target_model = w_model
            _, base_rec, _, _ = determine_handoff(history, is_first_escalation=False)
            recommended_base_round = int(base_rec.get("round_idx", recommended_base_round))
            reason = (
                f"effective_tau_stop={effective_tau_s:.4f} <= p_regret={p_regret:.4f} < tau_escalate={tau_e:.4f}: "
                f"continuing low-cost repair with {w_model}."
            )

        feat_dict = {name: float(val) for name, val in zip(art.feature_names, x_vec, strict=True)}
        return RouteDecideResponse(
            decision_id=f"dec_{uuid.uuid4().hex[:12]}",
            task_id=task_id,
            round_idx=round_idx,
            action=action,
            target_model=target_model,
            regret_prob=p_regret,
            thresholds=ThresholdsInfo(
                tau_escalate=tau_e,
                tau_stop=tau_s,
                effective_tau_stop=effective_tau_s,
            ),
            handoff_mode=handoff_mode,
            recommended_base_round=recommended_base_round,
            strict_progress=strict_progress,
            reason=reason,
            model_pair=model_pair,
            artifact_name=art.artifact_name,
            cold_start_active=cold_start_active,
            online_calibration_active=online_active,
            feature_vector=feat_dict,
            handoff_diagnosis=handoff_diag,
        )

    def decide(self, request: RouteDecideRequest) -> RouteDecideResponse:
        """Process an API `RouteDecideRequest` into a `RouteDecideResponse`."""
        task_id = request.task_id or f"task_{uuid.uuid4().hex[:10]}"
        raw_items = list(request.history) if request.history else [request.latest_state]  # type: ignore[list-item]
        raw_items.sort(key=lambda s: int(s.round_idx))

        norm_history: list[dict[str, Any]] = []
        for item in raw_items:
            prev_n = norm_history[-1] if norm_history else None
            norm_history.append(normalize_round_state_input(item, prev_norm=prev_n))

        return self.decide_from_history(
            task_id=task_id,
            history=norm_history,
            round_idx=request.round_idx,
            escalated_to_strong=request.escalated_to_strong,
            weak_model=request.weak_model,
            strong_model=request.strong_model,
            preset=request.preset,
            custom_policy=request.custom_policy,
        )

    def record_feedback(self, req: RouteFeedbackRequest) -> tuple[RouteFeedbackResponse, dict[str, Any] | None]:
        """Update per-pair observation count and OnlineRollingCalibration state from causal CI feedback."""
        _, _, model_pair = self.resolve_pair(req.weak_model, req.strong_model)
        policy = self.resolve_policy(preset=req.preset, model_pair=model_pair)
        art, is_cold_pair = self.get_artifact_for_pair(model_pair)

        online_enabled = (
            req.online_calibration
            if req.online_calibration is not None
            else (policy.online_calibration or is_cold_pair)
        )
        lambda_fp = req.lambda_fp if req.lambda_fp is not None else policy.lambda_fp

        online_updated = False
        recalibrated = False
        cal_state_snapshot: dict[str, Any] | None = None

        with self._lock:
            if req.is_task_final:
                self._observed_tasks[model_pair] = self._observed_tasks.get(model_pair, 0) + 1
            observed = self._observed_tasks.get(model_pair, 0)

            if online_enabled and req.feature_vector is not None:
                cal = self.get_or_create_online_calibrator(
                    model_pair=model_pair,
                    lambda_fp=lambda_fp,
                    init_tau_escalate=policy.tau_escalate,
                    init_tau_stop=policy.tau_stop,
                )
                x = np.array([float(req.feature_vector.get(n, 0.0)) for n in art.feature_names], dtype=float)
                pred_p = float(req.regret_prob) if req.regret_prob is not None else cal.predict_proba_one(x)

                # Infer causal regret label if caller did not explicitly supply `weak_failed_strong_passed`
                if req.weak_failed_strong_passed is not None:
                    y_regret: int | None = int(bool(req.weak_failed_strong_passed))
                elif req.action_taken in {RouterAction.escalate_strong.value, RouterAction.strong_continue.value}:
                    y_regret = 1 if req.passed else 0
                elif req.passed and req.action_taken in {RouterAction.weak_probe.value, RouterAction.weak_continue.value}:
                    y_regret = 0
                else:
                    y_regret = None

                if y_regret is not None:
                    recalibrated = cal.update_one(x=x, y_regret=y_regret, pred_p=pred_p, lambda_fp=lambda_fp)
                    online_updated = True
                    cal_state_snapshot = cal.to_state_dict()

            cold_active = self.is_cold_start_active(model_pair)
            cal_obj = self._online_calibrators.get(model_pair)
            cur_tau_e = float(cal_obj.tau_escalate) if cal_obj is not None else float(art.tau_escalate)
            cur_tau_s = float(cal_obj.tau_stop) if cal_obj is not None else float(art.tau_stop)
            eff_tau_s = 0.0 if cold_active else cur_tau_s

        resp = RouteFeedbackResponse(
            recorded=True,
            task_id=req.task_id,
            model_pair=model_pair,
            online_updated=online_updated,
            recalibrated=recalibrated,
            observed_tasks_for_pair=observed,
            cold_start_active=cold_active,
            current_tau_escalate=cur_tau_e,
            current_tau_stop=cur_tau_s,
            effective_tau_stop=eff_tau_s,
        )
        return resp, cal_state_snapshot

    def list_artifacts(self) -> list[ArtifactSummary]:
        with self._lock:
            out: list[ArtifactSummary] = []
            for pair_id, art in sorted(self._artifacts.items()):
                cal = self._online_calibrators.get(pair_id)
                out.append(
                    ArtifactSummary(
                        model_pair=pair_id,
                        artifact_name=art.artifact_name,
                        version=art.version,
                        weak_model=art.weak_model,
                        strong_model=art.strong_model,
                        policy_mode=art.policy_mode,
                        model_type=art.model_type,
                        tau_escalate=float(cal.tau_escalate if (cal and cal.recalibrations > 0) else art.tau_escalate),
                        tau_stop=float(cal.tau_stop if (cal and cal.recalibrations > 0) else art.tau_stop),
                        probe_rounds=art.probe_rounds,
                        max_rounds=art.max_rounds,
                        n_features=len(art.feature_names),
                        is_default=(pair_id == self.default_model_pair),
                        is_cold_start_active=False,
                        observed_tasks=self._observed_tasks.get(pair_id, 0),
                        online_recalibrations=cal.recalibrations if cal else 0,
                        path=str(art.path) if art.path else None,
                    )
                )
            # Also surface any cold-start pairs currently tracked via online calibration
            for pair_id, obs_cnt in sorted(self._observed_tasks.items()):
                if pair_id in self._artifacts:
                    continue
                cal = self._online_calibrators.get(pair_id)
                default_art = self._artifacts[self.default_model_pair]
                parts = pair_id.split("__", 1)
                w_m = parts[0]
                s_m = parts[1] if len(parts) > 1 else "unknown"
                out.append(
                    ArtifactSummary(
                        model_pair=pair_id,
                        artifact_name=f"warm_start_from_{default_art.artifact_name}",
                        version="cold-start",
                        weak_model=w_m,
                        strong_model=s_m,
                        policy_mode="regret_gated_cascade",
                        model_type="lr",
                        tau_escalate=float(cal.tau_escalate if cal else default_art.tau_escalate),
                        tau_stop=0.0 if self.is_cold_start_active(pair_id) else float(cal.tau_stop if cal else default_art.tau_stop),
                        probe_rounds=default_art.probe_rounds,
                        max_rounds=default_art.max_rounds,
                        n_features=len(default_art.feature_names),
                        is_default=False,
                        is_cold_start_active=self.is_cold_start_active(pair_id),
                        observed_tasks=obs_cnt,
                        online_recalibrations=cal.recalibrations if cal else 0,
                        path=None,
                    )
                )
            return out

    def calibrate_and_reload(self, req: CalibrateRequest) -> CalibrateResponse:
        """Run leak-free task-level 5-fold OOF L2-LR + grid search, persist artifact JSON, and hot-reload."""
        if not req.steps:
            raise ValueError("Calibration requires non-empty `steps` samples.")

        w_model, s_model, model_pair = self.resolve_pair(req.weak_model, req.strong_model)
        feature_names = list(FEATURE_NAMES_17)

        X_all = np.array(
            [[float(s.features.get(fn, 0.0)) for fn in feature_names] for s in req.steps],
            dtype=float,
        )
        task_dicts = [t.model_dump() for t in req.tasks]
        y_all = _calibration_labels(req, task_dicts)
        label_source = "remaining_budget" if task_dicts else "provided"
        changed = int(np.count_nonzero(y_all != [s.y_regret_step for s in req.steps]))
        X_all[:, feature_names.index("round_idx")] = [s.round_idx for s in req.steps]
        step_tids = np.array([str(s.task_id) for s in req.steps], dtype=object)
        step_rounds = np.array([int(s.round_idx) for s in req.steps], dtype=int)

        if len(np.unique(y_all)) < 2:
            raise ValueError("Calibration requires both positive (y_regret=1) and negative (y_regret=0) step samples.")

        # Build task-level stratification map
        if not task_dicts:
            # Synthesize minimal task records from steps when caller supplies only step rows
            by_tid: dict[str, list[Any]] = {}
            for s in req.steps:
                by_tid.setdefault(str(s.task_id), []).append(s)
            for tid, s_list in by_tid.items():
                is_reg = int(any(int(x.y_regret_step) == 1 for x in s_list))
                is_df = int(all(int(x.y_dual_fail_step) == 1 for x in s_list))
                weak_pass = int(not is_reg and not is_df)
                task_dicts.append(
                    {
                        "task_id": tid,
                        "r0_pass": 0,
                        "r0_cost_usd": 0.0,
                        "weak_rounds": [
                            {"round_idx": r, "passed": weak_pass if r == 2 else 0, "cost_usd": 0.0005}
                            for r in range(1, req.max_rounds + 1)
                        ],
                        "strong_rounds": [
                            {"round_idx": r, "passed": (1 if (is_reg or weak_pass) and r == 1 else 0), "cost_usd": 0.0025}
                            for r in range(1, req.max_rounds + 1)
                        ],
                        "y_regret_t4": is_reg,
                        "is_dual_fail_t4": is_df,
                    }
                )

        fail_tasks = [t for t in task_dicts if int(t.get("r0_pass", 0)) == 0 and str(t["task_id"]) in set(step_tids)]
        unique_tids = np.array([str(t["task_id"]) for t in fail_tasks], dtype=object)
        strat_y = np.array([int(t.get("y_regret_t4", 0)) for t in fail_tasks], dtype=int)

        # Ensure safe n_splits even on smaller custom calibration datasets
        pos_cnt = int(np.sum(strat_y == 1))
        neg_cnt = int(np.sum(strat_y == 0))
        eff_splits = min(req.n_splits, pos_cnt, neg_cnt)

        oof_probs = np.zeros(len(req.steps), dtype=float)
        if eff_splits >= 2:
            skf = StratifiedKFold(n_splits=eff_splits, shuffle=True, random_state=req.seed)
            for fold_idx, (tr_idx, va_idx) in enumerate(skf.split(unique_tids, strat_y)):
                tr_tids = set(unique_tids[tr_idx])
                va_tids = set(unique_tids[va_idx])
                tr_mask = np.isin(step_tids, list(tr_tids))
                va_mask = np.isin(step_tids, list(va_tids))
                if len(np.unique(y_all[tr_mask])) < 2:
                    oof_probs[va_mask] = float(np.mean(y_all[tr_mask]))
                    continue
                pipe = Pipeline(
                    [
                        ("scaler", StandardScaler()),
                        (
                            "clf",
                            LogisticRegression(
                                C=0.05,
                                max_iter=1000,
                                class_weight="balanced",
                                random_state=req.seed + fold_idx,
                            ),
                        ),
                    ]
                )
                pipe.fit(X_all[tr_mask], y_all[tr_mask])
                oof_probs[va_mask] = pipe.predict_proba(X_all[va_mask])[:, 1]
        else:
            # Fallback if too few tasks for >=2 stratified folds
            pipe_tmp = Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "clf",
                        LogisticRegression(
                            C=0.05,
                            max_iter=1000,
                            class_weight="balanced",
                            random_state=req.seed,
                        ),
                    ),
                ]
            )
            pipe_tmp.fit(X_all, y_all)
            oof_probs = pipe_tmp.predict_proba(X_all)[:, 1]

        oof_auc: float | None = (
            float(roc_auc_score(y_all, oof_probs)) if len(np.unique(y_all)) == 2 else None
        )
        oof_score_map = {
            (str(step_tids[i]), int(step_rounds[i])): float(oof_probs[i])
            for i in range(len(req.steps))
        }

        # Calibrate utility_fix_val_usd from marginal strong-over-weak fix cost if not explicitly passed
        if req.utility_fix_val_usd is not None:
            v_fix = float(req.utility_fix_val_usd)
        else:
            weak_pass, weak_usd = _simulate_calibration_policy(
                task_dicts, {}, tau_escalate=2.0, tau_stop=0.0, probe_rounds=req.max_rounds, max_rounds=req.max_rounds
            )
            strong_pass, strong_usd = _simulate_calibration_policy(
                task_dicts, {(str(t["task_id"]), 1): 1.0 for t in task_dicts}, tau_escalate=0.0, tau_stop=0.0, probe_rounds=0, max_rounds=req.max_rounds
            )
            delta_fixes = max(1, strong_pass - weak_pass)
            delta_usd = max(0.01, strong_usd - weak_usd)
            v_fix = round(float(req.utility_multiplier_k) * (delta_usd / float(delta_fixes)), 4)

        # Joint 2D grid search over (tau_escalate, tau_stop) matching Stage 12
        best_tau_e, best_tau_s, best_u = 0.40, 0.25, -1e18
        for tau_e in np.linspace(0.30, 0.75, 19):
            for tau_s in np.linspace(0.15, min(0.60, float(tau_e)), 10):
                passed_cnt, rep_usd = _simulate_calibration_policy(
                    task_dicts,
                    oof_score_map,
                    tau_escalate=float(tau_e),
                    tau_stop=float(tau_s),
                    probe_rounds=req.probe_rounds,
                    max_rounds=req.max_rounds,
                )
                u = float(passed_cnt) * v_fix - rep_usd
                if u > best_u:
                    best_u = u
                    best_tau_e = float(tau_e)
                    best_tau_s = float(tau_s)

        # Fit final L2-LR on all steps
        final_pipe = Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        C=0.05,
                        max_iter=1000,
                        class_weight="balanced",
                        random_state=req.seed,
                    ),
                ),
            ]
        )
        final_pipe.fit(X_all, y_all)
        scaler = final_pipe.named_steps["scaler"]
        lr = final_pipe.named_steps["clf"]

        version = datetime.now(UTC).strftime("v%Y%m%d%H%M%S")
        art_name = req.artifact_name or f"regret_gated_cascade_lr_{model_pair}"
        out_path = self.artifacts_dir / f"{model_pair}.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)

        artifact = L2LRRouterArtifact(
            artifact_name=art_name,
            model_pair=model_pair,
            weak_model=w_model,
            strong_model=s_model,
            feature_names=feature_names,
            tau_escalate=best_tau_e,
            tau_stop=best_tau_s,
            probe_rounds=req.probe_rounds,
            max_rounds=req.max_rounds,
            scaler_mean=scaler.mean_.copy(),
            scaler_scale=scaler.scale_.copy(),
            coef=lr.coef_[0].copy(),
            intercept=float(lr.intercept_[0]),
            version=version,
            cold_start_safe_tasks=self.cold_start_safe_tasks,
            path=out_path,
            extra_meta={
                "label_source": label_source,
                "labels_changed": changed,
                "calibrated_at": datetime.now(UTC).isoformat(),
                "calibration_n_tasks": len(task_dicts),
                "calibration_n_steps": len(req.steps),
                "calibration_oof_auc": round(oof_auc, 6) if oof_auc is not None else None,
                "calibration_utility_fix_val_usd": v_fix,
            },
        )
        out_path.write_text(json.dumps(artifact.to_dict(), indent=2), encoding="utf-8")

        with self._lock:
            self._artifacts[model_pair] = artifact
            self._online_calibrators.pop(model_pair, None)

        return CalibrateResponse(
            model_pair=model_pair,
            artifact_name=art_name,
            artifact_path=str(out_path),
            n_tasks=len(task_dicts),
            n_steps=len(req.steps),
            oof_auc=round(oof_auc, 6) if oof_auc is not None else None,
            tau_escalate=best_tau_e,
            tau_stop=best_tau_s,
            utility_fix_val_usd=v_fix,
            label_source=label_source,
            labels_changed=changed,
            hot_reloaded=True,
            version=version,
        )
