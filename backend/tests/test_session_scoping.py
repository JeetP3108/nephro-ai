"""Hosted demo history is shared across visitors unless isolation is opted in."""

from __future__ import annotations

from pathlib import Path

from app.core.config import get_settings
from app.db.seed import DEMO_MODEL_ID
from app.main import create_app
from fastapi.testclient import TestClient

from tests.conftest import make_image_bytes


def _predict(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID), "threshold": "0.5"},
    )
    assert response.status_code == 201
    return response.json()


def _with_app(tmp_path: Path, env: dict[str, str]):
    import os

    from app.db import session as db_session

    previous = {key: os.environ.get(key) for key in env}
    saved_engine = db_session._engine
    saved_factory = db_session._SessionLocal
    os.environ.update(env)
    get_settings.cache_clear()
    db_session._engine = None
    db_session._SessionLocal = None
    application = create_app()
    return application, previous, saved_engine, saved_factory


def _restore(previous: dict[str, str | None], saved_engine: object, saved_factory: object) -> None:
    import os

    from app.db import session as db_session

    if db_session._engine is not None and db_session._engine is not saved_engine:
        db_session._engine.dispose()
    db_session._engine = saved_engine  # type: ignore[assignment]
    db_session._SessionLocal = saved_factory  # type: ignore[assignment]
    for key, value in previous.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    get_settings.cache_clear()


def test_hosted_frontend_shares_predictions_and_feedback(tmp_path: Path) -> None:
    application, previous, saved_engine, saved_factory = _with_app(
        tmp_path,
        {
            "DATABASE_URL": f"sqlite:///{tmp_path / 'shared-history.db'}",
            "NEPHROAI_SESSION_SCOPING": "false",
            "NEPHROAI_SERVE_FRONTEND": "true",
            "NEPHROAI_RUN_MIGRATIONS": "true",
            "APP_ENV": "production",
        },
    )
    try:
        with TestClient(application) as first, TestClient(application) as second:
            created = _predict(first)
            feedback = first.post(
                "/api/v1/feedback",
                json={
                    "prediction_id": created["id"],
                    "category": "requires_investigation",
                    "comment": "Shared showcase note without identifiers.",
                },
            )
            assert feedback.status_code == 201

            listed = second.get("/api/v1/predictions")
            assert listed.status_code == 200
            assert listed.json()["total"] == 1
            assert listed.json()["items"][0]["id"] == created["id"]
            detail = second.get(f"/api/v1/predictions/{created['id']}")
            assert detail.status_code == 200
            comments = second.get("/api/v1/feedback")
            assert comments.json()["total"] == 1
            assert comments.json()["items"][0]["comment"] == (
                "Shared showcase note without identifiers."
            )
            stats = second.get("/api/v1/system/stats")
            assert stats.json()["prediction_count"] == 1
            assert stats.json()["feedback_count"] == 1
    finally:
        _restore(previous, saved_engine, saved_factory)


def test_opt_in_visit_isolation_still_hides_other_sessions(tmp_path: Path) -> None:
    application, previous, saved_engine, saved_factory = _with_app(
        tmp_path,
        {
            "DATABASE_URL": f"sqlite:///{tmp_path / 'isolated-history.db'}",
            "NEPHROAI_SESSION_SCOPING": "true",
            "NEPHROAI_RUN_MIGRATIONS": "true",
        },
    )
    try:
        with TestClient(application) as first, TestClient(application) as second:
            created = _predict(first)
            assert second.get("/api/v1/predictions").json()["total"] == 0
            assert second.get(f"/api/v1/predictions/{created['id']}").status_code == 404
    finally:
        _restore(previous, saved_engine, saved_factory)
