"""Pydantic v2 data models for acr_service core engine and FastAPI endpoints."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PresetName(str, Enum):
    economy = "economy"
    balanced = "balanced"
    quality = "quality"
    custom = "custom"


class HandoffPolicy(str, Enum):
    rollback_c0_with_notice = "rollback_c0_with_notice"
    reset_clean_c0 = "reset_clean_c0"
    keep_weak = "keep_weak"


class RouterAction(str, Enum):
    weak_probe = "weak_probe"
    weak_continue = "weak_continue"
    escalate_strong = "escalate_strong"
    strong_continue = "strong_continue"
    early_stop_dualfail = "early_stop_dualfail"


class StoppedReason(str, Enum):
    passed_c0 = "passed_c0"
    passed = "passed"
    early_stop_dualfail = "early_stop_dualfail"
    max_rounds_reached = "max_rounds_reached"
    budget_exceeded = "budget_exceeded"
    error = "error"


class JobStatus(str, Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"


class CustomPolicyOverrides(BaseModel):
    """Request-level overrides allowed under `custom` (or fine-tuned on any preset)."""

    tau_escalate: float | None = Field(default=None, ge=0.0, le=1.0)
    tau_stop: float | None = Field(default=None, ge=0.0, le=1.0)
    probe_rounds: int | None = Field(default=None, ge=0, le=10)
    max_rounds: int | None = Field(default=None, ge=1, le=12)
    handoff_policy: HandoffPolicy | None = None
    online_calibration: bool | None = None
    max_budget_usd: float | None = Field(default=None, gt=0.0)
    lambda_fp: float | None = Field(default=None, ge=0.0, le=5.0)
    utility_multiplier_k: float | None = Field(default=None, gt=0.0, le=50.0)


class ResolvedPolicy(BaseModel):
    """Fully resolved runtime policy after combining preset, artifact, and overrides."""

    preset: PresetName = PresetName.balanced
    utility_multiplier_k: float = 2.0
    lambda_fp: float = 0.28
    probe_rounds: int = 1
    max_rounds: int = 4
    tau_escalate: float = 0.40
    tau_stop: float = 0.31666666666666665
    handoff_policy: HandoffPolicy = HandoffPolicy.rollback_c0_with_notice
    online_calibration: bool = False
    max_budget_usd: float | None = None


class CIDiagnostics(BaseModel):
    """Standardized zero-token per-round CI diagnostic features."""

    error_category: str = "OtherRuntime"
    exception_type: str = "UnknownError"
    failed_test_name: str = "unknown"
    cleaned_traceback: str = ""
    raw_error_len: int = 0
    cleaned_trace_len: int = 0
    traceback_lines: int = 0
    traceback_depth: int = 0
    has_task_func_frame: int = 0
    error_is_assertion: int = 0
    error_is_runtime: int = 0
    error_is_timeout_or_import: int = 0
    tests_run: int = 0
    num_failures: int = 0
    num_errors: int = 0
    failed_tests_count: int = 0
    fail_ratio: float = 0.0


class ProgressFeatures(BaseModel):
    """Cross-round dynamic progress features comparing round r against round r-1."""

    prev_failed_tests_count: int = 0
    delta_failed_tests: int = 0
    progress_state: Literal["better", "same", "worse"] = "same"
    stagnation_rounds: int = 0
    error_transition: str = "Init->RT"
    code_changed: int = 0


class RoundRecord(BaseModel):
    """Complete execution and routing telemetry for a single round (r=0..max_rounds)."""

    round_idx: int
    model_role: Literal["weak", "strong", "none"]
    model_name: str
    action: str
    regret_prob: float = 0.0
    passed: bool = False
    status: str = "fail"
    code: str = ""
    raw_error: str = ""
    diagnostics: CIDiagnostics = Field(default_factory=CIDiagnostics)
    progress: ProgressFeatures = Field(default_factory=ProgressFeatures)
    handoff_mode: str = "none"
    source_round_idx: int = 0
    reverted_to_best: bool = False
    prompt_tokens: int = 0
    completion_tokens: int = 0
    reasoning_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    latency_sec: float = 0.0
    eval_sec: float = 0.0
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class HandoffDiagnosis(BaseModel):
    """Structured engineering handoff report returned when `early_stop_dualfail` triggers."""

    task_id: str
    stopped_at_round: int
    regret_prob: float
    tau_stop: float
    error_category: str
    exception_type: str
    failed_test_name: str
    failed_tests_count: int
    tests_run: int
    fail_ratio: float
    stagnation_rounds: int
    weak_attempts: int
    stagnation_reason: str
    failure_summary: str
    recommended_human_actions: list[str] = Field(default_factory=list)


class CostReport(BaseModel):
    """Per-task token, USD cost, latency, and estimated Full-Strong savings ledger."""

    total_usd: float = 0.0
    c0_usd: float = 0.0
    repair_usd: float = 0.0
    weak_usd: float = 0.0
    strong_usd: float = 0.0
    estimated_full_strong_usd: float = 0.0
    estimated_saving_usd: float = 0.0
    estimated_saving_pct: float = 0.0
    total_tokens: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    weak_calls: int = 0
    strong_calls: int = 0
    total_latency_sec: float = 0.0


# ------------------------------------------------------------------------------
# API Request / Response Models
# ------------------------------------------------------------------------------


class RepairRequest(BaseModel):
    """End-to-end managed repair request (`POST /v1/repair` & `/v1/repair/jobs`)."""

    task_id: str | None = Field(default=None, description="Optional caller-supplied task identifier.")
    task_prompt: str = Field(..., min_length=1, description="Problem specification / docstring / prompt.")
    test_code: str = Field(..., min_length=1, description="Unit-test code (unittest or pytest).")
    initial_code: str | None = Field(
        default=None,
        description="Optional existing C0 candidate code. If omitted, weak model generates C0.",
    )
    entry_point: str | None = Field(default="task_func", description="Target Python entry point name.")
    test_framework: Literal["auto", "unittest", "pytest"] = "auto"
    weak_model: str | None = Field(default=None, description="Weak model name or alias (default: qwen3-coder-flash).")
    strong_model: str | None = Field(default=None, description="Strong model name or alias (default: deepseek-v4-pro).")
    preset: PresetName = PresetName.balanced
    custom_policy: CustomPolicyOverrides | None = None
    stream: bool = False
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, ge=64, le=32768)
    eval_timeout_sec: float = Field(default=20.0, gt=0.5, le=300.0)


class RepairResponse(BaseModel):
    """End-to-end managed repair response."""

    task_id: str
    passed: bool
    final_code: str
    stopped_reason: StoppedReason
    preset: PresetName
    model_pair: str
    weak_model: str
    strong_model: str
    handoff_diagnosis: HandoffDiagnosis | None = None
    cost_report: CostReport
    rounds: list[RoundRecord] = Field(default_factory=list)


class RepairJobCreateResponse(BaseModel):
    job_id: str
    task_id: str
    status: JobStatus
    created_at: str


class RepairJobStatusResponse(BaseModel):
    job_id: str
    task_id: str
    status: JobStatus
    created_at: str
    updated_at: str
    error: str | None = None
    result: RepairResponse | None = None


class RoundStateInput(BaseModel):
    """Per-round diagnostic state supplied by external callers to `/v1/route/decide`."""

    round_idx: int = Field(..., ge=0)
    passed: bool = False
    status: str = "fail"
    raw_error: str = ""
    ci_output: str | None = Field(
        default=None,
        description="Optional raw pytest/unittest stdout+stderr; parsed automatically if provided.",
    )
    test_framework: Literal["auto", "unittest", "pytest"] = "auto"
    tests_run: int | None = Field(default=None, ge=0)
    num_failures: int | None = Field(default=None, ge=0)
    num_errors: int | None = Field(default=None, ge=0)
    failed_tests_count: int | None = Field(default=None, ge=0)
    fail_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    error_category: str | None = None
    exception_type: str | None = None
    failed_test_name: str | None = None
    raw_error_len: int | None = Field(default=None, ge=0)
    traceback_depth: int | None = Field(default=None, ge=0)
    has_task_func_frame: int | None = Field(default=None, ge=0, le=1)
    error_is_assertion: int | None = Field(default=None, ge=0, le=1)
    error_is_runtime: int | None = Field(default=None, ge=0, le=1)
    error_is_timeout_or_import: int | None = Field(default=None, ge=0, le=1)
    prev_failed_tests_count: int | None = Field(default=None, ge=0)
    delta_failed_tests: int | None = None
    progress_state: Literal["better", "same", "worse"] | None = None
    stagnation_rounds: int | None = Field(default=None, ge=0)
    error_transition: str | None = None
    code_changed: int | None = Field(default=None, ge=0, le=1)
    code: str | None = None
    model_role: Literal["weak", "strong", "none"] | None = None


class RouteDecideRequest(BaseModel):
    """Lightweight zero-sandbox routing decision request (`POST /v1/route/decide`)."""

    task_id: str | None = None
    round_idx: int = Field(..., ge=1, description="Upcoming repair round index (1-based).")
    escalated_to_strong: bool = Field(
        default=False,
        description="Whether this task has already escalated to the strong model in an earlier round.",
    )
    weak_model: str | None = None
    strong_model: str | None = None
    preset: PresetName = PresetName.balanced
    custom_policy: CustomPolicyOverrides | None = None
    history: list[RoundStateInput] = Field(
        default_factory=list,
        description="Observed round states up to round_idx - 1 (must contain at least the latest state).",
    )
    latest_state: RoundStateInput | None = Field(
        default=None,
        description="Shortcut for passing only the latest observed state when history is omitted.",
    )

    @model_validator(mode="after")
    def _ensure_state(self) -> "RouteDecideRequest":
        if not self.history and self.latest_state is None:
            raise ValueError("Either `history` (non-empty) or `latest_state` must be provided.")
        return self


class ThresholdsInfo(BaseModel):
    tau_escalate: float
    tau_stop: float
    effective_tau_stop: float


class RouteDecideResponse(BaseModel):
    """Millisecond-latency routing decision returned by `POST /v1/route/decide`."""

    decision_id: str
    task_id: str
    round_idx: int
    action: RouterAction
    target_model: str
    regret_prob: float
    thresholds: ThresholdsInfo
    handoff_mode: str
    recommended_base_round: int
    strict_progress: bool | None = None
    reason: str
    model_pair: str
    artifact_name: str
    cold_start_active: bool = False
    online_calibration_active: bool = False
    feature_vector: dict[str, float] = Field(default_factory=dict)
    handoff_diagnosis: HandoffDiagnosis | None = None


class RouteFeedbackRequest(BaseModel):
    """Execution outcome & cost feedback for ledger + OnlineRollingCalibration update."""

    task_id: str
    decision_id: str | None = None
    round_idx: int = Field(..., ge=0)
    weak_model: str | None = None
    strong_model: str | None = None
    preset: PresetName = PresetName.balanced
    action_taken: str
    passed: bool
    weak_failed_strong_passed: bool | None = Field(
        default=None,
        description="Explicit regret label y_regret (1 if weak failed & strong passed, else 0). Inferred if omitted.",
    )
    regret_prob: float | None = Field(default=None, ge=0.0, le=1.0)
    feature_vector: dict[str, float] | None = None
    cost_usd: float = Field(default=0.0, ge=0.0)
    estimated_full_strong_usd: float | None = Field(default=None, ge=0.0)
    latency_sec: float = Field(default=0.0, ge=0.0)
    weak_calls: int = Field(default=0, ge=0)
    strong_calls: int = Field(default=0, ge=0)
    early_stopped: bool = False
    online_calibration: bool | None = None
    lambda_fp: float | None = Field(default=None, ge=0.0, le=5.0)
    is_task_final: bool = True


class RouteFeedbackResponse(BaseModel):
    recorded: bool
    task_id: str
    model_pair: str
    online_updated: bool
    recalibrated: bool
    observed_tasks_for_pair: int
    cold_start_active: bool
    current_tau_escalate: float
    current_tau_stop: float
    effective_tau_stop: float


class CalibrationStepSample(BaseModel):
    """Single step observation for offline 5-fold OOF calibration."""

    task_id: str
    round_idx: int = Field(..., ge=1)
    features: dict[str, float]
    y_regret_step: int = Field(..., ge=0, le=1)
    y_dual_fail_step: int = Field(default=0, ge=0, le=1)


class CalibrationRoundOutcome(BaseModel):
    round_idx: int = Field(..., ge=0)
    passed: int = Field(..., ge=0, le=1)
    cost_usd: float = Field(default=0.0, ge=0.0)
    latency_sec: float = Field(default=0.0, ge=0.0)


class CalibrationTaskRecord(BaseModel):
    """Task-level dual trajectory record used during OOF grid search simulation."""

    task_id: str
    r0_pass: int = Field(default=0, ge=0, le=1)
    r0_cost_usd: float = Field(default=0.0, ge=0.0)
    weak_rounds: list[CalibrationRoundOutcome] = Field(default_factory=list)
    strong_rounds: list[CalibrationRoundOutcome] = Field(default_factory=list)
    y_regret_t4: int = Field(default=0, ge=0, le=1)
    is_dual_fail_t4: int = Field(default=0, ge=0, le=1)


class CalibrateRequest(BaseModel):
    """Trigger 5-fold task-level OOF calibration and hot-reload artifact for a model pair."""

    weak_model: str
    strong_model: str
    artifact_name: str | None = None
    utility_multiplier_k: float = Field(default=2.0, gt=0.0, le=50.0)
    utility_fix_val_usd: float | None = Field(default=None, gt=0.0)
    probe_rounds: int = Field(default=1, ge=0, le=4)
    max_rounds: int = Field(default=4, ge=1, le=8)
    n_splits: int = Field(default=5, ge=2, le=10)
    seed: int = 42
    use_ledger_data: bool = Field(
        default=False,
        description="If true and tasks/steps are omitted, calibrate from persisted ledger records.",
    )
    tasks: list[CalibrationTaskRecord] = Field(default_factory=list)
    steps: list[CalibrationStepSample] = Field(default_factory=list)


class CalibrateResponse(BaseModel):
    label_source: Literal["remaining_budget", "provided"]
    labels_changed: int
    model_pair: str
    artifact_name: str
    artifact_path: str
    n_tasks: int
    n_steps: int
    oof_auc: float | None
    tau_escalate: float
    tau_stop: float
    utility_fix_val_usd: float
    hot_reloaded: bool = True
    version: str


class ArtifactSummary(BaseModel):
    model_config = ConfigDict(extra="allow")

    model_pair: str
    artifact_name: str
    version: str
    weak_model: str
    strong_model: str
    policy_mode: str
    model_type: str
    tau_escalate: float
    tau_stop: float
    probe_rounds: int
    max_rounds: int
    n_features: int
    is_default: bool = False
    is_cold_start_active: bool = False
    observed_tasks: int = 0
    online_recalibrations: int = 0
    path: str | None = None


class ArtifactListResponse(BaseModel):
    default_model_pair: str
    artifacts: list[ArtifactSummary]


class MetricsSummaryResponse(BaseModel):
    total_tasks: int
    passed_tasks: int
    pass_rate_pct: float
    total_cost_usd: float
    avg_cost_per_task_usd: float
    estimated_full_strong_usd: float
    estimated_saving_usd: float
    estimated_saving_pct: float
    strong_route_rate_pct: float
    dual_fail_interception_rate_pct: float
    early_stop_tasks: int
    avg_latency_sec: float
    total_decisions: int
    total_feedback_events: int
    by_model_pair: dict[str, dict[str, Any]] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"] = "ok"
    service: str = "acr_service"
    version: str = "1.0.0"
    loaded_artifacts: int = 0
    default_model_pair: str = "qwen3-coder-flash__deepseek-v4-pro"
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
