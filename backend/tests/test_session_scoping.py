"""Hosted demo isolates each visit and still shows read-only showcase runs."""

from __future__ import annotations

from pathlib import Path

from app.core.config import get_settings
from app.db.seed import DEMO_MODEL_ID
from app.main import create_app
from fastapi.testclient import TestClient

from tests.conftest import make_image_bytes

SHOWCASE_LABELS = {"Cyst", "Normal", "Stone", "Tumor"}
SHOWCASE_PREDICTION_IDS = {
    "c157a001-1111-4000-8000-000000000101",
    "b04a1002-1111-4000-8000-000000000102",
    "5704e003-1111-4000-8000-000000000103",
    "7a304004-1111-4000-8000-000000000104",
}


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


def _hosted_env(tmp_path: Path, name: str) -> dict[str, str]:
    return {
        "DATABASE_URL": f"sqlite:///{tmp_path / name}",
        "NEPHROAI_SESSION_SCOPING": "true",
        "NEPHROAI_SERVE_FRONTEND": "true",
        "NEPHROAI_RUN_MIGRATIONS": "true",
        "NEPHROAI_EVALUATIONS_READ_ONLY": "true",
        "NEPHROAI_API_KEY": "",
        "APP_ENV": "production",
    }


def test_every_visitor_sees_read_only_showcase_runs(tmp_path: Path) -> None:
    application, previous, saved_engine, saved_factory = _with_app(
        tmp_path,
        _hosted_env(tmp_path, "showcase-history.db"),
    )
    try:
        with TestClient(application) as first, TestClient(application) as second:
            for client in (first, second):
                listed = client.get("/api/v1/predictions")
                assert listed.status_code == 200
                assert listed.json()["total"] == 4
                labels = {item["predicted_label"] for item in listed.json()["items"]}
                assert labels == SHOWCASE_LABELS
                assert all(item["showcase"] is True for item in listed.json()["items"])
                assert all(item["mode"] == "demo" for item in listed.json()["items"])
                assert all(item["research_only"] is True for item in listed.json()["items"])

                detail = client.get("/api/v1/predictions/c157a001-1111-4000-8000-000000000101")
                assert detail.status_code == 200
                assert detail.json()["showcase"] is True
                assert "Synthetic showcase" in detail.json()["disclaimer"]

                comments = client.get("/api/v1/feedback")
                assert comments.json()["total"] == 4
                assert all(item["showcase"] is True for item in comments.json()["items"])

                stats = client.get("/api/v1/system/stats")
                assert stats.json()["prediction_count"] == 4
                assert stats.json()["feedback_count"] == 4

            blocked = first.post(
                "/api/v1/feedback",
                json={
                    "prediction_id": "c157a001-1111-4000-8000-000000000101",
                    "category": "other_observation",
                    "comment": "Visitors cannot annotate a showcase run.",
                },
            )
            assert blocked.status_code == 403
    finally:
        _restore(previous, saved_engine, saved_factory)


def test_visitor_runs_stay_hidden_from_other_visits(tmp_path: Path) -> None:
    application, previous, saved_engine, saved_factory = _with_app(
        tmp_path,
        _hosted_env(tmp_path, "isolated-history.db"),
    )
    try:
        with TestClient(application) as first, TestClient(application) as second:
            created = _predict(first)
            feedback = first.post(
                "/api/v1/feedback",
                json={
                    "prediction_id": created["id"],
                    "category": "requires_investigation",
                    "comment": "Visit A note without identifiers.",
                },
            )
            assert feedback.status_code == 201
            assert feedback.json()["showcase"] is False

            own = first.get("/api/v1/predictions")
            assert own.json()["total"] == 5
            assert created["id"] in {item["id"] for item in own.json()["items"]}
            assert first.get(f"/api/v1/predictions/{created['id']}").status_code == 200
            own_comments = first.get("/api/v1/feedback")
            assert own_comments.json()["total"] == 5
            assert "Visit A note without identifiers." in {
                item["comment"] for item in own_comments.json()["items"]
            }
            assert first.get("/api/v1/system/stats").json()["prediction_count"] == 5

            other = second.get("/api/v1/predictions")
            assert other.json()["total"] == 4
            other_ids = {item["id"] for item in other.json()["items"]}
            assert created["id"] not in other_ids
            assert other_ids == SHOWCASE_PREDICTION_IDS
            assert second.get(f"/api/v1/predictions/{created['id']}").status_code == 404
            other_comments = second.get("/api/v1/feedback")
            assert other_comments.json()["total"] == 4
            assert "Visit A note without identifiers." not in {
                item["comment"] for item in other_comments.json()["items"]
            }
            assert second.get("/api/v1/system/stats").json()["prediction_count"] == 4
            assert second.get("/api/v1/system/stats").json()["feedback_count"] == 4

            blocked = second.post(
                "/api/v1/feedback",
                json={
                    "prediction_id": created["id"],
                    "category": "other_observation",
                    "comment": "Visit B cannot comment on visit A.",
                },
            )
            assert blocked.status_code == 404
    finally:
        _restore(previous, saved_engine, saved_factory)


def test_hosted_demo_still_rejects_evaluation_writes(tmp_path: Path) -> None:
    application, previous, saved_engine, saved_factory = _with_app(
        tmp_path,
        _hosted_env(tmp_path, "hosted-eval-lock.db"),
    )
    payload = {
        "model_id": str(DEMO_MODEL_ID),
        "dataset_name": "hosted-demo",
        "split": "held-out",
        "metrics": {"accuracy": 0.99},
        "confusion_matrix": [[1, 0], [0, 1]],
        "labels": ["Normal", "Tumor"],
        "sample_count": 2,
    }
    try:
        with TestClient(application) as hosted:
            blocked = hosted.post("/api/v1/evaluations", json=payload)
            listing = hosted.get("/api/v1/evaluation")
            assert blocked.status_code == 403
            assert listing.status_code == 200
            assert listing.json()["has_metrics"] is False
    finally:
        _restore(previous, saved_engine, saved_factory)
