"""Client-side image checks. FastAPI remains the authority."""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, UnidentifiedImageError

ALLOWED_MEDIA_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_UPLOAD_BYTES = 10_485_760
MIN_IMAGE_DIMENSION = 32
MAX_IMAGE_DIMENSION = 4096

FORMAT_TO_MEDIA_TYPE = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


@dataclass(frozen=True)
class ImageCheck:
    ok: bool
    message: str | None = None
    image_format: str | None = None
    media_type: str | None = None
    width: int | None = None
    height: int | None = None


def validate_image_bytes(payload: bytes, *, declared_type: str | None = None) -> ImageCheck:
    if not payload:
        return ImageCheck(ok=False, message="Uploaded file is empty.")
    if len(payload) > MAX_UPLOAD_BYTES:
        return ImageCheck(ok=False, message="Uploaded file exceeds the 10 MB limit.")
    if declared_type and declared_type not in ALLOWED_MEDIA_TYPES:
        return ImageCheck(ok=False, message="Only JPEG, PNG, and WebP images are accepted.")

    try:
        with Image.open(io.BytesIO(payload)) as probe:
            probe.verify()
        with Image.open(io.BytesIO(payload)) as image:
            image.load()
            image_format = (image.format or "").upper()
            width, height = image.size
    except UnidentifiedImageError:
        return ImageCheck(ok=False, message="Uploaded file is not a recognized image.")
    except OSError:
        return ImageCheck(ok=False, message="Uploaded image is corrupted or truncated.")

    if image_format not in ALLOWED_FORMATS:
        return ImageCheck(ok=False, message="Only JPEG, PNG, and WebP images are accepted.")
    if width < MIN_IMAGE_DIMENSION or height < MIN_IMAGE_DIMENSION:
        return ImageCheck(
            ok=False,
            message=f"Image dimensions are below the minimum of {MIN_IMAGE_DIMENSION}px.",
        )
    if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
        return ImageCheck(
            ok=False,
            message=f"Image dimensions exceed the maximum of {MAX_IMAGE_DIMENSION}px.",
        )
    return ImageCheck(
        ok=True,
        image_format=image_format,
        media_type=FORMAT_TO_MEDIA_TYPE[image_format],
        width=width,
        height=height,
    )
