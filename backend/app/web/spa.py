"""Serve the built React SPA alongside FastAPI on a single port."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, Response
from starlette.types import ASGIApp

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_DIST = _REPO_ROOT / "frontend" / "dist"
_API_PREFIXES = ("/api/",)
_API_EXACT_PATHS = {
    "/metrics",
    "/openapi.json",
    "/docs/oauth2-redirect",
}
_HTML_OVERRIDABLE_PATHS = {"/docs", "/redoc"}
_SAFE_METHODS = {"GET", "HEAD"}


def resolve_frontend_dist(settings: Settings | None = None) -> Path | None:
    """Return the built SPA directory when hosted demo serving is enabled."""

    settings = settings or get_settings()
    if not settings.nephroai_serve_frontend:
        return None
    configured = settings.nephroai_frontend_dist.strip()
    dist = Path(configured).expanduser() if configured else _DEFAULT_DIST
    index = dist / "index.html"
    if not index.is_file():
        logger.warning(
            "frontend_dist_missing",
            extra={"frontend_dist": str(dist)},
        )
        return None
    return dist.resolve()


def wants_html(request: Request) -> bool:
    """True when a browser navigation asked for HTML."""

    accept = request.headers.get("accept", "")
    return "text/html" in accept.lower()


def is_api_path(path: str, *, html_navigation: bool = False) -> bool:
    """Keep JSON probes, OpenAPI, metrics, and versioned API routes on FastAPI."""

    if path in _API_EXACT_PATHS:
        return True
    if path in _HTML_OVERRIDABLE_PATHS:
        return not html_navigation
    return any(path == prefix.rstrip("/") or path.startswith(prefix) for prefix in _API_PREFIXES)


def safe_static_file(dist: Path, url_path: str) -> Path | None:
    """Resolve a URL path to a file inside the SPA dist directory."""

    relative = url_path.lstrip("/")
    if not relative or relative.endswith("/"):
        return None
    candidate = (dist / relative).resolve()
    try:
        candidate.relative_to(dist)
    except ValueError:
        return None
    if candidate.is_file():
        return candidate
    return None


class SpaFallbackMiddleware(BaseHTTPMiddleware):
    """Serve SPA assets and HTML navigations without hiding FastAPI JSON routes."""

    def __init__(self, app: ASGIApp, dist: Path | None = None) -> None:
        super().__init__(app)
        self._dist = dist

    def _resolve_dist(self) -> Path | None:
        if self._dist is not None and (self._dist / "index.html").is_file():
            return self._dist
        resolved = resolve_frontend_dist()
        if resolved is not None:
            self._dist = resolved
        return resolved

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if request.method not in _SAFE_METHODS:
            return await call_next(request)

        dist = self._resolve_dist()
        if dist is None:
            return await call_next(request)

        path = request.url.path
        html_navigation = wants_html(request)
        if is_api_path(path, html_navigation=html_navigation):
            return await call_next(request)

        static_file = safe_static_file(dist, path)
        if static_file is not None:
            return FileResponse(static_file)

        # Host probes and plain GET / may omit Accept: text/html.
        if html_navigation or path in {"/", ""}:
            return FileResponse(dist / "index.html", media_type="text/html")

        return await call_next(request)
