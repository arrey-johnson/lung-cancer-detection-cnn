"""Evaluate saved model on held-out test set; print metrics and overfit hints."""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import numpy as np
from sklearn.metrics import balanced_accuracy_score, classification_report, confusion_matrix
from tensorflow import keras

from src import config
from src.preprocessing import prepare_for_training

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def summarize_overfitting(history_path: Path) -> None:
    if not history_path.is_file():
        logger.info("No history file at %s — skip overfitting summary.", history_path)
        return
    with open(history_path, encoding="utf-8") as f:
        h = json.load(f)
    acc = h.get("accuracy", [])
    val_acc = h.get("val_accuracy", [])
    loss = h.get("loss", [])
    val_loss = h.get("val_loss", [])
    if not acc or not val_acc:
        return
    final_gap_acc = acc[-1] - val_acc[-1]
    final_gap_loss = (val_loss[-1] - loss[-1]) if val_loss and loss else 0.0
    best_val_loss_epoch = int(np.argmin(val_loss)) + 1 if val_loss else 0
    logger.info(
        "Overfit hints: final train_acc - val_acc = %.4f; val_loss - train_loss = %.4f; best val_loss at epoch %s",
        final_gap_acc,
        final_gap_loss,
        best_val_loss_epoch,
    )


def evaluate(
    model_path: Path | None = None,
    history_path: Path | None = None,
) -> dict:
    model_path = model_path or config.MODEL_PATH
    history_path = history_path or config.HISTORY_PATH

    if not model_path.is_file():
        raise FileNotFoundError(f"Model not found: {model_path}")

    (_, _), (_, _), (x_test, y_test), _ = prepare_for_training()
    model = keras.models.load_model(str(model_path))

    probs = model.predict(x_test, batch_size=config.BATCH_SIZE, verbose=0)
    probs = np.asarray(probs).reshape(-1)
    t = config.cancer_probability_threshold()
    logger.info("Using cancer_probability_threshold=%.4f for predictions", t)
    y_pred = (probs >= t).astype(np.int32)
    y_true = y_test.astype(np.int32)

    acc = float(np.mean(y_pred == y_true))
    bal_acc = float(balanced_accuracy_score(y_true, y_pred))
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    report = classification_report(
        y_true,
        y_pred,
        labels=[0, 1],
        target_names=[config.DISPLAY_NEGATIVE, config.DISPLAY_POSITIVE],
        digits=4,
    )

    logger.info("Test accuracy: %.4f", acc)
    logger.info("Test balanced accuracy: %.4f", bal_acc)
    logger.info("Confusion matrix [rows=true 0,1 / cols=pred 0,1]:\n%s", cm)
    logger.info("Classification report:\n%s", report)
    summarize_overfitting(history_path)

    return {
        "test_accuracy": acc,
        "test_balanced_accuracy": bal_acc,
        "confusion_matrix": cm.tolist(),
        "classification_report": report,
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Evaluate lung CT binary CNN on test set.")
    p.add_argument("--model-path", type=Path, default=None)
    p.add_argument("--history-path", type=Path, default=None)
    args = p.parse_args()
    evaluate(model_path=args.model_path, history_path=args.history_path)


if __name__ == "__main__":
    main()
