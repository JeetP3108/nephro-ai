"""Typed API errors for the Streamlit client."""

from __future__ import annotations

from typing import Any


class ApiError(Exception):
    """Raised when FastAPI is unreachable or returns an error payload."""

    def __init__(
        self,
        message: str,
        *,
        status: int = 0,
        code: str | None = None,
        request_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.request_id = request_id


def parse_api_error_detail(payload: Any) -> tuple[str, str | None]:
    """Extract a human-readable message from a FastAPI error body."""

    if payload is None:
        return "The API returned an empty error response.", None
    if isinstance(payload, str) and payload.strip():
        return payload, None
    if not isinstance(payload, dict):
        return "The API returned an unexpected error payload.", None

    detail = payload.get("detail", payload)
    if isinstance(detail, str) and detail.strip():
        return detail, payload.get("code") if isinstance(payload.get("code"), str) else None
    if isinstance(detail, dict):
        message = detail.get("message")
        code = detail.get("code")
        if isinstance(message, str) and message.strip():
            return message, code if isinstance(code, str) else None
    if isinstance(detail, list) and detail:
        first = detail[0]
        if isinstance(first, dict) and isinstance(first.get("msg"), str):
            return first["msg"], None
        return "The API rejected the request.", None
    return "The API returned an error.", None
