"""Managed end-to-end repair routes (`POST /v1/repair`, `POST/GET /v1/repair/jobs`)."""

from __future__ import annotations

import asyncio
import json
import queue
import threading
import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from acr_service.core.schemas import (
    JobStatus,
    RepairJobCreateResponse,
    RepairJobStatusResponse,
    RepairRequest,
    RepairResponse,
)

router = APIRouter(tags=["repair"])


def _execute_and_record(container: Any, req: RepairRequest, on_event=None) -> RepairResponse:
    resp = container.orchestrator.run_repair(req, on_event=on_event)
    container.ledger.record_repair_run(resp)
    # Track observed task count for cold-start safety window on this model pair
    with container.router._lock:
        cnt = container.router._observed_tasks.get(resp.model_pair, 0) + 1
        container.router._observed_tasks[resp.model_pair] = cnt
    container.ledger.save_online_state(resp.model_pair, cnt, None)
    return resp


@router.post("/v1/repair", response_model=RepairResponse)
async def repair_endpoint(payload: RepairRequest, request: Request):
    """End-to-end managed repair (supports synchronous JSON or SSE stream when `stream=true`)."""
    container = request.app.state.container

    if not payload.stream:
        return await asyncio.to_thread(_execute_and_record, container, payload)

    event_queue: queue.Queue[tuple[str, dict[str, Any]] | None] = queue.Queue()

    def _on_event(ev_type: str, data: dict[str, Any]) -> None:
        event_queue.put((ev_type, data))

    def _worker() -> None:
        try:
            _execute_and_record(container, payload, on_event=_on_event)
        except Exception as exc:  # noqa: BLE001
            event_queue.put(("error", {"detail": str(exc)}))
        finally:
            event_queue.put(None)

    threading.Thread(target=_worker, daemon=True).start()

    async def _sse_generator() -> AsyncIterator[str]:
        while True:
            item = await asyncio.to_thread(event_queue.get)
            if item is None:
                break
            ev_type, data = item
            yield f"event: {ev_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        _sse_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post(
    "/v1/repair/jobs",
    response_model=RepairJobCreateResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_repair_job(payload: RepairRequest, request: Request) -> RepairJobCreateResponse:
    """Submit an asynchronous managed repair job and return its `job_id`."""
    container = request.app.state.container
    job_id = f"job_{uuid.uuid4().hex[:12]}"
    task_id = payload.task_id or f"task_{uuid.uuid4().hex[:10]}"
    job_req = payload.model_copy(update={"task_id": task_id, "stream": False})

    created_at = container.ledger.create_job(job_id=job_id, task_id=task_id, request=job_req)

    def _run_job() -> None:
        container.ledger.update_job(job_id, JobStatus.running)
        try:
            resp = _execute_and_record(container, job_req)
            container.ledger.update_job(job_id, JobStatus.completed, result=resp)
        except Exception as exc:  # noqa: BLE001
            container.ledger.update_job(job_id, JobStatus.failed, error=str(exc))

    container.job_executor.submit(_run_job)
    return RepairJobCreateResponse(
        job_id=job_id,
        task_id=task_id,
        status=JobStatus.queued,
        created_at=created_at,
    )


@router.get("/v1/repair/jobs/{job_id}", response_model=RepairJobStatusResponse)
async def get_repair_job(job_id: str, request: Request) -> RepairJobStatusResponse:
    """Query status and final result of an async managed repair job."""
    container = request.app.state.container
    job = container.ledger.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Repair job '{job_id}' not found.")
    return job
