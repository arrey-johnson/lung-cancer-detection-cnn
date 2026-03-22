"""Binary CNN for 224x224 RGB input."""
from __future__ import annotations

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

from src import config


def _augment_layers() -> keras.Sequential:
    """Mild geometric jitter; inactive during inference (Keras passes inputs through)."""
    return keras.Sequential(
        [
            layers.RandomFlip("horizontal", name="aug_flip"),
            # factor is fraction of 2π (~0.02 → ±7°)
            layers.RandomRotation(0.02, fill_mode="reflect", name="aug_rot"),
            layers.RandomZoom((-0.05, 0.05), fill_mode="reflect", name="aug_zoom"),
        ],
        name="data_augmentation",
    )


def build_model(image_size: tuple[int, int] | None = None) -> keras.Model:
    h, w = image_size or config.IMAGE_SIZE
    inputs = keras.Input(shape=(h, w, 3))

    x = inputs
    if config.use_training_augmentation():
        x = _augment_layers()(x)

    x = layers.Conv2D(32, 3, padding="same", activation="relu")(x)
    x = layers.BatchNormalization()(x)
    x = layers.MaxPooling2D(2)(x)
    x = layers.Dropout(0.25)(x)

    x = layers.Conv2D(64, 3, padding="same", activation="relu")(x)
    x = layers.BatchNormalization()(x)
    x = layers.MaxPooling2D(2)(x)
    x = layers.Dropout(0.25)(x)

    x = layers.Conv2D(128, 3, padding="same", activation="relu")(x)
    x = layers.BatchNormalization()(x)
    x = layers.MaxPooling2D(2)(x)
    x = layers.Dropout(0.25)(x)

    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dense(128, activation="relu")(x)
    x = layers.Dropout(0.5)(x)
    outputs = layers.Dense(1, activation="sigmoid")(x)

    return keras.Model(inputs, outputs, name="lung_ct_binary_cnn")


def compile_model(model: keras.Model, learning_rate: float | None = None) -> keras.Model:
    lr = learning_rate if learning_rate is not None else config.LEARNING_RATE
    wd = config.WEIGHT_DECAY
    if wd > 0:
        optimizer = keras.optimizers.AdamW(learning_rate=lr, weight_decay=wd)
    else:
        optimizer = keras.optimizers.Adam(learning_rate=lr)
    model.compile(
        optimizer=optimizer,
        loss="binary_crossentropy",
        metrics=["accuracy", keras.metrics.AUC(name="auc")],
    )
    return model
