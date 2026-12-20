"""Checkpoint discovery and verification helpers.

A checkpoint is treated as verified only when the configured path exists, uses a
``.keras`` or ``.h5`` suffix, optionally matches ``NEPHROAI_MODEL_SHA256``, and
can be loaded. Presence on disk is not clinical validation.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

ALLOWED_CHECKPOINT_SUFFIXES = {".keras", ".h5"}


@dataclass(frozen=True)
class CheckpointRef:
    path: Path | None
    mlflow_uri: str | None
    expected_sha256: str | None
    source: str

    @property
    def configured(self) -> bool:
        return self.path is not None or bool(self.mlflow_uri)


def resolve_checkpoint_ref(
    *,
    model_path: str | None = None,
    artifact_path: str | None = None,
    mlflow_model_uri: str | None = None,
    expected_sha256: str | None = None,
) -> CheckpointRef:
    """Resolve checkpoint settings from explicit arguments or the environment."""

    path_value = (
        (model_path or "").strip()
        or os.environ.get("NEPHROAI_MODEL_PATH", "").strip()
        or (artifact_path or "").strip()
        or os.environ.get("MODEL_ARTIFACT_PATH", "").strip()
    )
    uri_value = (
        (mlflow_model_uri or "").strip()
        or os.environ.get("NEPHROAI_MLFLOW_MODEL_URI", "").strip()
    )
    sha_value = (
        (expected_sha256 or "").strip()
        or os.environ.get("NEPHROAI_MODEL_SHA256", "").strip()
        or None
    )
    path = Path(path_value).expanduser() if path_value else None
    source = "none"
    if path is not None:
        source = "local_path"
    elif uri_value:
        source = "mlflow_uri"
    return CheckpointRef(
        path=path,
        mlflow_uri=uri_value or None,
        expected_sha256=sha_value.lower() if sha_value else None,
        source=source,
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_local_checkpoint(path: Path, *, expected_sha256: str | None = None) -> str:
    """Return the SHA-256 digest after verifying suffix, existence, and optional hash."""

    if not path.is_file():
        raise FileNotFoundError(f"Model checkpoint was not found: {path}")
    if path.suffix.lower() not in ALLOWED_CHECKPOINT_SUFFIXES:
        raise ValueError("Verified checkpoints must use a .keras or .h5 suffix.")
    digest = sha256_file(path)
    if expected_sha256 and digest != expected_sha256.lower():
        raise ValueError("Model checkpoint SHA-256 does not match NEPHROAI_MODEL_SHA256.")
    return digest
