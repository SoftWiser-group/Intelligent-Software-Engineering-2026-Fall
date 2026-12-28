"""Operational, calibration, artifact registry, metrics, and health endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from acr_service import __version__
from acr_service.core.schemas import (
    ArtifactListResponse,
    CalibrateRequest,
    CalibrateResponse,
    HealthResponse,
    MetricsSummaryResponse,
)

router = APIRouter(tags=["operations"])


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request) -> HealthResponse:
    """Service liveness & readiness health check."""
    container = request.app.state.container
    artifacts = container.router.list_artifacts()
    return HealthResponse(
        status="ok",
        service="acr_service",
        version=__version__,
        loaded_artifacts=len(artifacts),
        default_model_pair=container.router.default_model_pair,
    )


@router.get("/v1/artifacts", response_model=ArtifactListResponse)
async def list_artifacts(request: Request) -> ArtifactListResponse:
    """List loaded per-(weak_model, strong_model) router artifacts and calibration metadata."""
    container = request.app.state.container
    return ArtifactListResponse(
        default_model_pair=container.router.default_model_pair,
        artifacts=container.router.list_artifacts(),
    )


@router.post("/v1/calibrate", response_model=CalibrateResponse)
async def calibrate_router(payload: CalibrateRequest, request: Request) -> CalibrateResponse:
    """Run 5-fold task-level OOF calibration, persist new artifact JSON, and hot-reload."""
    container = request.app.state.container
    req = payload

    if req.use_ledger_data and not req.steps:
        _, _, pair_id = container.router.resolve_pair(req.weak_model, req.strong_model)
        ledger_steps = container.ledger.load_ledger_calibration_steps(pair_id)
        if not ledger_steps:
            raise HTTPException(
                status_code=400,
                detail=f"No labeled feedback steps found in ledger for model_pair '{pair_id}'.",
            )
        req = req.model_copy(update={"steps": ledger_steps})

    try:
        return container.router.calibrate_and_reload(req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/v1/metrics/summary", response_model=MetricsSummaryResponse)
async def metrics_summary(request: Request) -> MetricsSummaryResponse:
    """Aggregate pass rate, total USD cost, estimated Full-Strong savings, routing rate, and latency."""
    container = request.app.state.container
    return container.ledger.get_metrics_summary()
