"""Load and preprocess data from split folders or CSV manifest."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from sklearn.model_selection import train_test_split
import pandas as pd

from src import config

logger = logging.getLogger(__name__)


def _normalize_label(raw: str | int | float) -> int:
    s = str(raw).strip().lower()
    if s in config.POSITIVE_LABEL_ALIASES:
        return 1
    if s in config.NEGATIVE_LABEL_ALIASES:
        return 0
    try:
        v = int(float(s))
        if v in (0, 1):
            return v
    except ValueError:
        pass
    raise ValueError(f"Unknown label value: {raw!r}. Use cancer/normal or 0/1.")


def load_labels_csv(csv_path: Path, images_root: Path) -> pd.DataFrame:
    """Expect columns: relative_path (or path), label."""
    df = pd.read_csv(csv_path)
    df.columns = [c.strip().lower() for c in df.columns]
    path_col = "relative_path" if "relative_path" in df.columns else "path"
    if path_col not in df.columns:
        raise ValueError("labels.csv must have a 'relative_path' or 'path' column.")
    if "label" not in df.columns:
        raise ValueError("labels.csv must have a 'label' column.")
    rows = []
    for _, row in df.iterrows():
        rel = str(row[path_col]).strip()
        label_raw = row["label"]
        try:
            y = _normalize_label(label_raw)
        except ValueError as e:
            logger.warning("Skipping row with bad label: %s — %s", rel, e)
            continue
        full = (images_root / rel).resolve() if not Path(rel).is_absolute() else Path(rel)
        rows.append({"path": full, "label": y})
    return pd.DataFrame(rows)


def read_image_bgr(path: Path) -> np.ndarray | None:
    arr = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if arr is not None:
        if arr.ndim == 2:
            arr = cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
        elif arr.shape[2] == 4:
            arr = cv2.cvtColor(arr, cv2.COLOR_BGRA2BGR)
        return arr
    try:
        from PIL import Image

        with Image.open(path) as im:
            im = im.convert("RGB")
            rgb = np.asarray(im, dtype=np.uint8)
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    except Exception:
        return None


def preprocess_bgr_to_model_input(bgr: np.ndarray) -> np.ndarray:
    h, w = config.IMAGE_SIZE
    resized = cv2.resize(bgr, (w, h), interpolation=cv2.INTER_AREA)
    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    x = rgb.astype(np.float32) / 255.0
    return x


def load_image_tensor(path: Path) -> np.ndarray | None:
    bgr = read_image_bgr(path)
    if bgr is None:
        return None
    return preprocess_bgr_to_model_input(bgr)


@dataclass
class LoadedDataset:
    x: np.ndarray
    y: np.ndarray
    skipped_paths: list[Path]


def build_arrays_from_manifest(
    df: pd.DataFrame,
) -> LoadedDataset:
    xs: list[np.ndarray] = []
    ys: list[int] = []
    skipped: list[Path] = []
    for _, row in df.iterrows():
        p: Path = row["path"]
        y = int(row["label"])
        if not p.is_file():
            logger.warning("Missing file, skipping: %s", p)
            skipped.append(p)
            continue
        x = load_image_tensor(p)
        if x is None:
            logger.warning("Unreadable or corrupt image, skipping: %s", p)
            skipped.append(p)
            continue
        xs.append(x)
        ys.append(y)
    if not xs:
        raise RuntimeError("No valid images loaded. Check paths and labels.csv.")
    return LoadedDataset(
        x=np.stack(xs, axis=0),
        y=np.array(ys, dtype=np.int32),
        skipped_paths=skipped,
    )


_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}


def _class_dir_label(dirname: str) -> int:
    """Map class folder name to binary label (1 = cancer, 0 = normal)."""
    key = dirname.strip().lower()
    if key == config.NEGATIVE_DIR_NAME.lower():
        return 0
    if key == config.POSITIVE_DIR_NAME.lower():
        return 1
    if key in {n.lower() for n in config.NEGATIVE_CLASS_DIR_NAMES}:
        return 0
    return 1


def _iter_split_image_rows(split_root: Path) -> list[dict]:
    rows: list[dict] = []
    if not split_root.is_dir():
        return rows
    for class_dir in sorted(split_root.iterdir()):
        if not class_dir.is_dir() or class_dir.name.startswith("."):
            continue
        y = _class_dir_label(class_dir.name)
        for p in sorted(class_dir.rglob("*")):
            if p.is_file() and p.suffix.lower() in _IMAGE_SUFFIXES:
                rows.append({"path": p, "label": y})
    return rows


def _build_arrays_from_split_dir(split_root: Path) -> LoadedDataset:
    rows = _iter_split_image_rows(split_root)
    if not rows:
        raise RuntimeError(
            f"No image files found under class folders in: {split_root}. "
            "Expected subfolders (e.g. normal/, adenocarcinoma/) with .png/.jpg/.jpeg images."
        )
    df = pd.DataFrame(rows)
    return build_arrays_from_manifest(df)


def _val_split_path(root: Path) -> Path:
    val = root / "val"
    if val.is_dir():
        return val
    return root / "valid"


def _split_has_any_images(split_root: Path) -> bool:
    return bool(_iter_split_image_rows(split_root))


def _val_from_train_split(
    train: LoadedDataset,
    val_fraction: float,
    seed: int,
) -> tuple[LoadedDataset, LoadedDataset]:
    x_tr, x_va, y_tr, y_va = train_test_split(
        train.x,
        train.y,
        test_size=val_fraction,
        stratify=train.y,
        random_state=seed,
        shuffle=True,
    )
    return (
        LoadedDataset(x=x_tr, y=y_tr, skipped_paths=list(train.skipped_paths)),
        LoadedDataset(x=x_va, y=y_va, skipped_paths=[]),
    )


def stratified_train_test_split(
    x: np.ndarray,
    y: np.ndarray,
    test_size: float,
    seed: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    return train_test_split(
        x,
        y,
        test_size=test_size,
        stratify=y,
        random_state=seed,
        shuffle=True,
    )


def prepare_for_training(
    csv_path: Path | None = None,
    images_root: Path | None = None,
    test_size: float | None = None,
    seed: int | None = None,
) -> tuple[
    tuple[np.ndarray, np.ndarray],
    tuple[np.ndarray, np.ndarray],
    tuple[np.ndarray, np.ndarray],
    LoadedDataset,
]:
    """
    Returns:
      (x_train, y_train), (x_val, y_val), (x_test, y_test), loaded_meta
    Test set is held out for final evaluation only.
    """
    csv_path = csv_path or config.LABELS_CSV
    images_root = images_root or config.IMAGES_DIR
    test_size = test_size if test_size is not None else config.TEST_SIZE
    seed = seed if seed is not None else config.RANDOM_SEED

    split_root = config.dataset_split_root()
    if config.has_split_folder_layout(split_root):
        train_path = split_root / "train"
        test_path = split_root / "test"
        val_path = _val_split_path(split_root)

        if not _split_has_any_images(train_path):
            raise RuntimeError(
                f"Train split has no images under class folders: {train_path}. "
                "Populate train/<class>/ with lung scan images (same layout as test)."
            )

        train_loaded = _build_arrays_from_split_dir(train_path)
        test_loaded = _build_arrays_from_split_dir(test_path)

        if _split_has_any_images(val_path):
            val_loaded = _build_arrays_from_split_dir(val_path)
        else:
            logger.warning(
                "Validation folder is empty (%s); holding out %.0f%% of training for validation.",
                val_path,
                100 * config.VALIDATION_SPLIT,
            )
            train_loaded, val_loaded = _val_from_train_split(
                train_loaded, config.VALIDATION_SPLIT, seed
            )

        loaded = LoadedDataset(
            x=np.concatenate([train_loaded.x, val_loaded.x, test_loaded.x], axis=0),
            y=np.concatenate([train_loaded.y, val_loaded.y, test_loaded.y], axis=0),
            skipped_paths=(
                train_loaded.skipped_paths + val_loaded.skipped_paths + test_loaded.skipped_paths
            ),
        )
        return (
            (train_loaded.x, train_loaded.y),
            (val_loaded.x, val_loaded.y),
            (test_loaded.x, test_loaded.y),
            loaded,
        )

    df = load_labels_csv(csv_path, images_root)
    loaded = build_arrays_from_manifest(df)
    x_all, y_all = loaded.x, loaded.y
    x_temp, x_test, y_temp, y_test = stratified_train_test_split(
        x_all, y_all, test_size=test_size, seed=seed
    )
    x_train, x_val, y_train, y_val = train_test_split(
        x_temp,
        y_temp,
        test_size=config.VALIDATION_SPLIT,
        stratify=y_temp,
        random_state=seed,
        shuffle=True,
    )
    return (x_train, y_train), (x_val, y_val), (x_test, y_test), loaded
