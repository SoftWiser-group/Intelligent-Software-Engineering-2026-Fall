"""Lightweight synchronous & SSE-streaming Python SDK for acr_service."""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from typing import Any

import httpx


class ACRClient:
    """Lightweight HTTP client for the Regret-Gated Cascade Code Repair & Routing Service.

    Example:
        >>> with ACRClient("http://127.0.0.1:8000") as client:
        ...     print(client.health())
        ...     decision = client.decide(round_idx=2, latest_state={...})
    """

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        api_key: str | None = None,
        timeout: float = 120.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        headers: dict[str, str] = {"Accept": "application/json"}
        if api_key:
            headers["X-API-Key"] = api_key
        self._client = httpx.Client(
            base_url=self.base_url,
            headers=headers,
            timeout=timeout,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "ACRClient":
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def _request(self, method: str, path: str, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
        resp = self._client.request(method, path, json=json_body)
        resp.raise_for_status()
        return resp.json()

    def health(self) -> dict[str, Any]:
        """GET /health"""
        return self._request("GET", "/health")

    def artifacts(self) -> dict[str, Any]:
        """GET /v1/artifacts"""
        return self._request("GET", "/v1/artifacts")

    def metrics(self) -> dict[str, Any]:
        """GET /v1/metrics/summary"""
        return self._request("GET", "/v1/metrics/summary")

    def decide(
        self,
        round_idx: int,
        history: list[dict[str, Any]] | None = None,
        latest_state: dict[str, Any] | None = None,
        task_id: str | None = None,
        escalated_to_strong: bool = False,
        weak_model: str | None = None,
        strong_model: str | None = None,
        preset: str = "balanced",
        custom_policy: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """POST /v1/route/decide — zero-sandbox millisecond routing decision."""
        payload: dict[str, Any] = {
            "round_idx": round_idx,
            "escalated_to_strong": escalated_to_strong,
            "preset": preset,
        }
        if task_id is not None:
            payload["task_id"] = task_id
        if history is not None:
            payload["history"] = history
        if latest_state is not None:
            payload["latest_state"] = latest_state
        if weak_model is not None:
            payload["weak_model"] = weak_model
        if strong_model is not None:
            payload["strong_model"] = strong_model
        if custom_policy is not None:
            payload["custom_policy"] = custom_policy
        return self._request("POST", "/v1/route/decide", json_body=payload)

    def feedback(
        self,
        task_id: str,
        round_idx: int,
        action_taken: str,
        passed: bool,
        decision_id: str | None = None,
        weak_model: str | None = None,
        strong_model: str | None = None,
        preset: str = "balanced",
        weak_failed_strong_passed: bool | None = None,
        regret_prob: float | None = None,
        feature_vector: dict[str, float] | None = None,
        cost_usd: float = 0.0,
        estimated_full_strong_usd: float | None = None,
        latency_sec: float = 0.0,
        weak_calls: int = 0,
        strong_calls: int = 0,
        early_stopped: bool = False,
        online_calibration: bool | None = None,
        lambda_fp: float | None = None,
        is_task_final: bool = True,
    ) -> dict[str, Any]:
        """POST /v1/route/feedback — record execution outcome and update OnlineRollingCalibration."""
        payload: dict[str, Any] = {
            "task_id": task_id,
            "round_idx": round_idx,
            "action_taken": action_taken,
            "passed": passed,
            "preset": preset,
            "cost_usd": cost_usd,
            "latency_sec": latency_sec,
            "weak_calls": weak_calls,
            "strong_calls": strong_calls,
            "early_stopped": early_stopped,
            "is_task_final": is_task_final,
        }
        optional_fields = {
            "decision_id": decision_id,
            "weak_model": weak_model,
            "strong_model": strong_model,
            "weak_failed_strong_passed": weak_failed_strong_passed,
            "regret_prob": regret_prob,
            "feature_vector": feature_vector,
            "estimated_full_strong_usd": estimated_full_strong_usd,
            "online_calibration": online_calibration,
            "lambda_fp": lambda_fp,
        }
        for k, v in optional_fields.items():
            if v is not None:
                payload[k] = v
        return self._request("POST", "/v1/route/feedback", json_body=payload)

    def repair(
        self,
        task_prompt: str,
        test_code: str,
        initial_code: str | None = None,
        task_id: str | None = None,
        entry_point: str = "task_func",
        test_framework: str = "auto",
        weak_model: str | None = None,
        strong_model: str | None = None,
        preset: str = "balanced",
        custom_policy: dict[str, Any] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        eval_timeout_sec: float = 20.0,
    ) -> dict[str, Any]:
        """POST /v1/repair (synchronous managed repair)."""
        payload = self._build_repair_payload(
            task_prompt=task_prompt,
            test_code=test_code,
            initial_code=initial_code,
            task_id=task_id,
            entry_point=entry_point,
            test_framework=test_framework,
            weak_model=weak_model,
            strong_model=strong_model,
            preset=preset,
            custom_policy=custom_policy,
            stream=False,
            temperature=temperature,
            max_tokens=max_tokens,
            eval_timeout_sec=eval_timeout_sec,
        )
        return self._request("POST", "/v1/repair", json_body=payload)

    def repair_stream(
        self,
        task_prompt: str,
        test_code: str,
        initial_code: str | None = None,
        task_id: str | None = None,
        entry_point: str = "task_func",
        test_framework: str = "auto",
        weak_model: str | None = None,
        strong_model: str | None = None,
        preset: str = "balanced",
        custom_policy: dict[str, Any] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        eval_timeout_sec: float = 20.0,
    ) -> Iterator[tuple[str, dict[str, Any]]]:
        """POST /v1/repair with `stream=true`, yielding `(event_name, payload_dict)` pairs."""
        payload = self._build_repair_payload(
            task_prompt=task_prompt,
            test_code=test_code,
            initial_code=initial_code,
            task_id=task_id,
            entry_point=entry_point,
            test_framework=test_framework,
            weak_model=weak_model,
            strong_model=strong_model,
            preset=preset,
            custom_policy=custom_policy,
            stream=True,
            temperature=temperature,
            max_tokens=max_tokens,
            eval_timeout_sec=eval_timeout_sec,
        )
        with self._client.stream("POST", "/v1/repair", json=payload) as resp:
            resp.raise_for_status()
            event_name = "message"
            data_lines: list[str] = []
            for raw_line in resp.iter_lines():
                line = raw_line.strip()
                if not line:
                    if data_lines:
                        raw_data = "\n".join(data_lines)
                        yield event_name, json.loads(raw_data)
                        event_name = "message"
                        data_lines = []
                    continue
                if line.startswith("event:"):
                    event_name = line.split(":", 1)[1].strip()
                elif line.startswith("data:"):
                    data_lines.append(line.split(":", 1)[1].strip())
            if data_lines:
                yield event_name, json.loads("\n".join(data_lines))

    def submit_repair_job(
        self,
        task_prompt: str,
        test_code: str,
        initial_code: str | None = None,
        task_id: str | None = None,
        preset: str = "balanced",
        custom_policy: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """POST /v1/repair/jobs — submit an async repair job."""
        payload = self._build_repair_payload(
            task_prompt=task_prompt,
            test_code=test_code,
            initial_code=initial_code,
            task_id=task_id,
            preset=preset,
            custom_policy=custom_policy,
            stream=False,
            **kwargs,
        )
        return self._request("POST", "/v1/repair/jobs", json_body=payload)

    def get_repair_job(self, job_id: str) -> dict[str, Any]:
        """GET /v1/repair/jobs/{job_id}"""
        return self._request("GET", f"/v1/repair/jobs/{job_id}")

    def wait_for_job(
        self,
        job_id: str,
        poll_interval_sec: float = 0.5,
        timeout_sec: float = 180.0,
    ) -> dict[str, Any]:
        """Poll `GET /v1/repair/jobs/{job_id}` until completed or failed."""
        deadline = time.monotonic() + timeout_sec
        while True:
            job = self.get_repair_job(job_id)
            if job.get("status") in {"completed", "failed"}:
                return job
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Repair job '{job_id}' did not finish within {timeout_sec}s.")
            time.sleep(poll_interval_sec)

    def calibrate(
        self,
        weak_model: str,
        strong_model: str,
        tasks: list[dict[str, Any]] | None = None,
        steps: list[dict[str, Any]] | None = None,
        use_ledger_data: bool = False,
        utility_multiplier_k: float = 2.0,
        utility_fix_val_usd: float | None = None,
        probe_rounds: int = 1,
        max_rounds: int = 4,
    ) -> dict[str, Any]:
        """POST /v1/calibrate — run 5-fold OOF calibration and hot-reload artifact."""
        payload: dict[str, Any] = {
            "weak_model": weak_model,
            "strong_model": strong_model,
            "use_ledger_data": use_ledger_data,
            "utility_multiplier_k": utility_multiplier_k,
            "probe_rounds": probe_rounds,
            "max_rounds": max_rounds,
            "tasks": tasks or [],
            "steps": steps or [],
        }
        if utility_fix_val_usd is not None:
            payload["utility_fix_val_usd"] = utility_fix_val_usd
        return self._request("POST", "/v1/calibrate", json_body=payload)

    @staticmethod
    def _build_repair_payload(
        task_prompt: str,
        test_code: str,
        initial_code: str | None = None,
        task_id: str | None = None,
        entry_point: str = "task_func",
        test_framework: str = "auto",
        weak_model: str | None = None,
        strong_model: str | None = None,
        preset: str = "balanced",
        custom_policy: dict[str, Any] | None = None,
        stream: bool = False,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        eval_timeout_sec: float = 20.0,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "task_prompt": task_prompt,
            "test_code": test_code,
            "entry_point": entry_point,
            "test_framework": test_framework,
            "preset": preset,
            "stream": stream,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "eval_timeout_sec": eval_timeout_sec,
        }
        if initial_code is not None:
            payload["initial_code"] = initial_code
        if task_id is not None:
            payload["task_id"] = task_id
        if weak_model is not None:
            payload["weak_model"] = weak_model
        if strong_model is not None:
            payload["strong_model"] = strong_model
        if custom_policy is not None:
            payload["custom_policy"] = custom_policy
        return payload
