"""Typed httpx client for the NephroAI FastAPI service."""

from __future__ import annotations

import uuid
from typing import Any

import httpx

from nephroai_streamlit.config import get_api_base_url, get_settings
from nephroai_streamlit.errors import ApiError, parse_api_error_detail
from nephroai_streamlit.schemas import (
    EvaluationListResponse,
    FeedbackCreate,
    FeedbackResponse,
    HealthResponse,
    ModelVersionResponse,
    Page,
    PredictionListItem,
    PredictionResponse,
    ReadyResponse,
    SystemStatsResponse,
)


class NephroAIClient:
    """HTTP-only client. Never imports backend models or loads weights."""

    def __init__(
        self,
        base_url: str | None = None,
        *,
        timeout: float | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = (base_url or get_api_base_url()).rstrip("/")
        resolved_timeout = timeout if timeout is not None else get_settings().api_timeout_seconds
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=resolved_timeout,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> NephroAIClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def health(self) -> HealthResponse:
        return HealthResponse.model_validate(self._request("GET", "/health"))

    def ready(self) -> ReadyResponse:
        payload = self._request("GET", "/ready", accept_statuses={200, 503})
        return ReadyResponse.model_validate(payload)

    def list_models(self) -> list[ModelVersionResponse]:
        payload = self._request("GET", "/api/v1/models")
        if not isinstance(payload, list):
            raise ApiError("The API returned an unexpected models payload.")
        return [ModelVersionResponse.model_validate(item) for item in payload]

    def predict(
        self,
        image_bytes: bytes,
        *,
        filename: str,
        content_type: str,
        model_id: str | None = None,
        threshold: float = 0.5,
        include_gradcam: bool = False,
    ) -> PredictionResponse:
        files = {"file": (filename, image_bytes, content_type)}
        data: dict[str, str] = {
            "threshold": str(threshold),
            "include_gradcam": "true" if include_gradcam else "false",
        }
        if model_id:
            data["model_id"] = model_id
        payload = self._request("POST", "/api/v1/predict", files=files, data=data)
        return PredictionResponse.model_validate(payload)

    def list_predictions(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        model_id: str | None = None,
        review_status: str | None = None,
    ) -> Page[PredictionListItem]:
        payload = self._request(
            "GET",
            "/api/v1/predictions",
            params={
                "page": page,
                "page_size": page_size,
                "model_id": model_id,
                "review_status": review_status,
            },
        )
        return Page[PredictionListItem].model_validate(payload)

    def get_prediction(self, prediction_id: str) -> PredictionResponse:
        payload = self._request("GET", f"/api/v1/predictions/{prediction_id}")
        return PredictionResponse.model_validate(payload)

    def list_evaluation_runs(self) -> EvaluationListResponse:
        payload = self._request("GET", "/api/v1/evaluation")
        return EvaluationListResponse.model_validate(payload)

    def list_feedback(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        prediction_id: str | None = None,
    ) -> Page[FeedbackResponse]:
        payload = self._request(
            "GET",
            "/api/v1/feedback",
            params={"page": page, "page_size": page_size, "prediction_id": prediction_id},
        )
        return Page[FeedbackResponse].model_validate(payload)

    def create_feedback(self, payload: FeedbackCreate) -> FeedbackResponse:
        body = payload.model_dump(mode="json")
        response = self._request("POST", "/api/v1/feedback", json=body)
        return FeedbackResponse.model_validate(response)

    def system_stats(self) -> SystemStatsResponse:
        payload = self._request("GET", "/api/v1/system/stats")
        return SystemStatsResponse.model_validate(payload)

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        data: dict[str, str] | None = None,
        files: dict[str, tuple[str, bytes, str]] | None = None,
        accept_statuses: set[int] | None = None,
    ) -> Any:
        headers = {"X-Request-ID": str(uuid.uuid4())}
        api_key = get_settings().nephroai_api_key.strip()
        if api_key:
            headers["X-API-Key"] = api_key
        query = {key: value for key, value in (params or {}).items() if value is not None}
        try:
            response = self._client.request(
                method,
                path,
                params=query or None,
                json=json,
                data=data,
                files=files,
                headers=headers,
            )
        except httpx.RequestError as exc:
            raise ApiError("Unable to reach the NephroAI API.") from exc

        payload = _parse_json(response)
        allowed = accept_statuses or set()
        if response.is_success or response.status_code in allowed:
            return payload

        message, code = parse_api_error_detail(payload)
        raise ApiError(
            message,
            status=response.status_code,
            code=code,
            request_id=response.headers.get("X-Request-ID"),
        )


def _parse_json(response: httpx.Response) -> Any:
    if not response.content:
        return None
    try:
        return response.json()
    except ValueError as exc:
        raise ApiError(
            "The API returned a non-JSON response.",
            status=response.status_code,
            request_id=response.headers.get("X-Request-ID"),
        ) from exc
