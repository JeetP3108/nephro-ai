"""Held-out folder loading and dataset provenance hashing."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from ml.preprocessing import CLASS_NAMES

ALLOWED_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


@dataclass(frozen=True)
class LabeledImage:
    path: Path
    label: str
    sha256: str


@dataclass(frozen=True)
class HeldOutDataset:
    root: Path
    samples: tuple[LabeledImage, ...]
    labels: tuple[str, ...]
    dataset_sha256: str
    class_counts: dict[str, int]

    @property
    def sample_count(self) -> int:
        return len(self.samples)


def load_held_out_folder(
    root: Path | str,
    *,
    labels: tuple[str, ...] = CLASS_NAMES,
) -> HeldOutDataset:
    """Load ``Normal/`` and ``Tumor/`` images from a labeled held-out folder."""

    dataset_root = Path(root).expanduser().resolve()
    if not dataset_root.is_dir():
        raise FileNotFoundError(f"Held-out dataset folder does not exist: {dataset_root}")

    samples: list[LabeledImage] = []
    class_counts: dict[str, int] = {label: 0 for label in labels}
    hasher = hashlib.sha256()
    hasher.update(str(dataset_root.name).encode("utf-8"))

    for label in labels:
        class_dir = _resolve_class_dir(dataset_root, label)
        if class_dir is None:
            raise FileNotFoundError(
                f"Held-out dataset is missing the '{label}' class folder under {dataset_root}."
            )
        files = sorted(
            path
            for path in class_dir.iterdir()
            if path.is_file() and path.suffix.lower() in ALLOWED_SUFFIXES
        )
        if not files:
            raise ValueError(f"Class folder '{class_dir}' contains no JPEG, PNG, or WebP images.")
        for path in files:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            samples.append(LabeledImage(path=path, label=label, sha256=digest))
            class_counts[label] += 1
            hasher.update(label.encode("utf-8"))
            hasher.update(path.name.encode("utf-8"))
            hasher.update(digest.encode("utf-8"))

    if not samples:
        raise ValueError(f"No labeled images were found under {dataset_root}.")

    return HeldOutDataset(
        root=dataset_root,
        samples=tuple(samples),
        labels=labels,
        dataset_sha256=hasher.hexdigest(),
        class_counts=class_counts,
    )


def _resolve_class_dir(root: Path, label: str) -> Path | None:
    direct = root / label
    if direct.is_dir():
        return direct
    lowered = label.lower()
    for child in root.iterdir():
        if child.is_dir() and child.name.lower() == lowered:
            return child
    return None
