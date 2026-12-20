"""Security headers, rate limiting, API key guard, upload hardening, and audit events."""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from app.core.audit import (
    AUTH_REJECTED,
    EVALUATION_CREATED,
    FEEDBACK_CREATED,
    PREDICTION_CREATED,
    UPLOAD_REJECTED,
)
from app.core.config import get_settings
from app.core.rate_limit import reset_rate_limiter
from app.core.security import UploadValidationError, api_keys_match, validate_image_bytes
from app.db.models import AuditEvent
from app.db.seed import DEMO_MODEL_ID
from app.db.session import get_session_factory
from fastapi.testclient import TestClient
from sqlalchemy import select

from tests.conftest import make_image_bytes


@pytest.fixture
def restore_security_settings() -> Iterator[None]:
    original = {
        "NEPHROAI_RATE_LIMIT_ENABLED": os.environ.get("NEPHROAI_RATE_LIMIT_ENABLED", "false"),
        "NEPHROAI_RATE_LIMIT_PER_MINUTE": os.environ.get("NEPHROAI_RATE_LIMIT_PER_MINUTE", "60"),
        "NEPHROAI_API_KEY": os.environ.get("NEPHROAI_API_KEY", ""),
        "MAX_IMAGE_PIXELS": os.environ.get("MAX_IMAGE_PIXELS", "16777216"),
    }
    yield
    for key, value in original.items():
        os.environ[key] = value
    get_settings.cache_clear()
    reset_rate_limiter()


def _audit_types() -> list[str]:
    session = get_session_factory()()
    try:
        return list(session.scalars(select(AuditEvent.event_type)).all())
    finally:
        session.close()


def test_security_headers_are_present(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "camera=()" in response.headers["Permissions-Policy"]


def test_api_key_guard_disabled_by_default(client: TestClient) -> None:
    response = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    assert response.status_code == 201


def test_api_key_guard_rejects_missing_and_invalid_keys(
    client: TestClient,
    restore_security_settings: None,
) -> None:
    os.environ["NEPHROAI_API_KEY"] = "research-demo-key"
    get_settings.cache_clear()

    missing = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    invalid = client.post(
        "/api/v1/feedback",
        headers={"X-API-Key": "wrong-key"},
        json={
            "prediction_id": "00000000-0000-4000-8000-000000000099",
            "category": "other_observation",
            "comment": "Should be rejected before persistence.",
        },
    )
    accepted = client.post(
        "/api/v1/predict",
        headers={"X-API-Key": "research-demo-key"},
        files={"file": ("scan.jpg", make_image_bytes(), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    health = client.get("/health")

    assert missing.status_code == 401
    assert missing.json()["detail"]["code"] == "invalid_api_key"
    assert invalid.status_code == 401
    assert accepted.status_code == 201
    assert health.status_code == 200
    assert AUTH_REJECTED in _audit_types()


def test_rate_limit_returns_429_with_retry_after(
    client: TestClient,
    restore_security_settings: None,
) -> None:
    os.environ["NEPHROAI_RATE_LIMIT_ENABLED"] = "true"
    os.environ["NEPHROAI_RATE_LIMIT_PER_MINUTE"] = "2"
    get_settings.cache_clear()
    reset_rate_limiter()

    payload = make_image_bytes()
    first = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", payload, "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    second = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", payload, "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    third = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", payload, "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    listing = client.get("/api/v1/predictions")

    assert first.status_code == 201
    assert second.status_code == 201
    assert third.status_code == 429
    assert third.headers["Retry-After"]
    assert third.json()["detail"]["code"] == "rate_limited"
    assert listing.status_code == 200


def test_decompression_bomb_and_oversized_uploads_are_rejected(
    client: TestClient,
    restore_security_settings: None,
) -> None:
    oversized = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", b"x" * 50001, "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    assert oversized.status_code == 400
    assert oversized.json()["detail"]["code"] == "file_too_large"

    os.environ["MAX_IMAGE_PIXELS"] = "1000"
    get_settings.cache_clear()
    bomb = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(size=(64, 64)), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    assert bomb.status_code == 400
    assert bomb.json()["detail"]["code"] == "decompression_bomb"
    assert UPLOAD_REJECTED in _audit_types()


def test_audit_trail_covers_write_paths(client: TestClient) -> None:
    created = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    assert created.status_code == 201
    feedback = client.post(
        "/api/v1/feedback",
        json={
            "prediction_id": created.json()["id"],
            "category": "requires_investigation",
            "comment": "Research review note.",
        },
    )
    evaluation = client.post(
        "/api/v1/evaluations",
        json={
            "model_id": str(DEMO_MODEL_ID),
            "dataset_name": "fixture-holdout",
            "split": "held-out",
            "metrics": {"accuracy": 0.5},
            "confusion_matrix": [[1, 0], [1, 0]],
            "labels": ["Normal", "Tumor"],
            "sample_count": 2,
        },
    )
    rejected = client.post(
        "/api/v1/predict",
        files={"file": ("notes.txt", b"not-an-image", "text/plain")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    assert feedback.status_code == 201
    assert evaluation.status_code == 201
    assert rejected.status_code == 400

    types = set(_audit_types())
    assert PREDICTION_CREATED in types
    assert FEEDBACK_CREATED in types
    assert EVALUATION_CREATED in types
    assert UPLOAD_REJECTED in types

    session = get_session_factory()()
    try:
        events = session.scalars(select(AuditEvent)).all()
        for event in events:
            serialized = str(event.details)
            assert "image_bytes" not in serialized
            assert "JFIF" not in serialized
    finally:
        session.close()


def test_api_keys_match_is_constant_time_digest_compare() -> None:
    assert api_keys_match("abc", "abc") is True
    assert api_keys_match("abc", "abd") is False
    assert api_keys_match("short", "much-longer-key") is False


def test_validate_rejects_decompression_bomb_unit() -> None:
    settings = get_settings().model_copy(update={"max_image_pixels": 1000})
    with pytest.raises(UploadValidationError) as exc:
        validate_image_bytes(make_image_bytes(size=(64, 64)), settings)
    assert exc.value.code == "decompression_bomb"
