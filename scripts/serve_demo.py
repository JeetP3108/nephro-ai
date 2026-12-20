#!/usr/bin/env python3
"""Single-port hosted demo for the NephroAI research workbench.

Builds the React SPA when needed, applies Alembic migrations, and serves the
workbench plus FastAPI on one port. Research-only. Demo Mode stays labeled.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
FRONTEND_DIR = REPO_ROOT / "frontend"
DIST_DIR = FRONTEND_DIR / "dist"
DEFAULT_SQLITE_URL = "sqlite:///./data/nephroai.db"


def _run(command: list[str], *, cwd: Path) -> None:
    subprocess.run(command, cwd=cwd, check=True)


def ensure_python_packages() -> None:
    try:
        import fastapi  # noqa: F401
        import uvicorn  # noqa: F401
    except ImportError:
        _run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "-e",
                str(REPO_ROOT / "ml"),
                "-e",
                str(BACKEND_DIR),
            ],
            cwd=REPO_ROOT,
        )


def ensure_frontend_build() -> None:
    index = DIST_DIR / "index.html"
    if index.is_file():
        return
    npm = shutil.which("npm")
    if npm is None:
        raise SystemExit("frontend/dist is missing and npm is not available to build the React app.")
    if not (FRONTEND_DIR / "node_modules").is_dir():
        _run([npm, "ci"], cwd=FRONTEND_DIR)
    _run([npm, "run", "build"], cwd=FRONTEND_DIR)
    if not index.is_file():
        raise SystemExit("React build completed without frontend/dist/index.html.")


def configure_demo_environment() -> None:
    os.environ.setdefault("DATABASE_URL", DEFAULT_SQLITE_URL)
    if not os.environ.get("DATABASE_URL", "").strip():
        os.environ["DATABASE_URL"] = DEFAULT_SQLITE_URL
    os.environ.setdefault("NEPHROAI_MODEL_PATH", "")
    os.environ.setdefault("MODEL_ARTIFACT_PATH", "")
    os.environ.setdefault("NEPHROAI_API_KEY", "")
    os.environ["NEPHROAI_SERVE_FRONTEND"] = "true"
    os.environ.setdefault("NEPHROAI_FRONTEND_DIST", str(DIST_DIR))
    os.environ["NEPHROAI_RUN_MIGRATIONS"] = "true"
    os.environ["NEPHROAI_SESSION_SCOPING"] = "false"
    os.environ["NEPHROAI_EVALUATIONS_READ_ONLY"] = "true"
    os.environ.setdefault("APP_ENV", "production")
    os.environ.setdefault("NEPHROAI_RATE_LIMIT_ENABLED", "true")
    os.environ.setdefault("NEPHROAI_METRICS_ENABLED", "false")


def listen_port() -> int:
    raw = os.environ.get("PORT", "8000").strip() or "8000"
    return int(raw)


def main() -> None:
    configure_demo_environment()
    ensure_python_packages()
    ensure_frontend_build()

    sys.path.insert(0, str(BACKEND_DIR))
    sys.path.insert(0, str(REPO_ROOT))
    os.chdir(BACKEND_DIR)

    from app.core.config import get_settings
    from app.db.migrate import upgrade_database

    get_settings.cache_clear()
    upgrade_database()

    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=listen_port(),
        app_dir=str(BACKEND_DIR),
        proxy_headers=True,
    )


if __name__ == "__main__":
    main()
