"""Load trained model and score a single image path."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import numpy as np

from src import config
from src.preprocessing import load_image_tensor


def load_predictor(model_path: Path | None = None) -> Any:
    from tensorflow import keras

    path = model_path or config.MODEL_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Model not found: {path}")
    return keras.models.load_model(str(path))


def predict_image(
    image_path: Path,
    model: Any | None = None,
    model_path: Path | None = None,
) -> dict:
    """
    Returns JSON-serializable dict:
      label: Cancer | Normal
      probability_cancer: float in [0, 1]
    """
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(f"Image not found: {path}")

    x = load_image_tensor(path)
    if x is None:
        raise ValueError(f"Could not read or decode image: {path}")

    m = model or load_predictor(model_path)
    batch = np.expand_dims(x, axis=0)
    prob = float(np.squeeze(m.predict(batch, verbose=0)))
    t = config.cancer_probability_threshold()
    label = config.DISPLAY_POSITIVE if prob >= t else config.DISPLAY_NEGATIVE
    return {
        "label": label,
        "probability_cancer": prob,
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Predict single image.")
    p.add_argument("image_path", type=Path)
    p.add_argument("--model-path", type=Path, default=None)
    args = p.parse_args()
    out = predict_image(args.image_path, model_path=args.model_path)
    print(out)


if __name__ == "__main__":
    main()
