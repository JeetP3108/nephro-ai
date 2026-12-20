"""Unified image preprocessing for training, evaluation, and inference.

Every code path resizes to 224×224 RGB and scales pixels by ``1/255.0``.
The legacy Kidney Disease Classification repository trained with
``ImageDataGenerator(rescale=1./255)`` but served predictions without that
rescale. NephroAI keeps a single implementation so that mismatch cannot recur.
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from PIL import Image

INPUT_HEIGHT = 224
INPUT_WIDTH = 224
INPUT_CHANNELS = 3
IMAGE_SIZE = (INPUT_HEIGHT, INPUT_WIDTH, INPUT_CHANNELS)
RESCALE = 1.0 / 255.0
CLASS_NAMES: tuple[str, ...] = ("Normal", "Tumor")


def load_rgb_image(source: bytes | Path | str | Image.Image) -> Image.Image:
    """Decode an image source to RGB without writing files to disk."""

    if isinstance(source, Image.Image):
        image = source
    elif isinstance(source, (bytes, bytearray)):
        image = Image.open(io.BytesIO(bytes(source)))
        image.load()
    else:
        image = Image.open(Path(source))
        image.load()
    return image.convert("RGB")


def resize_rgb(image: Image.Image) -> Image.Image:
    """Resize an RGB image to the model input size."""

    rgb = image.convert("RGB")
    if rgb.size == (INPUT_WIDTH, INPUT_HEIGHT):
        return rgb
    return rgb.resize((INPUT_WIDTH, INPUT_HEIGHT), Image.Resampling.BILINEAR)


def image_to_uint8_array(image: Image.Image) -> np.ndarray:
    """Return an ``H×W×3`` uint8 RGB array at the model input size."""

    resized = resize_rgb(image)
    array = np.asarray(resized, dtype=np.uint8)
    if array.ndim != 3 or array.shape != IMAGE_SIZE:
        raise ValueError(f"Expected RGB array with shape {IMAGE_SIZE}, got {array.shape}.")
    return array


def scale_pixels(uint8_batch_or_image: np.ndarray) -> np.ndarray:
    """Apply the shared ``1/255.0`` rescale used at training and serving time."""

    return uint8_batch_or_image.astype(np.float32) * RESCALE


def preprocess_pil_image(image: Image.Image, *, batch: bool = True) -> np.ndarray:
    """Resize, convert to RGB, and rescale a Pillow image.

    Returns a float32 tensor in ``[0, 1]``. When ``batch`` is true the shape is
    ``(1, 224, 224, 3)``; otherwise ``(224, 224, 3)``.
    """

    scaled = scale_pixels(image_to_uint8_array(image))
    if batch:
        return np.expand_dims(scaled, axis=0)
    return scaled


def preprocess_image_bytes(image_bytes: bytes, *, batch: bool = True) -> np.ndarray:
    """Preprocess in-memory image bytes. Raw bytes are never written to disk."""

    with Image.open(io.BytesIO(image_bytes)) as image:
        image.load()
        return preprocess_pil_image(image, batch=batch)


def preprocess_image_path(path: Path | str, *, batch: bool = True) -> np.ndarray:
    """Preprocess an image file using the same resize and rescale as inference."""

    with Image.open(Path(path)) as image:
        image.load()
        return preprocess_pil_image(image, batch=batch)


def preprocess_for_training(image: Image.Image | bytes | Path | str) -> np.ndarray:
    """Training entry point. Identical to evaluation and inference preprocessing."""

    if isinstance(image, Image.Image):
        return preprocess_pil_image(image, batch=False)
    if isinstance(image, (bytes, bytearray)):
        return preprocess_image_bytes(bytes(image), batch=False)
    return preprocess_image_path(image, batch=False)


def preprocess_for_evaluation(image: Image.Image | bytes | Path | str) -> np.ndarray:
    """Evaluation entry point. Identical to training and inference preprocessing."""

    return preprocess_for_training(image)


def preprocess_for_inference(image_bytes: bytes) -> np.ndarray:
    """Inference entry point. Returns a batched float32 tensor."""

    return preprocess_image_bytes(image_bytes, batch=True)


def display_rgb_uint8(image_bytes: bytes) -> np.ndarray:
    """Return the resized uint8 RGB image used as the Grad-CAM overlay base."""

    with Image.open(io.BytesIO(image_bytes)) as image:
        image.load()
        return image_to_uint8_array(image)
