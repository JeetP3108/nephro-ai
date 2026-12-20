"""Grad-CAM is computed from a real convolutional graph and never invented."""

from __future__ import annotations

import base64
from pathlib import Path

import pytest

from ml.gradcam import GRADCAM_UNAVAILABLE_NOTICE, compute_gradcam, find_last_conv_layer
from ml.tests.conftest import make_image_bytes

tf = pytest.importorskip("tensorflow")


def test_find_last_conv_layer_and_compute_overlay() -> None:
    from ml.testing import build_tiny_conv_classifier

    model = build_tiny_conv_classifier()
    layer = find_last_conv_layer(model)
    assert layer is not None
    assert layer.name == "last_conv"

    result = compute_gradcam(
        model,
        make_image_bytes(size=(64, 64), color=(40, 80, 120)),
        class_names=("Normal", "Tumor"),
    )
    overlay = base64.b64decode(result.overlay_png_base64)
    heatmap = base64.b64decode(result.heatmap_png_base64)
    assert overlay.startswith(b"\x89PNG")
    assert heatmap.startswith(b"\x89PNG")
    assert result.target_layer == "last_conv"
    assert result.target_class in {"Normal", "Tumor"}


def test_gradcam_does_not_write_overlays_to_disk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ml.testing import build_tiny_conv_classifier

    monkeypatch.chdir(tmp_path)
    model = build_tiny_conv_classifier()
    compute_gradcam(
        model,
        make_image_bytes(),
        class_names=("Normal", "Tumor"),
    )
    leftovers = [path for path in tmp_path.rglob("*") if path.is_file()]
    assert leftovers == []


def test_demo_notice_states_gradcam_is_never_fabricated() -> None:
    assert "never fabricated" in GRADCAM_UNAVAILABLE_NOTICE
    assert "Demo Mode" in GRADCAM_UNAVAILABLE_NOTICE
    _ = tf
