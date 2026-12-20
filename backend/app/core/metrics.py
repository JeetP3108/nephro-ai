"""Low-cardinality Prometheus metrics. Labels never include UUIDs, PII, or image bytes."""

from __future__ import annotations

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

REGISTRY = CollectorRegistry()

HTTP_REQUESTS = Counter(
    "nephroai_http_requests_total",
    "HTTP requests labeled by method, normalized route template, and status.",
    ("method", "route", "status"),
    registry=REGISTRY,
)
HTTP_REQUEST_DURATION = Histogram(
    "nephroai_http_request_duration_seconds",
    "HTTP request latency labeled by method and normalized route template.",
    ("method", "route"),
    registry=REGISTRY,
)
INFERENCE_DURATION = Histogram(
    "nephroai_inference_duration_seconds",
    "Model adapter inference latency in seconds.",
    ("adapter_mode",),
    registry=REGISTRY,
)
PREDICTIONS = Counter(
    "nephroai_predictions_total",
    "Successful research predictions labeled by class, adapter mode, and review flag.",
    ("predicted_label", "adapter_mode", "requires_review"),
    registry=REGISTRY,
)
UPLOAD_REJECTIONS = Counter(
    "nephroai_upload_rejections_total",
    "Upload validation rejections labeled by reason code.",
    ("reason",),
    registry=REGISTRY,
)
FEEDBACK = Counter(
    "nephroai_feedback_total",
    "Researcher feedback submissions.",
    registry=REGISTRY,
)
ADAPTER_READY = Gauge(
    "nephroai_adapter_ready",
    "1 when the loaded model adapter reports ready, otherwise 0.",
    registry=REGISTRY,
)

UNMATCHED_ROUTE = "unmatched"
METRICS_CONTENT_TYPE = CONTENT_TYPE_LATEST


def observe_http_request(
    *,
    method: str,
    route: str,
    status: int,
    duration_seconds: float,
) -> None:
    HTTP_REQUESTS.labels(method=method, route=route, status=str(status)).inc()
    HTTP_REQUEST_DURATION.labels(method=method, route=route).observe(duration_seconds)


def observe_inference(*, adapter_mode: str, duration_seconds: float) -> None:
    INFERENCE_DURATION.labels(adapter_mode=_safe_mode(adapter_mode)).observe(duration_seconds)


def observe_prediction(
    *,
    predicted_label: str,
    adapter_mode: str,
    requires_review: bool,
) -> None:
    PREDICTIONS.labels(
        predicted_label=_safe_label(predicted_label),
        adapter_mode=_safe_mode(adapter_mode),
        requires_review="true" if requires_review else "false",
    ).inc()


def observe_upload_rejection(reason: str) -> None:
    UPLOAD_REJECTIONS.labels(reason=_safe_reason(reason)).inc()


def observe_feedback() -> None:
    FEEDBACK.inc()


def set_adapter_ready(ready: bool) -> None:
    ADAPTER_READY.set(1 if ready else 0)


def render_metrics() -> bytes:
    return generate_latest(REGISTRY)


def _safe_mode(value: str) -> str:
    normalized = value.strip().lower()
    if normalized in {"demo", "model"}:
        return normalized
    return "unknown"


def _safe_label(value: str) -> str:
    normalized = value.strip()
    if normalized in {"Normal", "Tumor"}:
        return normalized
    return "other"


def _safe_reason(value: str) -> str:
    allowed = {
        "empty_file",
        "file_too_large",
        "not_an_image",
        "corrupted_image",
        "unsupported_format",
        "dimensions_too_small",
        "dimensions_too_large",
        "decompression_bomb",
        "magic_mismatch",
    }
    if value in allowed:
        return value
    return "other"
