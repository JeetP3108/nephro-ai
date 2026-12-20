"""Shared fixtures for Dash client tests."""

from __future__ import annotations

import io
import os
import socket
import subprocess
import sys
import time
from collections.abc import Generator
from pathlib import Path

import httpx
import pytest
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def make_png_bytes() -> bytes:
    image = Image.new("RGB", (64, 64), color=(66, 108, 148))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture(scope="session")
def live_api_url(tmp_path_factory: pytest.TempPathFactory) -> Generator[str, None, None]:
    """Start FastAPI on a free port with an isolated SQLite database."""

    db_path = tmp_path_factory.mktemp("nephroai-dash") / "nephroai.db"
    port = _free_port()
    env = os.environ.copy()
    env["APP_ENV"] = "test"
    env["DATABASE_URL"] = f"sqlite:///{db_path}"
    env["MODEL_ARTIFACT_PATH"] = ""
    env["CORS_ORIGINS"] = "http://localhost:8501,http://localhost:8050"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=BACKEND_DIR,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 30
    last_error = "FastAPI did not become ready."
    try:
        while time.time() < deadline:
            if process.poll() is not None:
                raw = process.stdout.read() if process.stdout else b""
                output = raw.decode("utf-8", errors="replace")
                raise RuntimeError(f"FastAPI exited early:\n{output}")
            try:
                response = httpx.get(f"{url}/ready", timeout=1.0)
                if response.status_code in {200, 503}:
                    yield url
                    return
            except httpx.RequestError as exc:
                last_error = str(exc)
            time.sleep(0.2)
        raise RuntimeError(last_error)
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
