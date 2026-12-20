"""Evaluation endpoints must return stored runs or an honest empty state."""

from app.db.models import EvaluationRun
from app.db.seed import DEMO_MODEL_ID
from app.db.session import get_session_factory
from fastapi.testclient import TestClient


def test_evaluation_empty_state(client: TestClient) -> None:
    response = client.get("/api/v1/evaluation")
    assert response.status_code == 200
    payload = response.json()
    assert payload["runs"] == []
    assert payload["has_metrics"] is False
    assert "not fabricated" in payload["message"]


def test_confusion_matrix_empty_state(client: TestClient) -> None:
    response = client.get("/api/v1/evaluation/confusion-matrix")
    assert response.status_code == 200
    payload = response.json()
    assert payload["has_matrix"] is False
    assert payload["confusion_matrix"] is None
    assert payload["labels"] == []
    assert "not fabricated" in payload["message"]


def test_post_evaluation_persists_verified_run(client: TestClient) -> None:
    payload = {
        "model_id": str(DEMO_MODEL_ID),
        "dataset_name": "fixture-holdout",
        "split": "held-out",
        "metrics": {
            "accuracy": 0.75,
            "precision": 0.6667,
            "recall": 1.0,
            "f1": 0.8,
            "roc_auc": 1.0,
            "pr_auc": 1.0,
        },
        "confusion_matrix": [[1, 1], [0, 2]],
        "labels": ["Normal", "Tumor"],
        "sample_count": 4,
        "notes": "Stored from the held-out evaluation runner.",
        "dataset_sha256": "a" * 64,
        "provenance": {"split": "held-out", "research_only": True},
    }
    created = client.post("/api/v1/evaluations", json=payload)
    assert created.status_code == 201
    body = created.json()
    assert body["metrics"]["accuracy"] == 0.75
    assert body["dataset_sha256"] == "a" * 64
    assert body["confusion_matrix"] == [[1, 1], [0, 2]]

    listing = client.get("/api/v1/evaluation")
    assert listing.status_code == 200
    assert listing.json()["has_metrics"] is True
    assert listing.json()["runs"][0]["sample_count"] == 4


def test_post_evaluation_rejects_inconsistent_sample_count(client: TestClient) -> None:
    response = client.post(
        "/api/v1/evaluations",
        json={
            "dataset_name": "fixture-holdout",
            "split": "held-out",
            "metrics": {"accuracy": 0.5},
            "confusion_matrix": [[1, 0], [1, 0]],
            "labels": ["Normal", "Tumor"],
            "sample_count": 99,
        },
    )
    assert response.status_code == 422


def test_evaluation_returns_stored_run(client: TestClient) -> None:
    session = get_session_factory()()
    try:
        session.add(
            EvaluationRun(
                model_id=DEMO_MODEL_ID,
                dataset_name="fixture-holdout",
                split="validation",
                metrics={"accuracy": 0.5},
                confusion_matrix=[[1, 0], [1, 0]],
                labels=["Normal", "Tumor"],
                sample_count=2,
                notes="Stored fixture for API retrieval only.",
            )
        )
        session.commit()
    finally:
        session.close()

    listing = client.get("/api/v1/evaluation")
    assert listing.status_code == 200
    payload = listing.json()
    assert payload["has_metrics"] is True
    assert payload["runs"][0]["metrics"]["accuracy"] == 0.5

    matrix = client.get("/api/v1/evaluation/confusion-matrix")
    assert matrix.status_code == 200
    assert matrix.json()["has_matrix"] is True
    assert matrix.json()["confusion_matrix"] == [[1, 0], [1, 0]]
