"""Checkpoint verification helpers."""

from __future__ import annotations

from pathlib import Path

import pytest

from ml.checkpoint import resolve_checkpoint_ref, sha256_file, verify_local_checkpoint


def test_verify_local_checkpoint_accepts_keras_suffix(tmp_path: Path) -> None:
    path = tmp_path / "model.keras"
    path.write_bytes(b"not-a-real-model-but-hashable")
    digest = verify_local_checkpoint(path)
    assert digest == sha256_file(path)


def test_verify_rejects_wrong_suffix_and_hash(tmp_path: Path) -> None:
    bad = tmp_path / "model.bin"
    bad.write_bytes(b"abc")
    with pytest.raises(ValueError, match="suffix"):
        verify_local_checkpoint(bad)

    path = tmp_path / "model.h5"
    path.write_bytes(b"abc")
    with pytest.raises(ValueError, match="SHA-256"):
        verify_local_checkpoint(path, expected_sha256="0" * 64)


def test_resolve_prefers_nephroai_model_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NEPHROAI_MODEL_PATH", "/tmp/verified.keras")
    monkeypatch.setenv("MODEL_ARTIFACT_PATH", "/tmp/legacy.h5")
    ref = resolve_checkpoint_ref()
    assert ref.path == Path("/tmp/verified.keras")
    assert ref.source == "local_path"
