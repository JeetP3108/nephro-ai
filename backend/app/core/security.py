"""Upload validation. Images are inspected in memory and never written to disk."""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass

from PIL import Image, UnidentifiedImageError

from app.core.config import Settings

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
FORMAT_TO_MEDIA_TYPE = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


class UploadValidationError(ValueError):
    """Raised when an uploaded payload fails security or image checks."""

    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class ValidatedImage:
    """Safe metadata extracted from an in-memory image payload."""

    sha256: str
    image_format: str
    media_type: str
    width: int
    height: int
    size_bytes: int


def validate_image_bytes(payload: bytes, settings: Settings) -> ValidatedImage:
    """Validate actual bytes with Pillow and return metadata only."""

    if not payload:
        raise UploadValidationError("Uploaded file is empty.", code="empty_file")
    if len(payload) > settings.max_upload_bytes:
        raise UploadValidationError(
            f"Uploaded file exceeds the {settings.max_upload_bytes} byte limit.",
            code="file_too_large",
        )

    try:
        with Image.open(io.BytesIO(payload)) as probe:
            probe.verify()
        with Image.open(io.BytesIO(payload)) as image:
            image.load()
            image_format = (image.format or "").upper()
            width, height = image.size
    except UnidentifiedImageError as exc:
        raise UploadValidationError(
            "Uploaded file is not a recognized image.",
            code="not_an_image",
        ) from exc
    except OSError as exc:
        raise UploadValidationError(
            "Uploaded image is corrupted or truncated.",
            code="corrupted_image",
        ) from exc

    if image_format not in ALLOWED_FORMATS:
        raise UploadValidationError(
            "Only JPEG, PNG, and WebP images are accepted.",
            code="unsupported_format",
        )
    if width < settings.min_image_dimension or height < settings.min_image_dimension:
        raise UploadValidationError(
            (
                "Image dimensions are below the minimum of "
                f"{settings.min_image_dimension}px."
            ),
            code="dimensions_too_small",
        )
    if width > settings.max_image_dimension or height > settings.max_image_dimension:
        raise UploadValidationError(
            (
                "Image dimensions exceed the maximum of "
                f"{settings.max_image_dimension}px."
            ),
            code="dimensions_too_large",
        )

    return ValidatedImage(
        sha256=hashlib.sha256(payload).hexdigest(),
        image_format=image_format,
        media_type=FORMAT_TO_MEDIA_TYPE[image_format],
        width=width,
        height=height,
        size_bytes=len(payload),
    )
