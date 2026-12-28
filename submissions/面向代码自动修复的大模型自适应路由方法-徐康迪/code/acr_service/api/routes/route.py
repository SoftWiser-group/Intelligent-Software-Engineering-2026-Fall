"""Zero-sandbox pure routing decision and causal feedback routes."""

from __future__ import annotations

from fastapi import APIRouter, Request

from acr_service.core.schemas import (
    RouteDecideRequest,
    RouteDecideResponse,
    RouteFeedbackRequest,
    RouteFeedbackResponse,
)

router = APIRouter(tags=["routing"])


@router.post("/v1/route/decide", response_model=RouteDecideResponse)
async def route_decide(payload: RouteDecideRequest, request: Request) -> RouteDecideResponse:
    """Zero-sandbox millisecond routing decision based on CI diagnostics and progress history."""
    container = request.app.state.container
    decision = container.router.decide(payload)
    container.ledger.record_decision(decision, preset=payload.preset.value)
    return decision


@router.post("/v1/route/feedback", response_model=RouteFeedbackResponse)
async def route_feedback(payload: RouteFeedbackRequest, request: Request) -> RouteFeedbackResponse:
    """Ingest actual execution outcome and cost; triggers OnlineRollingCalibration when active."""
    container = request.app.state.container

    # Backfill feature_vector / regret_prob from prior decision_id if caller omitted them
    enriched = payload
    if payload.decision_id and (payload.feature_vector is None or payload.regret_prob is None):
        stored_fv, stored_prob = container.ledger.get_decision_features(payload.decision_id)
        enriched = payload.model_copy(
            update={
                "feature_vector": payload.feature_vector if payload.feature_vector is not None else stored_fv,
                "regret_prob": payload.regret_prob if payload.regret_prob is not None else stored_prob,
            }
        )

    fb_resp, cal_state = container.router.record_feedback(enriched)
    container.ledger.record_feedback(
        enriched,
        model_pair=fb_resp.model_pair,
        resolved_features=enriched.feature_vector,
        resolved_prob=enriched.regret_prob,
    )
    container.ledger.save_online_state(
        model_pair=fb_resp.model_pair,
        observed_tasks=fb_resp.observed_tasks_for_pair,
        state_dict=cal_state,
    )
    return fb_resp
