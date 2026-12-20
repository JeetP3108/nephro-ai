"""HTTP middleware for correlation IDs, metrics, and security controls."""

from __future__ import annotations

import re
import time
import uuid
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp

from app.core.audit import AUTH_REJECTED, record_audit_event
from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.metrics import UNMATCHED_ROUTE, observe_http_request
from app.core.rate_limit import get_rate_limiter
from app.core.security import api_keys_match

REQUEST_ID_HEADER = "X-Request-ID"
API_KEY_HEADER = "X-API-Key"
WRITE_PATHS = {
    ("POST", "/api/v1/predict"),
    ("POST", "/api/v1/feedback"),
    ("POST", "/api/v1/evaluations"),
}

logger = get_logger(__name__)
_UUID_SEGMENT = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Accept or generate X-Request-ID and echo it on the response."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        incoming = request.headers.get(REQUEST_ID_HEADER, "").strip()
        request_id = incoming or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = request_id
        return response


class MetricsMiddleware(BaseHTTPMiddleware):
    """Record low-cardinality HTTP counters and latency histograms."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        settings = get_settings()
        if not settings.metrics_enabled:
            return await call_next(request)

        started = time.perf_counter()
        response = await call_next(request)
        observe_http_request(
            method=request.method,
            route=_route_template(request),
            status=response.status_code,
            duration_seconds=time.perf_counter() - started,
        )
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach browser security headers to every response."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """In-memory sliding-window limiter for prediction and write endpoints."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        settings = get_settings()
        if not settings.rate_limit_enabled or not _is_protected_write(request):
            return await call_next(request)

        limiter = get_rate_limiter(settings.rate_limit_per_minute)
        allowed, retry_after = limiter.check(_client_key(request))
        if allowed:
            return await call_next(request)

        request_id = getattr(request.state, "request_id", "")
        logger.info(
            "rate_limit_exceeded",
            extra={"request_id": request_id, "path": request.url.path},
        )
        return JSONResponse(
            status_code=429,
            content={
                "detail": {
                    "message": "Rate limit exceeded. Retry later.",
                    "code": "rate_limited",
                }
            },
            headers={"Retry-After": str(retry_after)},
        )


class ApiKeyMiddleware(BaseHTTPMiddleware):
    """Optional constant-time X-API-Key guard for prediction and write endpoints."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        settings = get_settings()
        if not settings.api_key_guard_enabled or not _is_protected_write(request):
            return await call_next(request)

        provided = request.headers.get(API_KEY_HEADER, "")
        if api_keys_match(provided, settings.resolved_api_key):
            return await call_next(request)

        request_id = getattr(request.state, "request_id", "")
        logger.info(
            "auth_rejected",
            extra={"request_id": request_id, "path": request.url.path},
        )
        record_audit_event(
            event_type=AUTH_REJECTED,
            resource_type="auth",
            request_id=request_id,
            details={"path": request.url.path, "reason": "invalid_api_key"},
        )
        return JSONResponse(
            status_code=401,
            content={
                "detail": {
                    "message": "A valid X-API-Key header is required.",
                    "code": "invalid_api_key",
                }
            },
        )


def _is_protected_write(request: Request) -> bool:
    return (request.method.upper(), request.url.path) in WRITE_PATHS


def _client_key(request: Request) -> str:
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def _route_template(request: Request) -> str:
    if request.scope.get("route") is None:
        return UNMATCHED_ROUTE
    return _normalize_path(request.url.path)


def _normalize_path(path: str) -> str:
    parts = ["{id}" if _UUID_SEGMENT.match(part) else part for part in path.split("/")]
    normalized = "/".join(parts)
    return normalized or "/"
