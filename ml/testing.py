"""Tiny convolutional checkpoints for tests. Not a trained clinical model."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ml.preprocessing import CLASS_NAMES, INPUT_CHANNELS, INPUT_HEIGHT, INPUT_WIDTH


def build_tiny_conv_classifier(*, seed: int = 7) -> Any:
    """Return an untrained 224×224×3 conv net with a 2-class softmax head."""

    import tensorflow as tf

    tf.keras.utils.set_random_seed(seed)
    inputs = tf.keras.Input(shape=(INPUT_HEIGHT, INPUT_WIDTH, INPUT_CHANNELS), name="image")
    x = tf.keras.layers.Conv2D(
        4, 3, activation="relu", padding="same", name="conv_features"
    )(inputs)
    x = tf.keras.layers.MaxPooling2D(pool_size=4, name="pool")(x)
    x = tf.keras.layers.Conv2D(8, 3, activation="relu", padding="same", name="last_conv")(x)
    x = tf.keras.layers.GlobalAveragePooling2D(name="gap")(x)
    outputs = tf.keras.layers.Dense(len(CLASS_NAMES), activation="softmax", name="predictions")(x)
    model = tf.keras.Model(inputs=inputs, outputs=outputs, name="tiny_conv_classifier")
    model.compile(optimizer="sgd", loss="categorical_crossentropy", metrics=["accuracy"])
    return model


def save_tiny_checkpoint(path: Path | str, *, seed: int = 7) -> Path:
    checkpoint = Path(path)
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    model = build_tiny_conv_classifier(seed=seed)
    model.save(checkpoint)
    return checkpoint
