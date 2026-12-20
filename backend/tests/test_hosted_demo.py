"""Single-port hosted demo: SPA navigations, JSON probes, and Alembic startup."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from app.core.config import get_settings
from app.main import create_app
from app.web.spa import safe_static_file
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect


def _write_spa_dist(dist: Path) -> None:
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text(
        "<!doctype html><html><body><div id='root'>NephroAI SPA</div></body></html>",
        encoding="utf-8",
    )
    (assets / "app.js").write_text("console.log('nephroai');", encoding="utf-8")
    (dist / "favicon.svg").write_text(
        "<svg xmlns='http://www.w3.org/2000/svg'></svg>",
        encoding="utf-8",
    )


@pytest.fixture
def spa_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    import os

    from app.db import session as db_session

    dist = tmp_path / "dist"
    _write_spa_dist(dist)
    database_path = tmp_path / "hosted-demo.db"
    previous = {
        "DATABASE_URL": os.environ.get("DATABASE_URL"),
        "NEPHROAI_SERVE_FRONTEND": os.environ.get("NEPHROAI_SERVE_FRONTEND"),
        "NEPHROAI_FRONTEND_DIST": os.environ.get("NEPHROAI_FRONTEND_DIST"),
        "NEPHROAI_RUN_MIGRATIONS": os.environ.get("NEPHROAI_RUN_MIGRATIONS"),
    }
    saved_engine = db_session._engine
    saved_factory = db_session._SessionLocal
    os.environ["DATABASE_URL"] = f"sqlite:///{database_path}"
    os.environ["NEPHROAI_SERVE_FRONTEND"] = "true"
    os.environ["NEPHROAI_FRONTEND_DIST"] = str(dist)
    os.environ["NEPHROAI_RUN_MIGRATIONS"] = "true"
    get_settings.cache_clear()
    db_session._engine = None
    db_session._SessionLocal = None
    application = create_app()
    try:
        with TestClient(application) as client:
            yield client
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


def test_html_navigation_serves_spa_including_health_route(spa_client: TestClient) -> None:
    headers = {"Accept": "text/html"}
    for path in ("/", "/health", "/explorer", "/evaluation", "/history", "/docs"):
        response = spa_client.get(path, headers=headers)
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "NephroAI SPA" in response.text
        assert response.headers["X-Request-ID"]


def test_root_serves_spa_without_html_accept(spa_client: TestClient) -> None:
    response = spa_client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "NephroAI SPA" in response.text


def test_json_probes_and_metrics_stay_on_fastapi(spa_client: TestClient) -> None:
    health = spa_client.get("/health", headers={"Accept": "application/json"})
    ready = spa_client.get("/ready", headers={"Accept": "application/json"})
    alias = spa_client.get("/api/v1/health", headers={"Accept": "text/html"})
    metrics = spa_client.get("/metrics")

    assert health.status_code == 200
    assert health.json() == {"status": "ok", "service": "NephroAI"}
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["adapter_mode"] == "demo"
    assert ready.json()["research_only"] is True
    assert alias.status_code == 200
    assert alias.json()["status"] == "ok"
    assert metrics.status_code == 200
    assert "text/plain" in metrics.headers["content-type"]


def test_spa_static_assets_are_served(spa_client: TestClient) -> None:
    script = spa_client.get("/assets/app.js")
    icon = spa_client.get("/favicon.svg")
    assert script.status_code == 200
    assert "nephroai" in script.text
    assert icon.status_code == 200


def test_startup_migrations_create_sqlite_schema(
    spa_client: TestClient,
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "hosted-demo.db"
    engine = create_engine(f"sqlite:///{database_path}")
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    prediction_columns = {column["name"] for column in inspector.get_columns("predictions")}
    engine.dispose()
    assert "session_id" in prediction_columns
    assert {
        "model_versions",
        "predictions",
        "evaluation_runs",
        "researcher_feedback",
        "audit_events",
        "alembic_version",
    }.issubset(tables)
    ready = spa_client.get("/ready")
    assert ready.json()["database"] is True
    evaluation = spa_client.get("/api/v1/evaluation")
    assert evaluation.status_code == 200
    assert evaluation.json()["has_metrics"] is False
    assert "not fabricated" in evaluation.json()["message"]


def test_static_file_resolver_rejects_path_traversal(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    _write_spa_dist(dist)
    secret = tmp_path / "secret.txt"
    secret.write_text("nope", encoding="utf-8")
    assert safe_static_file(dist.resolve(), "/../secret.txt") is None
    expected = (dist / "assets" / "app.js").resolve()
    assert safe_static_file(dist.resolve(), "/assets/app.js") == expected


def test_api_only_mode_keeps_health_json(client: TestClient) -> None:
    response = client.get("/health", headers={"Accept": "text/html"})
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
