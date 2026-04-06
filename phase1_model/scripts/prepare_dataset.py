#!/usr/bin/env python3
"""
Waste Analyzer AI — Dataset Preparation Pipeline
Converts all raw datasets → unified YOLO segmentation format.

Input:  data/raw/{taco,trashbox,realwaste,detectwaste}/
Output: data/processed/
          images/train/  images/val/  images/test/
          labels/train/  labels/val/  labels/test/
          dataset.yaml   (copy of configs/waste.yaml)
          stats.json     (class distribution stats)

YOLO segmentation label format (one file per image):
  <class_idx> <x1> <y1> <x2> <y2> ... <xn> <yn>
  (normalized coordinates 0.0–1.0, polygon points)

  For datasets with only bounding boxes (no masks):
  <class_idx> <cx> <cy> <w> <h>   ← YOLO detection format, padded as 4-point polygon

Usage:
  python scripts/prepare_dataset.py [--datasets all|taco|trashbox|realwaste|detectwaste]
                                    [--split 0.8 0.1 0.1]
                                    [--seed 42]
"""

import argparse
import json
import os
import random
import shutil
import sys
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from utils.label_mapper import map_label, map_class_index, CLASS_NAMES

RAW_DIR  = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"

# Sub-directories
IMG_TRAIN  = PROC_DIR / "images" / "train"
IMG_VAL    = PROC_DIR / "images" / "val"
IMG_TEST   = PROC_DIR / "images" / "test"
LBL_TRAIN  = PROC_DIR / "labels" / "train"
LBL_VAL    = PROC_DIR / "labels" / "val"
LBL_TEST   = PROC_DIR / "labels" / "test"

for d in [IMG_TRAIN, IMG_VAL, IMG_TEST, LBL_TRAIN, LBL_VAL, LBL_TEST]:
    d.mkdir(parents=True, exist_ok=True)

SUPPORTED_IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def bbox_to_polygon(cx: float, cy: float, w: float, h: float) -> list[float]:
    """Convert YOLO bbox (cx,cy,w,h) to 4-point normalized polygon."""
    x1 = cx - w / 2
    y1 = cy - h / 2
    x2 = cx + w / 2
    y2 = cy + h / 2
    # 4 corners: TL, TR, BR, BL
    return [x1, y1,  x2, y1,  x2, y2,  x1, y2]


def assign_split(idx: int, n_total: int,
                 train_ratio: float, val_ratio: float) -> str:
    """Deterministically assign a sample index to train/val/test split."""
    val_start   = int(n_total * train_ratio)
    test_start  = int(n_total * (train_ratio + val_ratio))
    if idx < val_start:
        return "train"
    elif idx < test_start:
        return "val"
    return "test"


def get_split_dirs(split: str) -> tuple[Path, Path]:
    dirs = {
        "train": (IMG_TRAIN, LBL_TRAIN),
        "val":   (IMG_VAL,   LBL_VAL),
        "test":  (IMG_TEST,  LBL_TEST),
    }
    return dirs[split]


def copy_sample(img_src: Path, label_lines: list[str],
                split: str, prefix: str) -> bool:
    """Copy image + write label file to the correct split directory."""
    img_dir, lbl_dir = get_split_dirs(split)
    stem = f"{prefix}_{img_src.stem}"
    img_dst = img_dir / (stem + img_src.suffix)
    lbl_dst = lbl_dir / (stem + ".txt")

    try:
        shutil.copy2(img_src, img_dst)
        lbl_dst.write_text("\n".join(label_lines), encoding="utf-8")
        return True
    except Exception as e:
        print(f"  [WARN] Failed to copy {img_src.name}: {e}")
        return False


# ─── TACO processor ──────────────────────────────────────────────────────────
def process_taco(split_ratios: tuple[float, float, float], seed: int) -> dict[int, int]:
    """Process TACO dataset (COCO segmentation format)."""
    import json as _json

    taco_base = RAW_DIR / "taco" / "TACO" / "data"
    anno_file = taco_base / "annotations.json"
    if not anno_file.exists():
        print("  [SKIP] TACO annotations.json not found — skipping TACO")
        return {}

    print("\n  Processing TACO...")
    with open(anno_file, encoding="utf-8") as f:
        coco = _json.load(f)

    # Build category name lookup
    cat_map = {c["id"]: c["supercategory"].lower().replace(" ", "_")
               for c in coco["categories"]}

    # Build image id → filename lookup
    img_map = {img["id"]: taco_base / img["file_name"]
               for img in coco["images"]}

    # Group annotations by image
    img_annos: dict[int, list] = {}
    for ann in coco["annotations"]:
        img_annos.setdefault(ann["image_id"], []).append(ann)

    image_ids = list(img_annos.keys())
    random.seed(seed)
    random.shuffle(image_ids)

    counts: dict[int, int] = {i: 0 for i in range(7)}
    copied = 0

    for idx, img_id in enumerate(image_ids):
        img_path = img_map.get(img_id)
        if not img_path or not img_path.exists():
            continue

        # Get image dimensions from annotation (or read image)
        img_info = next((i for i in coco["images"] if i["id"] == img_id), None)
        if not img_info:
            continue
        iw, ih = img_info["width"], img_info["height"]

        label_lines = []
        for ann in img_annos[img_id]:
            supercatname = cat_map.get(ann["category_id"], "unknown")
            unified_cls = map_label(supercatname, "taco")
            if unified_cls is None:
                unified_cls = 6

            segmentation = ann.get("segmentation", [])
            if segmentation and isinstance(segmentation, list) and len(segmentation[0]) >= 6:
                # Use first polygon segment, normalize coordinates
                seg = segmentation[0]
                points = [seg[i] / iw if i % 2 == 0 else seg[i] / ih
                          for i in range(len(seg))]
                label_lines.append(f"{unified_cls} " + " ".join(f"{p:.6f}" for p in points))
            else:
                # Fallback: use bounding box as polygon
                bbox = ann.get("bbox")  # [x, y, w, h]
                if bbox:
                    cx = (bbox[0] + bbox[2] / 2) / iw
                    cy = (bbox[1] + bbox[3] / 2) / ih
                    w  = bbox[2] / iw
                    h  = bbox[3] / ih
                    poly = bbox_to_polygon(cx, cy, w, h)
                    label_lines.append(f"{unified_cls} " + " ".join(f"{p:.6f}" for p in poly))

            counts[unified_cls] = counts.get(unified_cls, 0) + 1

        if label_lines:
            split = assign_split(idx, len(image_ids), *split_ratios[:2])
            if copy_sample(img_path, label_lines, split, "taco"):
                copied += 1

    print(f"  TACO: {copied} images processed")
    return counts


# ─── TrashBox processor ───────────────────────────────────────────────────────
def process_trashbox(split_ratios: tuple[float, float, float], seed: int) -> dict[int, int]:
    """
    Process TrashBox dataset.
    Structure: TrashBox/{class_name}/{image_files}
    (Classification format — bounding box covers full image)
    """
    tb_base = RAW_DIR / "trashbox" / "TrashBox"
    if not tb_base.exists():
        print("  [SKIP] TrashBox not found — skipping")
        return {}

    print("\n  Processing TrashBox...")
    samples = []

    for class_dir in sorted(tb_base.iterdir()):
        if not class_dir.is_dir():
            continue
        class_name = class_dir.name.lower()
        unified_cls = map_label(class_name, "trashbox")
        if unified_cls is None:
            unified_cls = 6

        for img_path in class_dir.iterdir():
            if img_path.suffix.lower() in SUPPORTED_IMG_EXTS:
                samples.append((img_path, unified_cls))

    random.seed(seed)
    random.shuffle(samples)

    counts: dict[int, int] = {i: 0 for i in range(7)}
    copied = 0

    for idx, (img_path, unified_cls) in enumerate(samples):
        # Full-image bounding box (classification → bbox → polygon)
        poly = bbox_to_polygon(0.5, 0.5, 1.0, 1.0)
        label_lines = [f"{unified_cls} " + " ".join(f"{p:.6f}" for p in poly)]

        split = assign_split(idx, len(samples), *split_ratios[:2])
        if copy_sample(img_path, label_lines, split, "trashbox"):
            copied += 1
            counts[unified_cls] = counts.get(unified_cls, 0) + 1

    print(f"  TrashBox: {copied} images processed")
    return counts


# ─── RealWaste processor ─────────────────────────────────────────────────────
def process_realwaste(split_ratios: tuple[float, float, float], seed: int) -> dict[int, int]:
    """
    Process RealWaste dataset.
    Structure: realwaste/{class_name}/{image_files}
    (Classification format)
    """
    rw_base = RAW_DIR / "realwaste"
    if not rw_base.exists():
        print("  [SKIP] RealWaste not found — skipping")
        return {}

    print("\n  Processing RealWaste...")
    samples = []

    for class_dir in sorted(rw_base.iterdir()):
        if not class_dir.is_dir():
            continue
        class_name = class_dir.name.lower()
        unified_cls = map_label(class_name, "realwaste")
        if unified_cls is None:
            unified_cls = 6

        for img_path in class_dir.iterdir():
            if img_path.suffix.lower() in SUPPORTED_IMG_EXTS:
                samples.append((img_path, unified_cls))

    random.seed(seed)
    random.shuffle(samples)

    counts: dict[int, int] = {i: 0 for i in range(7)}
    copied = 0

    for idx, (img_path, unified_cls) in enumerate(samples):
        poly = bbox_to_polygon(0.5, 0.5, 1.0, 1.0)
        label_lines = [f"{unified_cls} " + " ".join(f"{p:.6f}" for p in poly)]

        split = assign_split(idx, len(samples), *split_ratios[:2])
        if copy_sample(img_path, label_lines, split, "realwaste"):
            copied += 1
            counts[unified_cls] = counts.get(unified_cls, 0) + 1

    print(f"  RealWaste: {copied} images processed")
    return counts


# ─── DetectWaste processor ────────────────────────────────────────────────────
def process_detectwaste(split_ratios: tuple[float, float, float], seed: int) -> dict[int, int]:
    """
    Process DetectWaste unified dataset.
    Expects YOLO detection format labels in data/raw/detectwaste/dataset/
    Structure: dataset/images/ and dataset/labels/
    """
    dw_base = RAW_DIR / "detectwaste" / "dataset"
    if not dw_base.exists():
        print("  [SKIP] DetectWaste not found — skipping")
        return {}

    # Try to read class names from data.yaml / obj.data
    class_names = []
    for yaml_name in ["data.yaml", "obj.data", "classes.txt"]:
        yaml_path = dw_base / yaml_name
        if yaml_path.exists():
            try:
                if yaml_name == "classes.txt":
                    class_names = yaml_path.read_text().strip().split("\n")
                else:
                    import yaml
                    with open(yaml_path) as yf:
                        cfg = yaml.safe_load(yf)
                    class_names = cfg.get("names", [])
                break
            except Exception:
                pass

    img_dir = dw_base / "images"
    lbl_dir = dw_base / "labels"
    if not img_dir.exists():
        print("  [SKIP] DetectWaste images/ directory not found")
        return {}

    print("\n  Processing DetectWaste...")
    all_images = [p for p in img_dir.rglob("*")
                  if p.suffix.lower() in SUPPORTED_IMG_EXTS]

    random.seed(seed)
    random.shuffle(all_images)

    counts: dict[int, int] = {i: 0 for i in range(7)}
    copied = 0

    for idx, img_path in enumerate(all_images):
        # Find matching label file
        rel = img_path.relative_to(img_dir)
        lbl_path = lbl_dir / rel.with_suffix(".txt")

        label_lines = []
        if lbl_path.exists():
            for line in lbl_path.read_text().strip().split("\n"):
                parts = line.strip().split()
                if len(parts) < 5:
                    continue
                orig_cls = int(parts[0])
                unified_cls = map_class_index(orig_cls, "detectwaste", class_names)
                if unified_cls is None:
                    unified_cls = 6

                coords = [float(v) for v in parts[1:]]
                if len(coords) == 4:
                    # bbox → polygon
                    poly = bbox_to_polygon(*coords)
                    label_lines.append(f"{unified_cls} " + " ".join(f"{p:.6f}" for p in poly))
                else:
                    # Already polygon (segmentation format)
                    label_lines.append(f"{unified_cls} " + " ".join(f"{v:.6f}" for v in coords))
                counts[unified_cls] = counts.get(unified_cls, 0) + 1
        else:
            # No label → skip (we need labels for training)
            continue

        if label_lines:
            split = assign_split(idx, len(all_images), *split_ratios[:2])
            if copy_sample(img_path, label_lines, split, "detectwaste"):
                copied += 1

    print(f"  DetectWaste: {copied} images processed")
    return counts


# ─── Stats & YAML writer ─────────────────────────────────────────────────────
def write_stats(combined_counts: dict[int, int]):
    total = sum(combined_counts.values())
    stats = {
        "total_objects": total,
        "class_distribution": {
            CLASS_NAMES[i]: {
                "count": combined_counts.get(i, 0),
                "percent": round(100 * combined_counts.get(i, 0) / max(total, 1), 1),
            }
            for i in range(7)
        }
    }
    stats_path = PROC_DIR / "stats.json"
    stats_path.write_text(json.dumps(stats, indent=2))

    print("\n  Class distribution:")
    for cls_name, info in stats["class_distribution"].items():
        bar = "#" * (info["percent"] // 2)
        print(f"    {cls_name:<12} {info['count']:>7,}  ({info['percent']:>5.1f}%)  {bar}")
    print(f"\n  Total objects: {total:,}")
    print(f"  Stats saved to: {stats_path}")


def write_dataset_yaml():
    src = ROOT / "configs" / "waste.yaml"
    dst = PROC_DIR / "dataset.yaml"
    # Update path to absolute
    content = src.read_text()
    content = content.replace("path: ../data/processed", f"path: {PROC_DIR}")
    dst.write_text(content)
    print(f"\n  Dataset YAML written to: {dst}")


# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Prepare unified waste detection dataset")
    parser.add_argument("--datasets", default="all",
                        help="Comma-separated: all|taco|trashbox|realwaste|detectwaste")
    parser.add_argument("--split", nargs=3, type=float, default=[0.8, 0.1, 0.1],
                        metavar=("TRAIN", "VAL", "TEST"),
                        help="Train/val/test split ratios (must sum to 1.0)")
    parser.add_argument("--seed", type=int, default=42,
                        help="Random seed for reproducible splits")
    args = parser.parse_args()

    split_ratios = tuple(args.split)
    assert abs(sum(split_ratios) - 1.0) < 1e-6, "Split ratios must sum to 1.0"

    to_process = {d.strip() for d in args.datasets.split(",")}
    if "all" in to_process:
        to_process = {"taco", "trashbox", "realwaste", "detectwaste"}

    print("=" * 60)
    print("  Waste Analyzer AI — Dataset Preparation")
    print(f"  Output: {PROC_DIR}")
    print(f"  Split:  {split_ratios[0]:.0%} train / "
          f"{split_ratios[1]:.0%} val / {split_ratios[2]:.0%} test")
    print(f"  Seed:   {args.seed}")
    print("=" * 60)

    combined_counts: dict[int, int] = {i: 0 for i in range(7)}

    processors = {
        "taco":        process_taco,
        "trashbox":    process_trashbox,
        "realwaste":   process_realwaste,
        "detectwaste": process_detectwaste,
    }

    for name, fn in processors.items():
        if name in to_process:
            counts = fn(split_ratios, args.seed)
            for k, v in counts.items():
                combined_counts[k] = combined_counts.get(k, 0) + v

    write_stats(combined_counts)
    write_dataset_yaml()

    # Summary
    n_train = len(list(IMG_TRAIN.glob("*")))
    n_val   = len(list(IMG_VAL.glob("*")))
    n_test  = len(list(IMG_TEST.glob("*")))
    total_images = n_train + n_val + n_test

    print(f"\n  Images: {total_images:,} total  "
          f"({n_train:,} train / {n_val:,} val / {n_test:,} test)")
    print("\n  Next step: python scripts/train.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
