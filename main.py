"""Hosted FastAPI entrypoint for the NephroAI research workbench.

Vercel and other hosts import ``app`` from this module. Local demo runs can
still start ``python3 scripts/serve_demo.py``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
BACKEND_DIR = REPO_ROOT / "backend"
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"

for path in (str(BACKEND_DIR), str(REPO_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

def _hosted_sqlite_url() -> str:
    """Use a writable SQLite path. Serverless hosts often mount the app read-only."""

    candidates = (BACKEND_DIR / "data", Path("/tmp/nephroai"))
    for directory in candidates:
        try:
            directory.mkdir(parents=True, exist_ok=True)
            probe = directory / ".write-test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            return f"sqlite:///{directory / 'nephroai.db'}"
        except OSError:
            continue
    return "sqlite:////tmp/nephroai.db"


# Hosted defaults. Explicit environment values still win.
_DEFAULT_SQLITE = _hosted_sqlite_url()
os.environ.setdefault("DATABASE_URL", _DEFAULT_SQLITE)
if not os.environ.get("DATABASE_URL", "").strip():
    os.environ["DATABASE_URL"] = _DEFAULT_SQLITE
os.environ.setdefault("NEPHROAI_MODEL_PATH", "")
os.environ.setdefault("MODEL_ARTIFACT_PATH", "")
os.environ.setdefault("NEPHROAI_API_KEY", "")
os.environ.setdefault("NEPHROAI_SERVE_FRONTEND", "true")
os.environ.setdefault("NEPHROAI_FRONTEND_DIST", str(FRONTEND_DIST))
os.environ.setdefault("NEPHROAI_RUN_MIGRATIONS", "true")
os.environ["NEPHROAI_SESSION_SCOPING"] = "false"
os.environ["NEPHROAI_EVALUATIONS_READ_ONLY"] = "true"
os.environ.setdefault("APP_ENV", "production")
os.environ.setdefault("NEPHROAI_RATE_LIMIT_ENABLED", "true")
os.environ.setdefault("NEPHROAI_METRICS_ENABLED", "false")

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.main import app  # noqa: E402

__all__ = ["app"]


if __name__ == "__main__":
    from scripts.serve_demo import main

    main()
