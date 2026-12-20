"""Alembic helpers for process startup."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config

from app.core.config import Settings, get_settings
from app.db.session import _ensure_sqlite_directory

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_MEMORY_SQLITE_URLS = {"sqlite://", "sqlite:///:memory:"}


def upgrade_database(settings: Settings | None = None) -> None:
    """Apply Alembic migrations. In-memory SQLite is left to metadata create_all."""

    settings = settings or get_settings()
    if settings.database_url in _MEMORY_SQLITE_URLS:
        return
    _ensure_sqlite_directory(settings.database_url)
    config = Config(str(_BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(_BACKEND_DIR / "migrations"))
    config.set_main_option("sqlalchemy.url", settings.database_url)
    command.upgrade(config, "head")
