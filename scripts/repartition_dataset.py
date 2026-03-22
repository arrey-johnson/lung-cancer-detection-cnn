#!/usr/bin/env python3
"""
Stratified 70/15/15 split into train/valid/test under data/images/.

Copies into a scratch tree first, then clears train/valid/test, then moves scratch
into place (safe for --pool across existing splits).
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
from sklearn.model_selection import train_test_split

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}


def collect_split(images_dir: Path, split_name: str) -> list[tuple[Path, str]]:
    root = images_dir / split_name
    out: list[tuple[Path, str]] = []
    if not root.is_dir():
        return out
    for class_dir in sorted(root.iterdir()):
        if not class_dir.is_dir() or class_dir.name.startswith("."):
            continue
        for p in sorted(class_dir.rglob("*")):
            if p.is_file() and p.suffix.lower() in IMAGE_EXT:
                out.append((p.resolve(), class_dir.name))
    return out


def clear_split_class_trees(images_dir: Path, splits: tuple[str, ...]) -> None:
    for split_name in splits:
        sp = images_dir / split_name
        if not sp.is_dir():
            continue
        for class_dir in list(sp.iterdir()):
            if not class_dir.is_dir():
                continue
            for f in sorted(class_dir.rglob("*"), reverse=True):
                if f.is_file():
                    f.unlink()
            try:
                class_dir.rmdir()
            except OSError:
                pass


def copy_unique(dest_dir: Path, src: Path) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    if not dest.exists():
        shutil.copy2(src, dest)
        return
    stem, suf = src.stem, src.suffix
    i = 1
    while True:
        cand = dest_dir / f"{stem}_{i}{suf}"
        if not cand.exists():
            shutil.copy2(src, cand)
            return
        i += 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Stratified repartition into train/valid/test.")
    parser.add_argument("--images-dir", type=Path, default=None)
    parser.add_argument("--source-split", default="test", help="Single split to read if not --pool")
    parser.add_argument(
        "--pool",
        action="store_true",
        help="Merge train, valid, and test, then re-split",
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    repo = Path(__file__).resolve().parent.parent
    images_dir = (args.images_dir or (repo / "data" / "images")).resolve()

    if args.pool:
        # Dedupe by (class, filename): same image copied into train/valid/test must
        # count once, or the same patient leak appears in every split.
        items: list[tuple[Path, str]] = []
        seen_keys: set[tuple[str, str]] = set()
        for split_name in ("train", "valid", "test"):
            for p, c in collect_split(images_dir, split_name):
                key = (c.lower(), p.name.lower())
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                items.append((p, c))
    else:
        items = collect_split(images_dir, args.source_split)

    if len(items) < 6:
        print(f"Not enough images (need >= 6); found {len(items)}.", file=sys.stderr)
        return 1

    paths = np.array([p for p, _ in items])
    labels = np.array([c for _, c in items])

    def _split_stratified() -> tuple:
        p_tr, p_tmp, y_tr, y_tmp = train_test_split(
            paths,
            labels,
            test_size=0.30,
            random_state=args.seed,
            stratify=labels,
        )
        p_v, p_te, y_v, y_te = train_test_split(
            p_tmp,
            y_tmp,
            test_size=0.5,
            random_state=args.seed,
            stratify=y_tmp,
        )
        return p_tr, p_v, p_te, y_tr, y_v, y_te

    def _split_random() -> tuple:
        p_tr, p_tmp, y_tr, y_tmp = train_test_split(
            paths,
            labels,
            test_size=0.30,
            random_state=args.seed,
            shuffle=True,
        )
        p_v, p_te, y_v, y_te = train_test_split(
            p_tmp,
            y_tmp,
            test_size=0.5,
            random_state=args.seed,
            shuffle=True,
        )
        return p_tr, p_v, p_te, y_tr, y_v, y_te

    try:
        p_train, p_val, p_test, y_train, y_val, y_test = _split_stratified()
    except ValueError as e:
        print(
            f"Stratified split failed ({e}); using random 70/15/15 (some rare classes may be uneven).",
            file=sys.stderr,
        )
        p_train, p_val, p_test, y_train, y_val, y_test = _split_random()

    scratch = images_dir / ".repartition_staging"
    try:
        if scratch.exists():
            shutil.rmtree(scratch)
        new_root = scratch / "new"
        for p, cls in zip(p_train, y_train):
            copy_unique(new_root / "train" / str(cls), Path(p))
        for p, cls in zip(p_val, y_val):
            copy_unique(new_root / "valid" / str(cls), Path(p))
        for p, cls in zip(p_test, y_test):
            copy_unique(new_root / "test" / str(cls), Path(p))

        clear_split_class_trees(images_dir, ("train", "valid", "test"))

        for split_name in ("train", "valid", "test"):
            src_split = new_root / split_name
            if not src_split.is_dir():
                continue
            for class_dir in src_split.iterdir():
                if not class_dir.is_dir():
                    continue
                dest_root = images_dir / split_name / class_dir.name
                dest_root.mkdir(parents=True, exist_ok=True)
                for f in class_dir.iterdir():
                    if f.is_file():
                        shutil.move(str(f), str(dest_root / f.name))
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    for split_name in ("train", "valid", "test"):
        sp = images_dir / split_name
        if sp.is_dir():
            for class_dir in list(sp.iterdir()):
                if class_dir.is_dir() and not any(class_dir.iterdir()):
                    try:
                        class_dir.rmdir()
                    except OSError:
                        pass

    print(
        f"Done. train={len(p_train)} valid={len(p_val)} test={len(p_test)} "
        f"(70/15/15, seed={args.seed}, pool={args.pool})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
