"""Preprocessing parity across training, evaluation, and inference."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from ml.preprocessing import (
    IMAGE_SIZE,
    RESCALE,
    preprocess_for_evaluation,
    preprocess_for_inference,
    preprocess_for_training,
    preprocess_image_bytes,
    preprocess_pil_image,
)
from ml.tests.conftest import make_image_bytes


def test_training_evaluation_and_inference_share_rescale(tmp_path: Path) -> None:
    payload = make_image_bytes(size=(80, 90), color=(255, 128, 0))
    image_path = tmp_path / "sample.png"
    image_path.write_bytes(payload)

    training = preprocess_for_training(payload)
    evaluation = preprocess_for_evaluation(image_path)
    inference = preprocess_for_inference(payload)

    assert training.shape == IMAGE_SIZE
    assert evaluation.shape == IMAGE_SIZE
    assert inference.shape == (1, *IMAGE_SIZE)
    np.testing.assert_allclose(training, evaluation, rtol=0, atol=1e-7)
    np.testing.assert_allclose(training, inference[0], rtol=0, atol=1e-7)
    assert float(training.max()) <= 1.0
    assert float(training.min()) >= 0.0


def test_rescale_is_one_over_255() -> None:
    image = Image.new("RGB", (224, 224), color=(255, 0, 51))
    scaled = preprocess_pil_image(image, batch=False)
    assert RESCALE == 1.0 / 255.0
    np.testing.assert_allclose(scaled[0, 0], np.array([1.0, 0.0, 51.0 / 255.0]), atol=1e-6)


def test_unscaled_uint8_values_are_not_returned() -> None:
    payload = make_image_bytes(color=(255, 255, 255))
    tensor = preprocess_image_bytes(payload, batch=False)
    assert tensor.dtype == np.float32
    assert float(tensor.max()) <= 1.0 + 1e-6
    # A missing 1/255 rescale would leave values near 255.
    assert float(tensor.max()) < 2.0
