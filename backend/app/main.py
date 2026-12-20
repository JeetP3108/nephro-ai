"""NephroAI FastAPI application entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.metrics import router as metrics_router
from app.api.v1.health import router as health_router
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.core.metrics import set_adapter_ready
from app.core.middleware import (
    ApiKeyMiddleware,
    MetricsMiddleware,
    RateLimitMiddleware,
    RequestIdMiddleware,
    SecurityHeadersMiddleware,
)
from app.core.visitor_session import VisitorSessionMiddleware
from app.db.migrate import upgrade_database
from app.db.seed import seed_model_version, seed_showcase_runs
from app.db.session import configure_session, get_session_factory, init_db
from app.ml.model_loader import ModelRegistryLoader
from app.web.spa import SpaFallbackMiddleware, resolve_frontend_dist

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    settings = get_settings()
    _export_mlflow_env(settings)
    if settings.nephroai_run_migrations:
        upgrade_database(settings)
    configure_session(settings)
    init_db()
    loader = ModelRegistryLoader(settings)
    adapter = loader.load()
    app.state.model_loader = loader
    set_adapter_ready(adapter.is_ready())
    session = get_session_factory()()
    try:
        model = seed_model_version(session, adapter)
        if settings.session_scoping_enabled:
            seed_showcase_runs(session, model)
    finally:
        session.close()
    logger.info(
        "application_started",
        extra={
            "adapter": adapter.name,
            "mode": adapter.mode,
            "research_only": adapter.research_only,
        },
    )
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        description=(
            "Research-only medical AI exploration API. "
            "Demo outputs are labeled and are not clinical findings."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )
    if settings.nephroai_serve_frontend:
        application.add_middleware(SpaFallbackMiddleware, dist=resolve_frontend_dist(settings))
    application.add_middleware(VisitorSessionMiddleware)
    application.add_middleware(ApiKeyMiddleware)
    application.add_middleware(RateLimitMiddleware)
    application.add_middleware(MetricsMiddleware)
    application.add_middleware(RequestIdMiddleware)
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Accept", "Content-Type", "X-Request-ID", "X-API-Key"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )
    application.include_router(health_router)
    # Same-origin React clients call these aliases so `/health` can stay a UI route.
    application.include_router(health_router, prefix="/api/v1")
    application.include_router(metrics_router)
    application.include_router(api_router)
    return application


def _export_mlflow_env(settings: object) -> None:
    """Copy non-secret MLflow settings into the process environment when unset."""

    import os

    tracking_uri = getattr(settings, "mlflow_tracking_uri", "") or ""
    experiment = getattr(settings, "mlflow_experiment_name", "") or ""
    registered = getattr(settings, "mlflow_registered_model_name", "") or ""
    if tracking_uri and not os.environ.get("MLFLOW_TRACKING_URI"):
        os.environ["MLFLOW_TRACKING_URI"] = tracking_uri
    if experiment:
        os.environ.setdefault("MLFLOW_EXPERIMENT_NAME", experiment)
    if registered:
        os.environ.setdefault("MLFLOW_REGISTERED_MODEL_NAME", registered)


app = create_app()
