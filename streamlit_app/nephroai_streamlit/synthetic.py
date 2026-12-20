"""In-memory synthetic research test patterns. Never written to disk."""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageDraw

SAMPLE_SIZE = 224


@dataclass(frozen=True)
class SyntheticSample:
    id: str
    label: str
    description: str


SYNTHETIC_SAMPLES: tuple[SyntheticSample, ...] = (
    SyntheticSample(
        id="uniform-gray",
        label="Uniform gray field",
        description="Flat 224×224 grayscale synthetic test pattern.",
    ),
    SyntheticSample(
        id="checkerboard",
        label="High-contrast checker",
        description="Synthetic checkerboard used only to exercise the upload path.",
    ),
    SyntheticSample(
        id="radial-disk",
        label="Radial gradient disk",
        description="Synthetic radial pattern. Not a CT scan and not a clinical image.",
    ),
)


def sample_by_id(sample_id: str) -> SyntheticSample:
    for sample in SYNTHETIC_SAMPLES:
        if sample.id == sample_id:
            return sample
    raise KeyError(f"Unknown synthetic sample: {sample_id}")


def create_synthetic_png_bytes(sample_id: str, *, size: int = SAMPLE_SIZE) -> bytes:
    """Generate a PNG test pattern in memory."""

    image = Image.new("RGB", (size, size), color=(138, 155, 170))
    if sample_id == "checkerboard":
        draw = ImageDraw.Draw(image)
        cell = 16
        for y in range(0, size, cell):
            for x in range(0, size, cell):
                dark = ((x // cell) + (y // cell)) % 2 == 0
                fill = (24, 53, 74) if dark else (214, 228, 239)
                draw.rectangle((x, y, x + cell - 1, y + cell - 1), fill=fill)
    elif sample_id == "radial-disk":
        pixels = image.load()
        assert pixels is not None
        center = (size - 1) / 2
        max_radius = (center**2 + center**2) ** 0.5
        for y in range(size):
            for x in range(size):
                radius = ((x - center) ** 2 + (y - center) ** 2) ** 0.5 / max_radius
                pixels[x, y] = _lerp_radial(radius)
    elif sample_id != "uniform-gray":
        raise KeyError(f"Unknown synthetic sample: {sample_id}")

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _lerp_radial(radius: float) -> tuple[int, int, int]:
    stops = (
        (0.0, (245, 247, 250)),
        (0.55, (66, 108, 148)),
        (1.0, (24, 53, 74)),
    )
    clamped = min(max(radius, 0.0), 1.0)
    for index in range(len(stops) - 1):
        start_t, start_color = stops[index]
        end_t, end_color = stops[index + 1]
        if clamped <= end_t or index == len(stops) - 2:
            span = end_t - start_t or 1.0
            weight = (clamped - start_t) / span
            return tuple(
                int(start_color[channel] + (end_color[channel] - start_color[channel]) * weight)
                for channel in range(3)
            )  # type: ignore[return-value]
    return stops[-1][1]
