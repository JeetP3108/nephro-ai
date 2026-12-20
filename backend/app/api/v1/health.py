"""Liveness and readiness endpoints."""

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.metrics import set_adapter_ready
from app.db.session import ping_database
from app.schemas.common import HealthResponse, ReadyResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(status="ok", service=settings.app_name)


@router.get("/ready", response_model=ReadyResponse)
def ready(request: Request) -> ReadyResponse | JSONResponse:
    database_ok = False
    adapter_ok = False
    adapter_mode = "unknown"
    research_only = True
    try:
        database_ok = ping_database()
    except Exception:
        database_ok = False

    loader = getattr(request.app.state, "model_loader", None)
    if loader is not None:
        adapter = loader.adapter
        adapter_ok = adapter.is_ready()
        adapter_mode = adapter.mode
        research_only = adapter.research_only
        set_adapter_ready(adapter_ok)

    payload = ReadyResponse(
        status="ready" if database_ok and adapter_ok else "not_ready",
        database=database_ok,
        model_adapter=adapter_ok,
        adapter_mode=adapter_mode,
        research_only=research_only,
    )
    if database_ok and adapter_ok:
        return payload
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content=payload.model_dump(),
    )
