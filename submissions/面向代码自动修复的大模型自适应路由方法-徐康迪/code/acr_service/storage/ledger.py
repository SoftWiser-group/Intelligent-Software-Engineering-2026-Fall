"""SQLite persistence ledger for trajectories, jobs, online calibration state, and cost metrics."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from acr_service.core.schemas import (
    CalibrationStepSample,
    JobStatus,
    MetricsSummaryResponse,
    RepairJobStatusResponse,
    RepairRequest,
    RepairResponse,
    RouteDecideResponse,
    RouteFeedbackRequest,
    RouterAction,
    StoppedReason,
)

SERVICE_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = SERVICE_ROOT / "storage" / "acr_ledger.db"


class SQLiteLedger:
    """Thread-safe SQLite ledger persisting repair runs, async jobs, routing telemetry, and calibration state."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        resolved = db_path or os.getenv("ACR_DB_PATH") or DEFAULT_DB_PATH
        self.db_path = Path(resolved)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS repair_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL,
                    model_pair TEXT NOT NULL,
                    weak_model TEXT NOT NULL,
                    strong_model TEXT NOT NULL,
                    preset TEXT NOT NULL,
                    passed INTEGER NOT NULL,
                    stopped_reason TEXT NOT NULL,
                    total_usd REAL NOT NULL,
                    estimated_full_strong_usd REAL NOT NULL,
                    weak_calls INTEGER NOT NULL,
                    strong_calls INTEGER NOT NULL,
                    early_stopped INTEGER NOT NULL,
                    total_latency_sec REAL NOT NULL,
                    rounds_json TEXT NOT NULL,
                    diagnosis_json TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS repair_jobs (
                    job_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    request_json TEXT NOT NULL,
                    result_json TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS route_decisions (
                    decision_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    round_idx INTEGER NOT NULL,
                    model_pair TEXT NOT NULL,
                    preset TEXT NOT NULL,
                    action TEXT NOT NULL,
                    target_model TEXT NOT NULL,
                    regret_prob REAL NOT NULL,
                    tau_escalate REAL NOT NULL,
                    effective_tau_stop REAL NOT NULL,
                    handoff_mode TEXT NOT NULL,
                    feature_vector_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS route_feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL,
                    decision_id TEXT,
                    round_idx INTEGER NOT NULL,
                    model_pair TEXT NOT NULL,
                    action_taken TEXT NOT NULL,
                    passed INTEGER NOT NULL,
                    y_regret INTEGER,
                    regret_prob REAL,
                    feature_vector_json TEXT,
                    cost_usd REAL NOT NULL,
                    estimated_full_strong_usd REAL NOT NULL,
                    latency_sec REAL NOT NULL,
                    weak_calls INTEGER NOT NULL,
                    strong_calls INTEGER NOT NULL,
                    early_stopped INTEGER NOT NULL,
                    is_task_final INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS online_calibration_state (
                    model_pair TEXT PRIMARY KEY,
                    observed_tasks INTEGER NOT NULL,
                    state_json TEXT,
                    updated_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_repair_runs_pair ON repair_runs(model_pair);
                CREATE INDEX IF NOT EXISTS idx_route_decisions_task ON route_decisions(task_id);
                CREATE INDEX IF NOT EXISTS idx_route_feedback_pair ON route_feedback(model_pair);
                """
            )

    def record_repair_run(self, resp: RepairResponse) -> None:
        now = datetime.now(UTC).isoformat()
        early_stopped = int(resp.stopped_reason == StoppedReason.early_stop_dualfail)
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO repair_runs (
                    task_id, model_pair, weak_model, strong_model, preset,
                    passed, stopped_reason, total_usd, estimated_full_strong_usd,
                    weak_calls, strong_calls, early_stopped, total_latency_sec,
                    rounds_json, diagnosis_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    resp.task_id,
                    resp.model_pair,
                    resp.weak_model,
                    resp.strong_model,
                    resp.preset.value,
                    int(resp.passed),
                    resp.stopped_reason.value,
                    float(resp.cost_report.total_usd),
                    float(resp.cost_report.estimated_full_strong_usd),
                    int(resp.cost_report.weak_calls),
                    int(resp.cost_report.strong_calls),
                    early_stopped,
                    float(resp.cost_report.total_latency_sec),
                    json.dumps([r.model_dump() for r in resp.rounds], ensure_ascii=False),
                    json.dumps(resp.handoff_diagnosis.model_dump(), ensure_ascii=False)
                    if resp.handoff_diagnosis
                    else None,
                    now,
                ),
            )

    def create_job(self, job_id: str, task_id: str, request: RepairRequest) -> str:
        now = datetime.now(UTC).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO repair_jobs (job_id, task_id, status, request_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    task_id,
                    JobStatus.queued.value,
                    request.model_dump_json(),
                    now,
                    now,
                ),
            )
        return now

    def update_job(
        self,
        job_id: str,
        status: JobStatus,
        result: RepairResponse | None = None,
        error: str | None = None,
    ) -> None:
        now = datetime.now(UTC).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                UPDATE repair_jobs
                SET status = ?, result_json = ?, error = ?, updated_at = ?
                WHERE job_id = ?
                """,
                (
                    status.value,
                    result.model_dump_json() if result is not None else None,
                    error,
                    now,
                    job_id,
                ),
            )

    def get_job(self, job_id: str) -> RepairJobStatusResponse | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT job_id, task_id, status, result_json, error, created_at, updated_at "
                "FROM repair_jobs WHERE job_id = ?",
                (job_id,),
            ).fetchone()
        if row is None:
            return None
        res_obj = RepairResponse.model_validate_json(row["result_json"]) if row["result_json"] else None
        return RepairJobStatusResponse(
            job_id=str(row["job_id"]),
            task_id=str(row["task_id"]),
            status=JobStatus(str(row["status"])),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
            error=row["error"],
            result=res_obj,
        )

    def record_decision(self, decision: RouteDecideResponse, preset: str) -> None:
        now = datetime.now(UTC).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO route_decisions (
                    decision_id, task_id, round_idx, model_pair, preset,
                    action, target_model, regret_prob, tau_escalate,
                    effective_tau_stop, handoff_mode, feature_vector_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    decision.decision_id,
                    decision.task_id,
                    int(decision.round_idx),
                    decision.model_pair,
                    preset,
                    decision.action.value,
                    decision.target_model,
                    float(decision.regret_prob),
                    float(decision.thresholds.tau_escalate),
                    float(decision.thresholds.effective_tau_stop),
                    decision.handoff_mode,
                    json.dumps(decision.feature_vector, ensure_ascii=False),
                    now,
                ),
            )

    def get_decision_features(self, decision_id: str) -> tuple[dict[str, float] | None, float | None]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT feature_vector_json, regret_prob FROM route_decisions WHERE decision_id = ?",
                (decision_id,),
            ).fetchone()
        if row is None:
            return None, None
        fv = json.loads(row["feature_vector_json"]) if row["feature_vector_json"] else None
        return fv, float(row["regret_prob"])

    def record_feedback(
        self,
        req: RouteFeedbackRequest,
        model_pair: str,
        resolved_features: dict[str, float] | None = None,
        resolved_prob: float | None = None,
    ) -> None:
        now = datetime.now(UTC).isoformat()
        y_regret: int | None = None
        if req.weak_failed_strong_passed is not None:
            y_regret = int(bool(req.weak_failed_strong_passed))
        elif req.action_taken in {RouterAction.escalate_strong.value, RouterAction.strong_continue.value}:
            y_regret = 1 if req.passed else 0
        elif req.passed and req.action_taken in {RouterAction.weak_probe.value, RouterAction.weak_continue.value}:
            y_regret = 0

        est_fs = (
            float(req.estimated_full_strong_usd)
            if req.estimated_full_strong_usd is not None
            else float(req.cost_usd)
        )
        fv = resolved_features if resolved_features is not None else req.feature_vector
        prob = resolved_prob if resolved_prob is not None else req.regret_prob

        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO route_feedback (
                    task_id, decision_id, round_idx, model_pair, action_taken,
                    passed, y_regret, regret_prob, feature_vector_json,
                    cost_usd, estimated_full_strong_usd, latency_sec,
                    weak_calls, strong_calls, early_stopped, is_task_final, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    req.task_id,
                    req.decision_id,
                    int(req.round_idx),
                    model_pair,
                    req.action_taken,
                    int(bool(req.passed)),
                    y_regret,
                    float(prob) if prob is not None else None,
                    json.dumps(fv, ensure_ascii=False) if fv is not None else None,
                    float(req.cost_usd),
                    est_fs,
                    float(req.latency_sec),
                    int(req.weak_calls),
                    int(req.strong_calls),
                    int(bool(req.early_stopped or req.action_taken == RouterAction.early_stop_dualfail.value)),
                    int(bool(req.is_task_final)),
                    now,
                ),
            )

    def save_online_state(
        self,
        model_pair: str,
        observed_tasks: int,
        state_dict: dict[str, Any] | None,
    ) -> None:
        now = datetime.now(UTC).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO online_calibration_state (model_pair, observed_tasks, state_json, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(model_pair) DO UPDATE SET
                    observed_tasks = excluded.observed_tasks,
                    state_json = COALESCE(excluded.state_json, online_calibration_state.state_json),
                    updated_at = excluded.updated_at
                """,
                (
                    model_pair,
                    int(observed_tasks),
                    json.dumps(state_dict, ensure_ascii=False) if state_dict is not None else None,
                    now,
                ),
            )

    def load_all_online_states(self) -> list[tuple[str, int, dict[str, Any] | None]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT model_pair, observed_tasks, state_json FROM online_calibration_state"
            ).fetchall()
        out: list[tuple[str, int, dict[str, Any] | None]] = []
        for row in rows:
            st = json.loads(row["state_json"]) if row["state_json"] else None
            out.append((str(row["model_pair"]), int(row["observed_tasks"]), st))
        return out

    def load_ledger_calibration_steps(self, model_pair: str) -> list[CalibrationStepSample]:
        """Extract labeled step samples from persisted `route_feedback` for offline calibration."""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT task_id, round_idx, y_regret, passed, feature_vector_json
                FROM route_feedback
                WHERE model_pair = ? AND y_regret IS NOT NULL AND feature_vector_json IS NOT NULL
                """,
                (model_pair,),
            ).fetchall()
        samples: list[CalibrationStepSample] = []
        for row in rows:
            fv = json.loads(row["feature_vector_json"])
            y_reg = int(row["y_regret"])
            y_df = int(y_reg == 0 and int(row["passed"]) == 0)
            samples.append(
                CalibrationStepSample(
                    task_id=str(row["task_id"]),
                    round_idx=max(1, int(row["round_idx"])),
                    features={str(k): float(v) for k, v in fv.items()},
                    y_regret_step=y_reg,
                    y_dual_fail_step=y_df,
                )
            )
        return samples

    def get_metrics_summary(self) -> MetricsSummaryResponse:
        """Aggregate end-to-end cost, pass rate, routing rate, dual-fail interception, and latency."""
        with self._lock, self._connect() as conn:
            repairs = conn.execute(
                """
                SELECT model_pair, passed, total_usd, estimated_full_strong_usd,
                       strong_calls, early_stopped, total_latency_sec
                FROM repair_runs
                """
            ).fetchall()
            feedbacks = conn.execute(
                """
                SELECT model_pair, passed, cost_usd, estimated_full_strong_usd,
                       strong_calls, early_stopped, latency_sec, is_task_final
                FROM route_feedback
                """
            ).fetchall()
            n_decisions = int(conn.execute("SELECT COUNT(*) FROM route_decisions").fetchone()[0])

        total_tasks = 0
        passed_tasks = 0
        total_cost = 0.0
        est_fs_cost = 0.0
        strong_routed_tasks = 0
        early_stop_tasks = 0
        failed_non_strong_or_early = 0
        total_failed_tasks = 0
        total_latency = 0.0
        by_pair: dict[str, dict[str, Any]] = {}

        def _acc(
            pair: str,
            passed: int,
            cost: float,
            est_fs: float,
            strong_calls: int,
            early_stopped: int,
            latency: float,
        ) -> None:
            nonlocal total_tasks, passed_tasks, total_cost, est_fs_cost
            nonlocal strong_routed_tasks, early_stop_tasks, failed_non_strong_or_early
            nonlocal total_failed_tasks, total_latency

            total_tasks += 1
            passed_tasks += passed
            total_cost += cost
            est_fs_cost += est_fs
            used_strong = int(strong_calls > 0)
            strong_routed_tasks += used_strong
            early_stop_tasks += early_stopped
            if passed == 0:
                total_failed_tasks += 1
                if used_strong == 0:
                    failed_non_strong_or_early += 1
            total_latency += latency

            st = by_pair.setdefault(
                pair,
                {
                    "tasks": 0,
                    "passed_tasks": 0,
                    "total_cost_usd": 0.0,
                    "estimated_full_strong_usd": 0.0,
                    "strong_routed_tasks": 0,
                    "early_stop_tasks": 0,
                    "total_latency_sec": 0.0,
                },
            )
            st["tasks"] += 1
            st["passed_tasks"] += passed
            st["total_cost_usd"] += cost
            st["estimated_full_strong_usd"] += est_fs
            st["strong_routed_tasks"] += used_strong
            st["early_stop_tasks"] += early_stopped
            st["total_latency_sec"] += latency

        for r in repairs:
            _acc(
                pair=str(r["model_pair"]),
                passed=int(r["passed"]),
                cost=float(r["total_usd"]),
                est_fs=float(r["estimated_full_strong_usd"]),
                strong_calls=int(r["strong_calls"]),
                early_stopped=int(r["early_stopped"]),
                latency=float(r["total_latency_sec"]),
            )

        for fb in feedbacks:
            if int(fb["is_task_final"]) == 1:
                _acc(
                    pair=str(fb["model_pair"]),
                    passed=int(fb["passed"]),
                    cost=float(fb["cost_usd"]),
                    est_fs=float(fb["estimated_full_strong_usd"]),
                    strong_calls=int(fb["strong_calls"]),
                    early_stopped=int(fb["early_stopped"]),
                    latency=float(fb["latency_sec"]),
                )

        saving_usd = max(0.0, est_fs_cost - total_cost)
        saving_pct = round(100.0 * saving_usd / est_fs_cost, 2) if est_fs_cost > 1e-12 else 0.0
        pass_rate = round(100.0 * passed_tasks / total_tasks, 2) if total_tasks > 0 else 0.0
        strong_rate = round(100.0 * strong_routed_tasks / total_tasks, 2) if total_tasks > 0 else 0.0
        df_interception = (
            round(100.0 * failed_non_strong_or_early / total_failed_tasks, 2)
            if total_failed_tasks > 0
            else 0.0
        )

        formatted_pairs: dict[str, dict[str, Any]] = {}
        for pair, st in by_pair.items():
            cnt = max(1, st["tasks"])
            p_fs = st["estimated_full_strong_usd"]
            p_sav = max(0.0, p_fs - st["total_cost_usd"])
            formatted_pairs[pair] = {
                "tasks": st["tasks"],
                "passed_tasks": st["passed_tasks"],
                "pass_rate_pct": round(100.0 * st["passed_tasks"] / cnt, 2),
                "total_cost_usd": round(st["total_cost_usd"], 6),
                "estimated_full_strong_usd": round(p_fs, 6),
                "estimated_saving_pct": round(100.0 * p_sav / p_fs, 2) if p_fs > 1e-12 else 0.0,
                "strong_route_rate_pct": round(100.0 * st["strong_routed_tasks"] / cnt, 2),
                "early_stop_tasks": st["early_stop_tasks"],
                "avg_latency_sec": round(st["total_latency_sec"] / cnt, 4),
            }

        return MetricsSummaryResponse(
            total_tasks=total_tasks,
            passed_tasks=passed_tasks,
            pass_rate_pct=pass_rate,
            total_cost_usd=round(total_cost, 6),
            avg_cost_per_task_usd=round(total_cost / total_tasks, 6) if total_tasks > 0 else 0.0,
            estimated_full_strong_usd=round(est_fs_cost, 6),
            estimated_saving_usd=round(saving_usd, 6),
            estimated_saving_pct=saving_pct,
            strong_route_rate_pct=strong_rate,
            dual_fail_interception_rate_pct=df_interception,
            early_stop_tasks=early_stop_tasks,
            avg_latency_sec=round(total_latency / total_tasks, 4) if total_tasks > 0 else 0.0,
            total_decisions=n_decisions,
            total_feedback_events=len(feedbacks),
            by_model_pair=formatted_pairs,
        )
