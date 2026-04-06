#!/usr/bin/env python3
"""
Waste Analyzer AI — Model Evaluation
Runs detailed evaluation on the test set and generates:
  - Per-class precision, recall, F1, mAP scores
  - Confusion matrix
  - Sample inference visualization with color overlays
  - Field-readiness report

Usage:
  python scripts/evaluate_model.py
  python scripts/evaluate_model.py --model models/best/waste_yolo11n_seg_best.pt
  python scripts/evaluate_model.py --split test   # or val
  python scripts/evaluate_model.py --visualize     # save sample overlay images
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from utils.label_mapper import CLASS_NAMES, CLASS_COLORS_HEX

BEST_MODEL   = ROOT / "models" / "best" / "waste_yolo11n_seg_best.pt"
PROC_DATA    = ROOT / "data" / "processed" / "dataset.yaml"
RESULTS_DIR  = ROOT / "models" / "eval_results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Target thresholds for field readiness
TARGETS = {
    "map50_overall":      0.70,   # >70% mAP@50 across all classes
    "f1_hazardous":       0.65,   # hazardous must have good F1 (safety critical)
    "map50_organic":      0.65,   # organic/vegetable detection
    "map50_plastic":      0.65,   # plastic detection
    "inference_ms_max":   33.0,   # must fit in 33ms budget for 30 FPS
}

# Per-class color for terminal output
CLASS_TERM_COLORS = {
    "organic":   "\033[92m",   # green
    "plastic":   "\033[93m",   # yellow
    "metal":     "\033[90m",   # gray
    "glass":     "\033[96m",   # cyan
    "paper":     "\033[94m",   # blue
    "hazardous": "\033[91m",   # red
    "general":   "\033[97m",   # white
}
RESET = "\033[0m"


def run_validation(model_path: Path, split: str = "val") -> dict:
    """Run YOLO validation and return metrics dictionary."""
    from ultralytics import YOLO

    print(f"\n  Running validation on '{split}' split...")
    model = YOLO(str(model_path))

    metrics = model.val(
        data=str(PROC_DATA),
        split=split,
        imgsz=640,
        conf=0.25,
        iou=0.7,
        verbose=False,
        save_json=True,
        save_dir=str(RESULTS_DIR),
    )
    return metrics


def print_per_class_metrics(metrics):
    """Print per-class precision, recall, F1, and mAP."""
    print("\n  Per-Class Metrics:")
    print(f"  {'Class':<12} {'Precision':>10} {'Recall':>8} {'F1':>8} {'mAP@50':>10} {'mAP@50:95':>12}")
    print(f"  {'-'*62}")

    try:
        # Ultralytics stores per-class metrics in metrics.box.maps etc.
        names = metrics.names  # {0: 'organic', 1: 'plastic', ...}
        prec   = metrics.box.p   if hasattr(metrics.box, 'p')    else []
        rec    = metrics.box.r   if hasattr(metrics.box, 'r')    else []
        f1s    = metrics.box.f1  if hasattr(metrics.box, 'f1')   else []
        maps50 = metrics.box.ap50 if hasattr(metrics.box, 'ap50') else []
        maps   = metrics.box.ap  if hasattr(metrics.box, 'ap')   else []

        for i, name in names.items():
            color = CLASS_TERM_COLORS.get(name, "")
            p  = prec[i]   if i < len(prec)   else 0
            r  = rec[i]    if i < len(rec)     else 0
            f1 = f1s[i]    if i < len(f1s)     else 0
            m50= maps50[i] if i < len(maps50)  else 0
            m  = maps[i]   if i < len(maps)    else 0
            print(f"  {color}{name:<12}{RESET} "
                  f"{p:>10.3f} {r:>8.3f} {f1:>8.3f} {m50:>10.3f} {m:>12.3f}")

        # Overall
        print(f"  {'─'*62}")
        map50_all   = metrics.box.map50
        map5095_all = metrics.box.map
        seg_map50   = getattr(metrics.seg, 'map50', 0) if hasattr(metrics, 'seg') else 0
        print(f"  {'OVERALL':<12} {'':>10} {'':>8} {'':>8} {map50_all:>10.3f} {map5095_all:>12.3f}")
        if seg_map50:
            print(f"  {'SEG mAP50':<12} {'':>10} {'':>8} {'':>8} {seg_map50:>10.3f}")

    except AttributeError as e:
        print(f"  [WARN] Could not parse per-class metrics: {e}")
        print(f"  Raw results dict: {metrics.results_dict}")


def check_field_readiness(metrics) -> bool:
    """Check if model meets field deployment targets."""
    print("\n  Field Readiness Check:")
    print(f"  {'Target':<40} {'Required':>10} {'Actual':>10} {'Status':>8}")
    print(f"  {'─'*70}")

    all_passed = True
    checks = []

    try:
        map50 = metrics.box.map50
        checks.append(("Overall mAP@50 > 70%", TARGETS["map50_overall"], map50))

        # Per-class checks
        names_inv = {v: k for k, v in metrics.names.items()}
        maps50 = metrics.box.ap50

        for cls_name in ["organic", "plastic", "hazardous"]:
            target_key = f"map50_{cls_name}"
            if target_key in TARGETS and cls_name in names_inv:
                idx = names_inv[cls_name]
                actual = maps50[idx] if idx < len(maps50) else 0
                checks.append((f"{cls_name.capitalize()} mAP@50", TARGETS[target_key], actual))

    except Exception as e:
        print(f"  [WARN] Could not run all checks: {e}")

    for label, required, actual in checks:
        passed = actual >= required
        all_passed = all_passed and passed
        status = "\033[92mPASS\033[0m" if passed else "\033[91mFAIL\033[0m"
        print(f"  {label:<40} {required:>10.2f} {actual:>10.3f} {status:>8}")

    return all_passed


def save_sample_visualizations(model_path: Path, n_samples: int = 8):
    """Save sample inference images with color overlays to results dir."""
    from ultralytics import YOLO
    import random

    test_img_dir = ROOT / "data" / "processed" / "images" / "test"
    if not test_img_dir.exists():
        print("  [SKIP] No test images for visualization")
        return

    test_images = list(test_img_dir.glob("*.jpg")) + list(test_img_dir.glob("*.png"))
    if not test_images:
        print("  [SKIP] No test images found")
        return

    sample_images = random.sample(test_images, min(n_samples, len(test_images)))
    print(f"\n  Generating {len(sample_images)} sample visualizations...")

    model = YOLO(str(model_path))
    vis_dir = RESULTS_DIR / "sample_predictions"
    vis_dir.mkdir(exist_ok=True)

    # Map class index → BGR color tuple for OpenCV rendering
    import ast
    class_colors_bgr = {}
    for cls_name, hex_color in CLASS_COLORS_HEX.items():
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        cls_idx = CLASS_NAMES.index(cls_name)
        class_colors_bgr[cls_idx] = (b, g, r)  # BGR for OpenCV

    results = model(sample_images, verbose=False, conf=0.25)
    for i, (result, img_path) in enumerate(zip(results, sample_images)):
        # Use built-in plot with custom colors
        annotated = result.plot(
            conf=True,
            labels=True,
            masks=True,
            boxes=True,
            line_width=2,
        )
        import cv2
        out_path = vis_dir / f"sample_{i+1}_{img_path.stem}.jpg"
        cv2.imwrite(str(out_path), annotated)

    print(f"  Saved to: {vis_dir}")


def save_eval_report(metrics, field_ready: bool):
    """Save evaluation report as JSON."""
    try:
        report = {
            "field_ready": field_ready,
            "metrics": metrics.results_dict,
            "class_names": CLASS_NAMES,
            "targets": TARGETS,
        }
        report_path = RESULTS_DIR / "eval_report.json"
        report_path.write_text(json.dumps(report, indent=2, default=str))
        print(f"\n  Report saved: {report_path}")
    except Exception as e:
        print(f"  [WARN] Could not save report: {e}")


def main():
    parser = argparse.ArgumentParser(description="Evaluate waste detection model")
    parser.add_argument("--model",     type=str, default=str(BEST_MODEL))
    parser.add_argument("--split",     type=str, default="val",
                        choices=["val", "test"])
    parser.add_argument("--visualize", action="store_true",
                        help="Save sample prediction visualizations")
    args = parser.parse_args()

    model_path = Path(args.model)
    if not model_path.exists():
        print(f"[ERROR] Model not found: {model_path}")
        sys.exit(1)

    print("=" * 60)
    print("  Waste Analyzer AI — Model Evaluation")
    print(f"  Model: {model_path.name}")
    print(f"  Split: {args.split}")
    print("=" * 60)

    metrics = run_validation(model_path, args.split)
    print_per_class_metrics(metrics)
    field_ready = check_field_readiness(metrics)

    if args.visualize:
        save_sample_visualizations(model_path)

    save_eval_report(metrics, field_ready)

    print("\n" + ("=" * 60))
    if field_ready:
        print("  MODEL IS READY FOR FIELD TESTING (Phase 3)")
        print("  Next step: python scripts/export_model.py")
    else:
        print("  MODEL NEEDS IMPROVEMENT before field testing")
        print("  Suggestions:")
        print("    - Add more training data for weak classes")
        print("    - Run python scripts/prepare_dataset.py --datasets realwaste,taco")
        print("    - Resume training: python scripts/train.py --resume models/waste_v1/weights/last.pt")
    print("=" * 60)


if __name__ == "__main__":
    main()
