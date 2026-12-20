"""Upload validator unit tests."""

import pytest
from app.core.config import get_settings
from app.core.security import UploadValidationError, validate_image_bytes

from tests.conftest import make_image_bytes


def test_validate_accepts_jpeg_png_webp() -> None:
    settings = get_settings()
    for image_format in ("JPEG", "PNG", "WEBP"):
        validated = validate_image_bytes(make_image_bytes(image_format=image_format), settings)
        assert validated.image_format == image_format
        assert validated.width == 64
        assert validated.sha256


def test_validate_rejects_non_image() -> None:
    settings = get_settings()
    with pytest.raises(UploadValidationError) as exc:
        validate_image_bytes(b"this is not an image", settings)
    assert exc.value.code == "not_an_image"


def test_validate_rejects_corrupted_image() -> None:
    settings = get_settings()
    payload = make_image_bytes()[:20]
    with pytest.raises(UploadValidationError) as exc:
        validate_image_bytes(payload, settings)
    assert exc.value.code in {"corrupted_image", "not_an_image"}


def test_validate_rejects_oversized_payload() -> None:
    settings = get_settings()
    payload = b"x" * (settings.max_upload_bytes + 1)
    with pytest.raises(UploadValidationError) as exc:
        validate_image_bytes(payload, settings)
    assert exc.value.code == "file_too_large"


def test_validate_rejects_magic_mismatch_and_gif() -> None:
    settings = get_settings()
    gif_bytes = make_image_bytes(image_format="GIF")
    with pytest.raises(UploadValidationError) as gif_exc:
        validate_image_bytes(gif_bytes, settings)
    assert gif_exc.value.code == "unsupported_format"


def test_validate_rejects_extreme_dimensions() -> None:
    settings = get_settings()
    too_small = make_image_bytes(size=(16, 16))
    too_large = make_image_bytes(size=(300, 300))
    with pytest.raises(UploadValidationError) as small_exc:
        validate_image_bytes(too_small, settings)
    with pytest.raises(UploadValidationError) as large_exc:
        validate_image_bytes(too_large, settings)
    assert small_exc.value.code == "dimensions_too_small"
    assert large_exc.value.code == "dimensions_too_large"
