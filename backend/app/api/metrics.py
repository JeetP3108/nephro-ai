"""Prometheus metrics exposition."""

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import Response

from app.core.config import get_settings
from app.core.metrics import METRICS_CONTENT_TYPE, render_metrics

router = APIRouter(tags=["metrics"])


@router.get("/metrics")
def metrics() -> Response:
    settings = get_settings()
    if not settings.metrics_enabled:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Metrics are disabled.")
    return Response(content=render_metrics(), media_type=METRICS_CONTENT_TYPE)
