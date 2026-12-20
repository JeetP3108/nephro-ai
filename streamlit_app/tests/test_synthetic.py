"""Synthetic samples must be generated in memory and stay valid images."""

from io import BytesIO

from nephroai_streamlit.synthetic import SYNTHETIC_SAMPLES, create_synthetic_png_bytes
from nephroai_streamlit.validation import validate_image_bytes
from PIL import Image


def test_synthetic_samples_are_valid_png() -> None:
    for sample in SYNTHETIC_SAMPLES:
        payload = create_synthetic_png_bytes(sample.id)
        check = validate_image_bytes(payload, declared_type="image/png")
        assert check.ok is True
        assert check.width == 224
        assert check.height == 224
        with Image.open(BytesIO(payload)) as image:
            assert image.format == "PNG"


def test_synthetic_patterns_are_distinct() -> None:
    payloads = {sample.id: create_synthetic_png_bytes(sample.id) for sample in SYNTHETIC_SAMPLES}
    assert len(set(payloads.values())) == len(SYNTHETIC_SAMPLES)
