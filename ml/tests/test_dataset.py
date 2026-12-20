"""Held-out folder loading and provenance hashing."""

from __future__ import annotations

from pathlib import Path

import pytest

from ml.dataset import load_held_out_folder
from ml.tests.conftest import write_image


def test_load_held_out_folder_hashes_provenance(tmp_path: Path) -> None:
    write_image(tmp_path / "Normal" / "n1.png", color=(10, 20, 30))
    write_image(tmp_path / "Tumor" / "t1.png", color=(200, 10, 10))
    write_image(tmp_path / "Tumor" / "t2.png", color=(180, 20, 20))

    dataset = load_held_out_folder(tmp_path)
    assert dataset.sample_count == 3
    assert dataset.class_counts == {"Normal": 1, "Tumor": 2}
    assert len(dataset.dataset_sha256) == 64
    again = load_held_out_folder(tmp_path)
    assert again.dataset_sha256 == dataset.dataset_sha256


def test_missing_class_folder_is_an_error(tmp_path: Path) -> None:
    write_image(tmp_path / "Normal" / "n1.png", color=(1, 2, 3))
    with pytest.raises(FileNotFoundError, match="Tumor"):
        load_held_out_folder(tmp_path)
