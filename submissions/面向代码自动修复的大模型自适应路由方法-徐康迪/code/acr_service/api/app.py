"""FastAPI application entrypoint, lifecycle management, optional API-key auth, and error handling."""

from __future__ import annotations

import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from acr_service import __version__
from acr_service.api.routes import ops, repair, route
from acr_service.core.orchestrator import RepairOrchestrator
from acr_service.core.providers import BaseLLMProvider, ModelRegistry, OpenAIProvider
from acr_service.core.router import RegretGatedCascadeRouter
from acr_service.core.sandbox import SandboxBackend, SubprocessSandboxBackend
from acr_service.storage.ledger import SQLiteLedger

_AUTH_EXEMPT_PATHS = {"/health", "/docs", "/redoc", "/openapi.json"}


@dataclass
class ServiceContainer:
    model_registry: ModelRegistry
    router: RegretGatedCascadeRouter
    provider: BaseLLMProvider
    sandbox: SandboxBackend
    orchestrator: RepairOrchestrator
    ledger: SQLiteLedger
    job_executor: ThreadPoolExecutor
    api_key: str | None = None


def create_app(
    artifacts_dir: Path | None = None,
    presets_path: Path | None = None,
    models_config_path: Path | None = None,
    db_path: Path | str | None = None,
    provider: BaseLLMProvider | None = None,
    sandbox: SandboxBackend | None = None,
    api_key: str | None = None,
    cold_start_safe_tasks: int | None = None,
    max_job_workers: int = 4,
) -> FastAPI:
    """Build and configure the `acr_service` FastAPI application."""
    resolved_api_key = (
        api_key if api_key is not None else os.getenv("ACR_API_KEY", "").strip()
    ) or None

    model_registry = ModelRegistry(config_path=models_config_path)
    cascade_router = RegretGatedCascadeRouter(
        artifacts_dir=artifacts_dir,
        presets_path=presets_path,
        model_registry=model_registry,
        cold_start_safe_tasks=cold_start_safe_tasks,
    )
    llm_provider = provider or OpenAIProvider(registry=model_registry)
    exec_sandbox = sandbox or SubprocessSandboxBackend()
    orchestrator = RepairOrchestrator(
        router=cascade_router,
        provider=llm_provider,
        sandbox=exec_sandbox,
        model_registry=model_registry,
    )
    ledger = SQLiteLedger(db_path=db_path)
    job_executor = ThreadPoolExecutor(max_workers=max(1, max_job_workers), thread_name_prefix="acr-job")

    container = ServiceContainer(
        model_registry=model_registry,
        router=cascade_router,
        provider=llm_provider,
        sandbox=exec_sandbox,
        orchestrator=orchestrator,
        ledger=ledger,
        job_executor=job_executor,
        api_key=resolved_api_key,
    )

    @asynccontextmanager
    async def lifespan(fastapi_app: FastAPI):
        # Restore persisted OnlineRollingCalibration state from SQLite on startup
        for pair_id, obs_cnt, st_dict in container.ledger.load_all_online_states():
            container.router.restore_online_state(pair_id, obs_cnt, st_dict)
        yield
        container.job_executor.shutdown(wait=False)

    app = FastAPI(
        title="ACR Service — Regret-Gated Cascade Code Repair & Routing API",
        description=(
            "Production FastAPI service exposing Weak-Start Regret-Gated Cascade (L2-LR + "
            "OnlineRollingCalibration + Clean-Handoff Rollback) for adaptive multi-round code repair "
            "and zero-sandbox routing decisions."
        ),
        version=__version__,
        lifespan=lifespan,
    )
    app.state.container = container

    @app.middleware("http")
    async def optional_api_key_middleware(request: Request, call_next):
        required_key = request.app.state.container.api_key
        if required_key and request.url.path not in _AUTH_EXEMPT_PATHS:
            provided = request.headers.get("x-api-key", "").strip()
            if not provided:
                auth_hdr = request.headers.get("authorization", "").strip()
                if auth_hdr.lower().startswith("bearer "):
                    provided = auth_hdr[7:].strip()
            if not provided or not secrets.compare_digest(provided, required_key):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Invalid or missing API key."},
                )
        return await call_next(request)

    @app.exception_handler(ValueError)
    async def value_error_handler(_request: Request, exc: ValueError):
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={"detail": f"Internal server error: {type(exc).__name__}: {exc}"},
        )

    app.include_router(ops.router)
    app.include_router(route.router)
    app.include_router(repair.router)
    return app


# Default ASGI app for `uvicorn acr_service.api.app:app`
app = create_app()
