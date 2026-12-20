"""Upload validation and constant-time secret comparison. Images stay in memory."""

from __future__ import annotations

import hashlib
import hmac
import io
import warnings
from dataclasses import dataclass

from PIL import Image, UnidentifiedImageError
from PIL.Image import DecompressionBombError, DecompressionBombWarning

from app.core.config import Settings

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
FORMAT_TO_MEDIA_TYPE = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"
GIF_MAGICS = (b"GIF87a", b"GIF89a")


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


def api_keys_match(provided: str, expected: str) -> bool:
    """Compare API keys in constant time without leaking length through exceptions."""

    provided_digest = hashlib.sha256(provided.encode("utf-8")).digest()
    expected_digest = hashlib.sha256(expected.encode("utf-8")).digest()
    return hmac.compare_digest(provided_digest, expected_digest)


def detect_image_magic(payload: bytes) -> str | None:
    """Return a format name from magic bytes, or None when unrecognized."""

    if payload.startswith(JPEG_MAGIC):
        return "JPEG"
    if payload.startswith(PNG_MAGIC):
        return "PNG"
    if len(payload) >= 12 and payload[:4] == b"RIFF" and payload[8:12] == b"WEBP":
        return "WEBP"
    if payload.startswith(GIF_MAGICS):
        return "GIF"
    return None


def validate_image_bytes(payload: bytes, settings: Settings) -> ValidatedImage:
    """Validate actual bytes with Pillow and return metadata only."""

    if not payload:
        raise UploadValidationError("Uploaded file is empty.", code="empty_file")
    if len(payload) > settings.max_upload_bytes:
        raise UploadValidationError(
            f"Uploaded file exceeds the {settings.max_upload_bytes} byte limit.",
            code="file_too_large",
        )

    magic_format = detect_image_magic(payload)
    if magic_format is None:
        raise UploadValidationError(
            "Uploaded file is not a recognized image.",
            code="not_an_image",
        )
    if magic_format not in ALLOWED_FORMATS:
        raise UploadValidationError(
            "Only JPEG, PNG, and WebP images are accepted.",
            code="unsupported_format",
        )

    previous_limit = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = settings.max_image_pixels
    width = 0
    height = 0
    image_format = magic_format
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", DecompressionBombWarning)
            try:
                with Image.open(io.BytesIO(payload)) as probe:
                    width, height = probe.size
                    _reject_unsafe_dimensions(width, height, settings)
                    probe.verify()
                with Image.open(io.BytesIO(payload)) as image:
                    width, height = image.size
                    _reject_unsafe_dimensions(width, height, settings)
                    image.load()
                    image_format = (image.format or magic_format).upper()
            except (DecompressionBombError, DecompressionBombWarning) as exc:
                raise UploadValidationError(
                    "Uploaded image exceeds the decompression-bomb pixel limit.",
                    code="decompression_bomb",
                ) from exc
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
    finally:
        Image.MAX_IMAGE_PIXELS = previous_limit

    if image_format not in ALLOWED_FORMATS:
        raise UploadValidationError(
            "Only JPEG, PNG, and WebP images are accepted.",
            code="unsupported_format",
        )
    if image_format != magic_format:
        raise UploadValidationError(
            "Image magic bytes do not match the decoded format.",
            code="magic_mismatch",
        )

    return ValidatedImage(
        sha256=hashlib.sha256(payload).hexdigest(),
        image_format=image_format,
        media_type=FORMAT_TO_MEDIA_TYPE[image_format],
        width=width,
        height=height,
        size_bytes=len(payload),
    )


def _reject_unsafe_dimensions(width: int, height: int, settings: Settings) -> None:
    if width * height > settings.max_image_pixels:
        raise UploadValidationError(
            "Uploaded image exceeds the decompression-bomb pixel limit.",
            code="decompression_bomb",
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
