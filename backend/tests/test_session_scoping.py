"""Hosted demo visit sessions keep each browser's predictions and comments separate."""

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


def test_visit_sessions_isolate_predictions_and_feedback(tmp_path: Path) -> None:
    import os

    from app.db import session as db_session

    database_path = tmp_path / "session-scope.db"
    previous = {
        "DATABASE_URL": os.environ.get("DATABASE_URL"),
        "NEPHROAI_SESSION_SCOPING": os.environ.get("NEPHROAI_SESSION_SCOPING"),
        "NEPHROAI_RUN_MIGRATIONS": os.environ.get("NEPHROAI_RUN_MIGRATIONS"),
    }
    saved_engine = db_session._engine
    saved_factory = db_session._SessionLocal
    os.environ["DATABASE_URL"] = f"sqlite:///{database_path}"
    os.environ["NEPHROAI_SESSION_SCOPING"] = "true"
    os.environ["NEPHROAI_RUN_MIGRATIONS"] = "true"
    get_settings.cache_clear()
    db_session._engine = None
    db_session._SessionLocal = None
    application = create_app()
    try:
        with TestClient(application) as first, TestClient(application) as second:
            created = _predict(first)
            assert first.cookies.get("nephroai_session")
            listed = first.get("/api/v1/predictions")
            assert listed.status_code == 200
            assert listed.json()["total"] == 1
            assert listed.json()["items"][0]["id"] == created["id"]

            feedback = first.post(
                "/api/v1/feedback",
                json={
                    "prediction_id": created["id"],
                    "category": "requires_investigation",
                    "comment": "Visit-scoped research note without identifiers.",
                },
            )
            assert feedback.status_code == 201

            other_list = second.get("/api/v1/predictions")
            assert other_list.status_code == 200
            assert other_list.json()["total"] == 0
            hidden = second.get(f"/api/v1/predictions/{created['id']}")
            assert hidden.status_code == 404
            other_feedback = second.get("/api/v1/feedback")
            assert other_feedback.status_code == 200
            assert other_feedback.json()["total"] == 0
            stolen = second.post(
                "/api/v1/feedback",
                json={
                    "prediction_id": created["id"],
                    "category": "requires_investigation",
                    "comment": "Should not attach to another visit.",
                },
            )
            assert stolen.status_code == 404

            own_feedback = first.get("/api/v1/feedback")
            assert own_feedback.json()["total"] == 1
            stats = first.get("/api/v1/system/stats")
            assert stats.json()["prediction_count"] == 1
            assert stats.json()["feedback_count"] == 1
            other_stats = second.get("/api/v1/system/stats")
            assert other_stats.json()["prediction_count"] == 0
            assert other_stats.json()["feedback_count"] == 0

            blocked = first.post(
                "/api/v1/evaluations",
                json={
                    "model_id": str(DEMO_MODEL_ID),
                    "dataset_name": "hosted-demo",
                    "split": "held-out",
                    "metrics": {"accuracy": 0.5},
                    "confusion_matrix": [[1, 0], [0, 1]],
                    "labels": ["Normal", "Tumor"],
                    "sample_count": 2,
                },
            )
            assert blocked.status_code == 403
    finally:
        if db_session._engine is not None and db_session._engine is not saved_engine:
            db_session._engine.dispose()
        db_session._engine = saved_engine
        db_session._SessionLocal = saved_factory
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        get_settings.cache_clear()


def test_frontend_serving_enables_visit_isolation_by_default(tmp_path: Path) -> None:
    import os

    from app.db import session as db_session

    database_path = tmp_path / "frontend-scope.db"
    previous = {
        "DATABASE_URL": os.environ.get("DATABASE_URL"),
        "NEPHROAI_SESSION_SCOPING": os.environ.get("NEPHROAI_SESSION_SCOPING"),
        "NEPHROAI_SERVE_FRONTEND": os.environ.get("NEPHROAI_SERVE_FRONTEND"),
        "NEPHROAI_RUN_MIGRATIONS": os.environ.get("NEPHROAI_RUN_MIGRATIONS"),
    }
    saved_engine = db_session._engine
    saved_factory = db_session._SessionLocal
    os.environ["DATABASE_URL"] = f"sqlite:///{database_path}"
    os.environ["NEPHROAI_SESSION_SCOPING"] = "false"
    os.environ["NEPHROAI_SERVE_FRONTEND"] = "true"
    os.environ["NEPHROAI_RUN_MIGRATIONS"] = "true"
    get_settings.cache_clear()
    db_session._engine = None
    db_session._SessionLocal = None
    application = create_app()
    try:
        with TestClient(application) as first, TestClient(application) as second:
            created = _predict(first)
            assert first.get("/api/v1/predictions").json()["total"] == 1
            assert second.get("/api/v1/predictions").json()["total"] == 0
            assert second.get(f"/api/v1/predictions/{created['id']}").status_code == 404
    finally:
        if db_session._engine is not None and db_session._engine is not saved_engine:
            db_session._engine.dispose()
        db_session._engine = saved_engine
        db_session._SessionLocal = saved_factory
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        get_settings.cache_clear()
