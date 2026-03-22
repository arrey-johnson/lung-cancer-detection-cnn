"""Paths and hyperparameters. Override via environment variables where noted."""
from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = REPO_ROOT / "data"
IMAGES_DIR = Path(os.environ.get("LUNG_CT_IMAGES_DIR", DATA_DIR / "images"))
# Split-folder dataset root: defaults to data/images, or data/images/xrays if that layout exists.
LABELS_CSV = Path(os.environ.get("LUNG_CT_LABELS_CSV", DATA_DIR / "labels.csv"))
MODELS_DIR = REPO_ROOT / "models"
MODEL_PATH = Path(os.environ.get("LUNG_CT_MODEL_PATH", MODELS_DIR / "best_model.keras"))
HISTORY_PATH = MODELS_DIR / "training_history.json"
THRESHOLD_JSON_PATH = Path(
    os.environ.get("LUNG_CT_THRESHOLD_JSON", MODELS_DIR / "cancer_threshold.json")
)

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 32
EPOCHS = 50
LEARNING_RATE = 1e-3
RANDOM_SEED = 42
# AdamW L2-style decay on weights (helps generalization). Set LUNG_CT_WEIGHT_DECAY=0 to disable.
WEIGHT_DECAY = float(os.environ.get("LUNG_CT_WEIGHT_DECAY", "1e-4") or 0)

# Stratified splits
TEST_SIZE = 0.2
VALIDATION_SPLIT = 0.2  # fraction of (train+val pool) after test is removed

# Binary: positive class = cancer (label 1)
POSITIVE_LABEL_ALIASES = frozenset({"cancer", "malignant", "1", "true", "yes"})
NEGATIVE_LABEL_ALIASES = frozenset({"normal", "non-cancer", "noncancer", "benign", "0", "false", "no"})

DISPLAY_POSITIVE = "Cancer"
DISPLAY_NEGATIVE = "Normal"

# Legacy binary folders (chest-X-ray style):
POSITIVE_DIR_NAME = "CANCEROUS"
NEGATIVE_DIR_NAME = "NORMAL"
# Lung-scan / multi-subtype layout: folder name -> binary label 0 = negative
NEGATIVE_CLASS_DIR_NAMES = frozenset({"normal"})


def use_class_weights() -> bool:
    """Inverse-frequency weights in training help when 'normal' is under-represented."""
    v = os.environ.get("LUNG_CT_NO_CLASS_WEIGHT", "").strip().lower()
    return v not in ("1", "true", "yes", "on")


def use_training_augmentation() -> bool:
    """Random flip / rotation / zoom during training only (layers are identity at inference)."""
    v = os.environ.get("LUNG_CT_NO_AUGMENTATION", "").strip().lower()
    return v not in ("1", "true", "yes", "on")


def cancer_probability_threshold() -> float:
    """
    Scores >= this value are labeled Cancer. Default 0.5, or from cancer_threshold.json
    written at end of training (tuned on validation for balanced accuracy), unless
    LUNG_CT_CANCER_THRESHOLD is set.
    """
    env = os.environ.get("LUNG_CT_CANCER_THRESHOLD", "").strip()
    if env:
        return float(env)
    p = THRESHOLD_JSON_PATH
    if p.is_file():
        import json

        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            return float(data["cancer_probability_threshold"])
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return 0.5


def has_split_folder_layout(root: Path) -> bool:
    """True if root has train/, test/, and val/ or valid/."""
    if not root.is_dir():
        return False
    train = root / "train"
    test = root / "test"
    val_a = root / "val"
    val_b = root / "valid"
    return train.is_dir() and test.is_dir() and (val_a.is_dir() or val_b.is_dir())


def dataset_split_root() -> Path:
    """Root containing train/, test/, and val/ or valid/."""
    env = os.environ.get("LUNG_CT_DATASET_DIR")
    if env:
        return Path(env).expanduser().resolve()
    xrays = IMAGES_DIR / "xrays"
    if has_split_folder_layout(xrays):
        return xrays.resolve()
    return IMAGES_DIR.resolve()
