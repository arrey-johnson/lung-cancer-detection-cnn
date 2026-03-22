"""Train CNN; save best checkpoint and training history."""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import tensorflow as tf
from tensorflow import keras

from src import config
from src.model import build_model, compile_model
from src.preprocessing import prepare_for_training

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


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
    model_path = model_path or config.MODEL_PATH
    history_path = history_path or config.HISTORY_PATH
    model_path.parent.mkdir(parents=True, exist_ok=True)

    callbacks = [
        keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=8,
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

    history = model.fit(
        x_train,
        y_train,
        validation_data=(x_val, y_val),
        batch_size=config.BATCH_SIZE,
        epochs=config.EPOCHS,
        callbacks=callbacks,
        verbose=1,
    )

    # EarlyStopping restores best weights in memory; persist that snapshot.
    model.save(str(model_path))

    hist_dict = _history_to_jsonable(history)
    hist_dict["test_set_size"] = int(len(y_test))
    hist_dict["train_size"] = int(len(y_train))
    hist_dict["val_size"] = int(len(y_val))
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
