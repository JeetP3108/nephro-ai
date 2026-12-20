"""Pytest fixtures. Environment is set before the application is imported."""

from __future__ import annotations

import io
import os
from collections.abc import Generator

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["MAX_UPLOAD_BYTES"] = "50000"
os.environ["MIN_IMAGE_DIMENSION"] = "32"
os.environ["MAX_IMAGE_DIMENSION"] = "256"
os.environ["FEEDBACK_TEXT_MAX_LENGTH"] = "200"
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
os.environ["MODEL_ARTIFACT_PATH"] = ""
os.environ["NEPHROAI_MODEL_PATH"] = ""
os.environ["MLFLOW_TRACKING_URI"] = ""
os.environ["NEPHROAI_METRICS_ENABLED"] = "true"
os.environ["NEPHROAI_RATE_LIMIT_ENABLED"] = "false"
os.environ["NEPHROAI_API_KEY"] = ""
os.environ["MAX_IMAGE_PIXELS"] = "16777216"
os.environ["NEPHROAI_SERVE_FRONTEND"] = "false"
os.environ["NEPHROAI_RUN_MIGRATIONS"] = "false"
os.environ["NEPHROAI_SESSION_SCOPING"] = "false"
os.environ["NEPHROAI_EVALUATIONS_READ_ONLY"] = "false"

import pytest
from app.core.config import get_settings
from app.db.models import AuditEvent, EvaluationRun, Prediction, ResearcherFeedback
from app.db.session import get_session_factory, reset_engine
from app.main import create_app
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import delete

get_settings.cache_clear()


def make_image_bytes(
    *,
    image_format: str = "JPEG",
    size: tuple[int, int] = (64, 64),
    color: tuple[int, int, int] = (32, 96, 160),
) -> bytes:
    image = Image.new("RGB", size, color=color)
    buffer = io.BytesIO()
    image.save(buffer, format=image_format)
    return buffer.getvalue()


@pytest.fixture(scope="session")
def client() -> Generator[TestClient, None, None]:
    get_settings.cache_clear()
    reset_engine()
    application = create_app()
    with TestClient(application) as test_client:
        yield test_client
    reset_engine()


@pytest.fixture(autouse=True)
def clean_tables(client: TestClient) -> Generator[None, None, None]:
    yield
    session = get_session_factory()()
    try:
        session.execute(delete(ResearcherFeedback))
        session.execute(delete(Prediction))
        session.execute(delete(EvaluationRun))
        session.execute(delete(AuditEvent))
        session.commit()
    finally:
        session.close()


@pytest.fixture
def jpeg_bytes() -> bytes:
    return make_image_bytes(image_format="JPEG")


@pytest.fixture
def png_bytes() -> bytes:
    return make_image_bytes(image_format="PNG", color=(10, 20, 30))


@pytest.fixture
def webp_bytes() -> bytes:
    return make_image_bytes(image_format="WEBP", color=(200, 10, 10))
