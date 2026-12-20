"""Shared fixtures for ml package tests."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from PIL import Image


def make_image_bytes(
    *,
    image_format: str = "PNG",
    size: tuple[int, int] = (64, 64),
    color: tuple[int, int, int] = (32, 96, 160),
) -> bytes:
    image = Image.new("RGB", size, color=color)
    buffer = io.BytesIO()
    image.save(buffer, format=image_format)
    return buffer.getvalue()


def write_image(
    path: Path, *, color: tuple[int, int, int], size: tuple[int, int] = (48, 48)
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color=color).save(path)


@pytest.fixture
def png_bytes() -> bytes:
    return make_image_bytes()
