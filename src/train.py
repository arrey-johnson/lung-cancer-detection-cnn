"""Train CNN; save best checkpoint and training history."""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import numpy as np
import tensorflow as tf
from tensorflow import keras
from sklearn.metrics import balanced_accuracy_score
from sklearn.utils.class_weight import compute_class_weight

from src import config
from src.model import build_model, compile_model
from src.preprocessing import prepare_for_training

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _tune_threshold(y_true: np.ndarray, probs: np.ndarray) -> tuple[float, float]:
    """Threshold that maximizes balanced accuracy (helps minority 'normal' class)."""
    y_true = np.asarray(y_true).astype(np.int32)
    probs = np.asarray(probs).reshape(-1)
    best_t, best_ba = 0.5, -1.0
    for t in np.linspace(0.02, 0.98, 97):
        pred = (probs >= t).astype(np.int32)
        ba = balanced_accuracy_score(y_true, pred)
        if ba > best_ba:
            best_ba = ba
            best_t = float(t)
    return best_t, float(best_ba)


def _history_to_jsonable(history: keras.callbacks.History) -> dict:
    out = {}
    for k, v in history.history.items():
        out[k] = [float(x) for x in v]
    return out


def train(
    model_path: Path | None = None,
    history_path: Path | None = None,
) -> keras.callbacks.History:
    tf.keras.utils.set_random_seed(config.RANDOM_SEED)

    (x_train, y_train), (x_val, y_val), (x_test, y_test), loaded = prepare_for_training()
    logger.info(
        "Loaded: train=%s val=%s test=%s skipped_files=%s",
        len(y_train),
        len(y_val),
        len(y_test),
        len(loaded.skipped_paths),
    )

    model = compile_model(build_model())
    logger.info(
        "Optimizer: %s | augmentation=%s | weight_decay=%s",
        type(model.optimizer).__name__,
        config.use_training_augmentation(),
        float(config.WEIGHT_DECAY),
    )
    model_path = model_path or config.MODEL_PATH
    history_path = history_path or config.HISTORY_PATH
    model_path.parent.mkdir(parents=True, exist_ok=True)

    callbacks = [
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=4,
            min_lr=1e-6,
            verbose=1,
        ),
        keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=10,
            restore_best_weights=True,
            verbose=1,
        ),
        keras.callbacks.ModelCheckpoint(
            filepath=str(model_path),
            monitor="val_loss",
            save_best_only=True,
            verbose=1,
        ),
    ]

    fit_kw: dict = {
        "batch_size": config.BATCH_SIZE,
        "epochs": config.EPOCHS,
        "callbacks": callbacks,
        "verbose": 1,
    }
    if config.use_class_weights():
        cw = compute_class_weight(
            "balanced",
            classes=np.array([0, 1]),
            y=np.asarray(y_train),
        )
        fit_kw["class_weight"] = {0: float(cw[0]), 1: float(cw[1])}
        logger.info(
            "Using class_weight (inverse frequency): normal(0)=%.4f cancer(1)=%.4f",
            fit_kw["class_weight"][0],
            fit_kw["class_weight"][1],
        )
    else:
        logger.info("Class weights disabled (LUNG_CT_NO_CLASS_WEIGHT set).")

    history = model.fit(
        x_train,
        y_train,
        validation_data=(x_val, y_val),
        **fit_kw,
    )

    # EarlyStopping restores best weights in memory; persist that snapshot.
    val_probs = np.asarray(model.predict(x_val, batch_size=config.BATCH_SIZE, verbose=0)).reshape(
        -1
    )
    thresh, val_ba = _tune_threshold(y_val, val_probs)
    threshold_path = config.THRESHOLD_JSON_PATH
    threshold_path.parent.mkdir(parents=True, exist_ok=True)
    with open(threshold_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "cancer_probability_threshold": thresh,
                "val_balanced_accuracy_at_threshold": val_ba,
            },
            f,
            indent=2,
        )
    logger.info(
        "Wrote %s — cancer_probability_threshold=%.4f (val balanced accuracy=%.4f)",
        threshold_path,
        thresh,
        val_ba,
    )

    model.save(str(model_path))

    hist_dict = _history_to_jsonable(history)
    hist_dict["test_set_size"] = int(len(y_test))
    hist_dict["train_size"] = int(len(y_train))
    hist_dict["val_size"] = int(len(y_val))
    hist_dict["cancer_probability_threshold"] = thresh
    hist_dict["val_balanced_accuracy_at_threshold"] = val_ba
    if "class_weight" in fit_kw:
        hist_dict["class_weight"] = {str(k): float(v) for k, v in fit_kw["class_weight"].items()}
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(hist_dict, f, indent=2)
    logger.info("Wrote history to %s", history_path)

    return history


def main() -> None:
    p = argparse.ArgumentParser(description="Train lung CT binary CNN.")
    p.add_argument("--model-path", type=Path, default=None)
    p.add_argument("--history-path", type=Path, default=None)
    args = p.parse_args()
    train(model_path=args.model_path, history_path=args.history_path)


if __name__ == "__main__":
    main()
