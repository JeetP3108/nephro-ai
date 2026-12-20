"""Prediction endpoint tests, including invalid uploads and threshold flags."""

from uuid import UUID

from app.db.models import Prediction
from app.db.seed import DEMO_MODEL_ID
from app.db.session import get_session_factory
from fastapi.testclient import TestClient

from tests.conftest import make_image_bytes


def _predict(client: TestClient, payload: bytes, **form: str) -> object:
    files = {"file": ("scan.jpg", payload, "image/jpeg")}
    data = {"model_id": str(DEMO_MODEL_ID), **form}
    return client.post("/api/v1/predict", files=files, data=data)


def test_predict_jpeg_persists_metadata_only(client: TestClient, jpeg_bytes: bytes) -> None:
    response = _predict(client, jpeg_bytes, threshold="0.5")
    assert response.status_code == 201
    body = response.json()
    assert body["mode"] == "demo"
    assert body["research_only"] is True
    assert body["predicted_label"] in {"Normal", "Tumor"}
    assert body["review_status"] in {"above_threshold", "requires_research_review"}
    assert "not clinical accuracy" in body["disclaimer"]
    assert body["image_sha256"]
    assert "image_bytes" not in body
    assert response.headers["X-Request-ID"]

    session = get_session_factory()()
    try:
        stored = session.get(Prediction, UUID(body["id"]))
        assert stored is not None
        assert stored.image_sha256 == body["image_sha256"]
        assert not hasattr(stored, "image_bytes")
    finally:
        session.close()


def test_predict_accepts_png_and_webp(
    client: TestClient, png_bytes: bytes, webp_bytes: bytes
) -> None:
    png_response = client.post(
        "/api/v1/predict",
        files={"file": ("scan.png", png_bytes, "image/png")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    webp_response = client.post(
        "/api/v1/predict",
        files={"file": ("scan.webp", webp_bytes, "image/webp")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    assert png_response.status_code == 201
    assert webp_response.status_code == 201
    assert png_response.json()["image_format"] == "PNG"
    assert webp_response.json()["image_format"] == "WEBP"


def test_predict_rejects_unsupported_gif(client: TestClient) -> None:
    gif_bytes = make_image_bytes(image_format="GIF")
    response = client.post(
        "/api/v1/predict",
        files={"file": ("scan.gif", gif_bytes, "image/gif")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "unsupported_format"


def test_predict_rejects_non_image(client: TestClient) -> None:
    response = client.post(
        "/api/v1/predict",
        files={"file": ("notes.txt", b"not-an-image", "text/plain")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "not_an_image"


def test_predict_rejects_corrupted_image(client: TestClient, jpeg_bytes: bytes) -> None:
    response = _predict(client, jpeg_bytes[:24])
    assert response.status_code == 400
    assert response.json()["detail"]["code"] in {"corrupted_image", "not_an_image"}


def test_predict_rejects_oversized_file(client: TestClient) -> None:
    response = _predict(client, b"x" * 50001)
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "file_too_large"


def test_predict_rejects_extreme_dimensions(client: TestClient) -> None:
    small = _predict(client, make_image_bytes(size=(16, 16)))
    large = _predict(client, make_image_bytes(size=(300, 300)))
    assert small.status_code == 400
    assert large.status_code == 400
    assert small.json()["detail"]["code"] == "dimensions_too_small"
    assert large.json()["detail"]["code"] == "dimensions_too_large"


def test_predict_threshold_flagging(client: TestClient, jpeg_bytes: bytes) -> None:
    high = _predict(client, jpeg_bytes, threshold="0.0")
    low = _predict(client, jpeg_bytes, threshold="1.0")
    assert high.status_code == 201
    assert low.status_code == 201
    assert high.json()["review_status"] == "above_threshold"
    # Demo confidence is a max of two hash-derived probabilities and is < 1.0.
    assert low.json()["review_status"] == "requires_research_review"


def test_predict_rejects_invalid_threshold(client: TestClient, jpeg_bytes: bytes) -> None:
    response = _predict(client, jpeg_bytes, threshold="1.5")
    assert response.status_code == 422


def test_predict_unknown_model_returns_404(client: TestClient, jpeg_bytes: bytes) -> None:
    response = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", jpeg_bytes, "image/jpeg")},
        data={"model_id": "00000000-0000-4000-8000-000000000099"},
    )
    assert response.status_code == 404
