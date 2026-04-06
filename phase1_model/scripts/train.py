#!/usr/bin/env python3
"""
Waste Analyzer AI — YOLOv11 Model Training Script

Trains yolo11n-seg on the unified 7-class waste dataset.
Supports local GPU and Google Colab.

Usage:
  # Standard training
  python scripts/train.py

  # Custom config
  python scripts/train.py --epochs 150 --batch 8 --device cpu

  # Resume from checkpoint
  python scripts/train.py --resume models/waste_v1/weights/last.pt

  # Quick smoke test (5 epochs, small subset)
  python scripts/train.py --smoke_test
"""

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

PROCESSED_DATA = ROOT / "data" / "processed" / "dataset.yaml"
MODELS_DIR     = ROOT / "models"
CONFIGS_DIR    = ROOT / "configs"


def check_environment():
    """Check that all dependencies are installed."""
    missing = []
    for pkg in ["ultralytics", "torch", "yaml"]:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)

    if missing:
        print(f"[ERROR] Missing packages: {', '.join(missing)}")
        print("  Install with: pip install ultralytics torch torchvision")
        sys.exit(1)

    import torch
    gpu_available = torch.cuda.is_available()
    device_name = torch.cuda.get_device_name(0) if gpu_available else "CPU"
    print(f"  Device: {'GPU — ' + device_name if gpu_available else 'CPU (training will be slow)'}")
    return gpu_available


def load_train_config(config_path: Path) -> dict:
    """Load training hyperparameters from YAML config."""
    import yaml
    with open(config_path) as f:
        return yaml.safe_load(f)


def run_training(args):
    from ultralytics import YOLO
    import torch
    import yaml

    print("=" * 60)
    print("  Waste Analyzer AI — YOLOv11 Training")
    print("=" * 60)

    gpu_available = check_environment()
    device = args.device if args.device else ("0" if gpu_available else "cpu")

    # Load config
    config_path = CONFIGS_DIR / "train_config.yaml"
    cfg = load_train_config(config_path)

    # Override config with CLI args
    if args.epochs:
        cfg["epochs"] = args.epochs
    if args.batch:
        cfg["batch"] = args.batch
    if args.imgsz:
        cfg["imgsz"] = args.imgsz

    # Smoke test mode: fast validation run
    if args.smoke_test:
        cfg["epochs"]   = 5
        cfg["batch"]    = 4
        cfg["imgsz"]    = 320
        cfg["mosaic"]   = 0.0
        cfg["patience"] = 999
        cfg["name"]     = "waste_smoke_test"
        print("  [SMOKE TEST] Running 5 epochs at 320px to verify pipeline...")

    # Data path
    if args.data:
        data_path = Path(args.data)
    elif PROCESSED_DATA.exists():
        data_path = PROCESSED_DATA
    else:
        # Fallback: use configs/waste.yaml if processed data not ready
        data_path = CONFIGS_DIR / "waste.yaml"
        print(f"  [WARN] Processed dataset not found — using {data_path}")
        print("         Run: python scripts/prepare_dataset.py  first")

    # Load model
    if args.resume:
        print(f"  Resuming from: {args.resume}")
        model = YOLO(args.resume)
    else:
        model_name = cfg.get("model", "yolo11n-seg.pt")
        print(f"  Base model: {model_name}")
        model = YOLO(model_name)

    print(f"  Data:    {data_path}")
    print(f"  Epochs:  {cfg['epochs']}")
    print(f"  Batch:   {cfg['batch']}")
    print(f"  ImgSz:   {cfg['imgsz']}")
    print(f"  Device:  {device}")
    print(f"  Output:  {MODELS_DIR / cfg.get('name', 'waste_v1')}")
    print()

    # ── START TRAINING ──────────────────────────────────────────────────────
    results = model.train(
        data        = str(data_path),
        task        = "segment",
        epochs      = cfg["epochs"],
        imgsz       = cfg["imgsz"],
        batch       = cfg["batch"],
        device      = device,
        workers     = cfg.get("workers", 4),
        project     = str(MODELS_DIR),
        name        = cfg.get("name", "waste_v1"),
        optimizer   = cfg.get("optimizer", "AdamW"),
        lr0         = cfg.get("lr0", 0.001),
        lrf         = cfg.get("lrf", 0.01),
        momentum    = cfg.get("momentum", 0.937),
        weight_decay= cfg.get("weight_decay", 0.0005),
        warmup_epochs = cfg.get("warmup_epochs", 3.0),
        # Augmentation
        hsv_h       = cfg.get("hsv_h", 0.015),
        hsv_s       = cfg.get("hsv_s", 0.7),
        hsv_v       = cfg.get("hsv_v", 0.4),
        degrees     = cfg.get("degrees", 15.0),
        translate   = cfg.get("translate", 0.1),
        scale       = cfg.get("scale", 0.5),
        flipud      = cfg.get("flipud", 0.1),
        fliplr      = cfg.get("fliplr", 0.5),
        mosaic      = cfg.get("mosaic", 1.0),
        mixup       = cfg.get("mixup", 0.1),
        copy_paste  = cfg.get("copy_paste", 0.1),
        # Losses
        box         = cfg.get("box", 7.5),
        cls         = cfg.get("cls", 0.5),
        dfl         = cfg.get("dfl", 1.5),
        # Segmentation
        mask_ratio  = cfg.get("mask_ratio", 4),
        overlap_mask = cfg.get("overlap_mask", True),
        # Saving
        save        = True,
        save_period = cfg.get("save_period", 10),
        patience    = cfg.get("patience", 25),
        exist_ok    = args.resume is not None,
        verbose     = True,
        # Validation
        val         = True,
        conf        = cfg.get("conf", 0.25),
        iou         = cfg.get("iou", 0.7),
    )

    # ── POST-TRAINING ───────────────────────────────────────────────────────
    run_dir = Path(results.save_dir)
    best_weights = run_dir / "weights" / "best.pt"

    print("\n" + "=" * 60)
    print("  Training complete!")
    print(f"  Best weights: {best_weights}")

    # Copy best model to models/best/
    best_dir = MODELS_DIR / "best"
    best_dir.mkdir(exist_ok=True)
    if best_weights.exists():
        import shutil
        dest = best_dir / "waste_yolo11n_seg_best.pt"
        shutil.copy2(best_weights, dest)
        print(f"  Saved to: {dest}")

    # Print key metrics
    try:
        metrics = results.results_dict
        map50    = metrics.get("metrics/mAP50(B)",   metrics.get("metrics/mAP50", 0))
        map5095  = metrics.get("metrics/mAP50-95(B)",metrics.get("metrics/mAP50-95", 0))
        seg_map50   = metrics.get("metrics/mAP50(M)",   0)
        seg_map5095 = metrics.get("metrics/mAP50-95(M)", 0)
        print(f"\n  Final Metrics:")
        print(f"    Box  mAP@50:     {map50:.4f}")
        print(f"    Box  mAP@50:95:  {map5095:.4f}")
        print(f"    Mask mAP@50:     {seg_map50:.4f}")
        print(f"    Mask mAP@50:95:  {seg_map5095:.4f}")

        target_met = map50 >= 0.70
        print(f"\n  Target (mAP@50 >= 0.70): {'PASSED' if target_met else 'NOT YET — collect more data'}")
    except Exception:
        pass

    print("\n  Next step: python scripts/export_model.py")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Train YOLOv11 waste detection model")
    parser.add_argument("--epochs",     type=int,   help="Override training epochs")
    parser.add_argument("--batch",      type=int,   help="Override batch size")
    parser.add_argument("--imgsz",      type=int,   help="Override input image size")
    parser.add_argument("--device",     type=str,   help="Device: 0, 0,1, cpu")
    parser.add_argument("--data",       type=str,   help="Override dataset YAML path")
    parser.add_argument("--resume",     type=str,   help="Resume from checkpoint .pt file")
    parser.add_argument("--smoke_test", action="store_true",
                        help="Run 5 epochs at 320px to verify the pipeline")
    args = parser.parse_args()

    run_training(args)


if __name__ == "__main__":
    main()
