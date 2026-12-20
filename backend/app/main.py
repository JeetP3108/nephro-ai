"""NephroAI FastAPI application entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.health import router as health_router
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.core.middleware import RequestIdMiddleware
from app.db.seed import seed_model_version
from app.db.session import configure_session, get_session_factory, init_db
from app.ml.model_loader import ModelRegistryLoader

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    settings = get_settings()
    configure_session(settings)
    init_db()
    loader = ModelRegistryLoader(settings)
    adapter = loader.load()
    app.state.model_loader = loader
    session = get_session_factory()()
    try:
        seed_model_version(session, adapter)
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
    application.add_middleware(RequestIdMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    application.include_router(health_router)
    application.include_router(api_router)
    return application


app = create_app()
