"""Anonymous visit sessions for the hosted research demo."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.core.config import get_settings

SESSION_COOKIE = "nephroai_session"


def parse_session_id(raw: str | None) -> str | None:
    if not raw:
        return None
    try:
        return str(uuid.UUID(raw))
    except ValueError:
        return None


def current_session_id(request: Request) -> str | None:
    """Return the active visit id when hosted session scoping is enabled."""

    if not get_settings().nephroai_session_scoping:
        return None
    session_id = getattr(request.state, "visitor_session_id", None)
    return session_id if isinstance(session_id, str) else None


def _cookie_secure(request: Request) -> bool:
    forwarded = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    return request.url.scheme == "https" or forwarded == "https"


class VisitorSessionMiddleware(BaseHTTPMiddleware):
    """Issue a per-browser visit cookie and attach it to request state."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        settings = get_settings()
        if not settings.nephroai_session_scoping:
            return await call_next(request)

        incoming = parse_session_id(request.cookies.get(SESSION_COOKIE))
        session_id = incoming or str(uuid.uuid4())
        request.state.visitor_session_id = session_id
        response = await call_next(request)
        if incoming != session_id:
            response.set_cookie(
                SESSION_COOKIE,
                session_id,
                httponly=True,
                samesite="lax",
                secure=_cookie_secure(request),
                path="/",
            )
        return response
