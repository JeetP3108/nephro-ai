"""Alembic migration smoke test on SQLite."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_alembic_upgrade_creates_tables(tmp_path: Path, monkeypatch: object) -> None:
    database_path = tmp_path / "migrate.db"
    database_url = f"sqlite:///{database_path}"
    monkeypatch.setenv("DATABASE_URL", database_url)  # type: ignore[attr-defined]

    from app.core.config import get_settings

    get_settings.cache_clear()
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")

    engine = create_engine(database_url)
    tables = set(inspect(engine).get_table_names())
    engine.dispose()
    get_settings.cache_clear()

    assert {
        "model_versions",
        "predictions",
        "evaluation_runs",
        "researcher_feedback",
        "audit_events",
        "alembic_version",
    }.issubset(tables)
