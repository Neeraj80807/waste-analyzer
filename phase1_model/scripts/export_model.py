#!/usr/bin/env python3
"""
Waste Analyzer AI — Model Export & Optimization
Exports trained YOLOv11 model to:
  - TFLite INT8  (Android / LiteRT)
  - Core ML      (iOS)
  - ONNX         (cross-platform)

Usage:
  # Export all formats from best model
  python scripts/export_model.py

  # Export specific format
  python scripts/export_model.py --format tflite
  python scripts/export_model.py --format coreml
  python scripts/export_model.py --format onnx

  # Custom model path
  python scripts/export_model.py --model models/best/waste_yolo11n_seg_best.pt
"""

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

BEST_MODEL   = ROOT / "models" / "best" / "waste_yolo11n_seg_best.pt"
EXPORTS_DIR  = ROOT / "exports"
DATA_YAML    = ROOT / "data" / "processed" / "dataset.yaml"

# Calibration dataset for INT8 quantization (subset of validation set)
CALIB_DIR    = ROOT / "data" / "processed" / "images" / "val"


def export_tflite(model_path: Path, output_dir: Path, imgsz: int = 640):
    """Export to TFLite INT8 for Android (LiteRT)."""
    from ultralytics import YOLO

    print("\n  [TFLite] Exporting INT8 model for Android...")
    model = YOLO(str(model_path))

    # INT8 quantization requires a calibration dataset
    calib_path = str(CALIB_DIR) if CALIB_DIR.exists() else None
    if not calib_path:
        print("  [WARN] Calibration data not found — using FP16 instead of INT8")
        int8 = False
    else:
        int8 = True
        print(f"  Calibration data: {calib_path}")

    result_path = model.export(
        format="tflite",
        imgsz=imgsz,
        int8=int8,
        data=str(DATA_YAML) if DATA_YAML.exists() else None,
        half=not int8,      # FP16 if no calibration data
        simplify=True,
        nms=True,           # Include NMS in the model graph
    )

    # Copy to exports/tflite/
    src = Path(result_path) if result_path else model_path.with_suffix("_int8.tflite")
    if src.exists():
        dest = output_dir / "tflite" / "waste_yolo11n_seg.tflite"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        size_mb = dest.stat().st_size / 1024 / 1024
        print(f"  [OK] TFLite model: {dest}  ({size_mb:.1f} MB)")

        # Also copy metadata file if exists
        meta = src.parent / (src.stem + "_metadata.tflite")
        if meta.exists():
            shutil.copy2(meta, output_dir / "tflite" / "waste_metadata.tflite")
    else:
        print(f"  [WARN] TFLite export file not found at expected path: {src}")

    return result_path


def export_coreml(model_path: Path, output_dir: Path, imgsz: int = 640):
    """Export to Core ML for iOS (Apple Neural Engine optimized)."""
    from ultralytics import YOLO

    print("\n  [CoreML] Exporting for iOS (Apple Neural Engine)...")
    model = YOLO(str(model_path))

    result_path = model.export(
        format="coreml",
        imgsz=imgsz,
        half=True,          # FP16 for ANE acceleration
        nms=True,
        simplify=True,
    )

    src = Path(result_path) if result_path else model_path.with_suffix(".mlpackage")
    if src.exists():
        dest = output_dir / "coreml" / "waste_yolo11n_seg.mlpackage"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src, dest)
        print(f"  [OK] CoreML model: {dest}")
    else:
        print(f"  [WARN] CoreML export not found: {src}")

    return result_path


def export_onnx(model_path: Path, output_dir: Path, imgsz: int = 640):
    """Export to ONNX for cross-platform deployment."""
    from ultralytics import YOLO

    print("\n  [ONNX] Exporting for cross-platform deployment...")
    model = YOLO(str(model_path))

    result_path = model.export(
        format="onnx",
        imgsz=imgsz,
        half=False,         # Full FP32 for compatibility
        simplify=True,
        opset=17,           # ONNX opset 17 — widely supported
        dynamic=False,      # Fixed batch size for mobile
    )

    src = Path(result_path) if result_path else model_path.with_suffix(".onnx")
    if src.exists():
        dest = output_dir / "onnx" / "waste_yolo11n_seg.onnx"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        size_mb = dest.stat().st_size / 1024 / 1024
        print(f"  [OK] ONNX model: {dest}  ({size_mb:.1f} MB)")
    else:
        print(f"  [WARN] ONNX export not found: {src}")

    return result_path


def validate_exported_model(model_path: Path, format_name: str):
    """Run inference on 10 test images and report accuracy."""
    test_dir = ROOT / "data" / "processed" / "images" / "test"
    if not test_dir.exists():
        print(f"  [SKIP] Validation: test images not found at {test_dir}")
        return

    test_images = list(test_dir.glob("*.jpg"))[:10] + list(test_dir.glob("*.png"))[:10]
    if not test_images:
        print("  [SKIP] No test images found for validation")
        return

    from ultralytics import YOLO

    print(f"\n  Validating {format_name} model on {min(len(test_images), 10)} test images...")
    try:
        model = YOLO(str(model_path))
        results = model(test_images[:10], verbose=False)
        detected = sum(1 for r in results if len(r.boxes) > 0)
        print(f"  Detections found in {detected}/{min(len(test_images), 10)} images")
    except Exception as e:
        print(f"  [WARN] Validation failed: {e}")


def write_model_metadata(output_dir: Path, model_path: Path):
    """Write metadata JSON file with class names, colors, version info."""
    import json
    from utils.label_mapper import CLASS_NAMES, CLASS_COLORS_HEX

    metadata = {
        "model_name": "waste_yolo11n_seg",
        "version": "1.0.0",
        "task": "instance_segmentation",
        "classes": CLASS_NAMES,
        "num_classes": len(CLASS_NAMES),
        "colors": CLASS_COLORS_HEX,
        "input_size": [640, 640],
        "confidence_threshold": 0.25,
        "iou_threshold": 0.7,
        "description": "YOLOv11 nano segmentation model for 7-class waste detection",
        "source_model": str(model_path),
        "formats_available": ["tflite", "coreml", "onnx", "pytorch"],
    }

    for fmt in ["tflite", "coreml", "onnx"]:
        meta_path = output_dir / fmt / "model_metadata.json"
        meta_path.parent.mkdir(parents=True, exist_ok=True)
        meta_path.write_text(json.dumps(metadata, indent=2))

    print(f"\n  Model metadata written to exports/*/model_metadata.json")


def print_deployment_guide(output_dir: Path):
    """Print integration guide for the Flutter app."""
    print("\n" + "=" * 60)
    print("  DEPLOYMENT GUIDE")
    print("=" * 60)
    print("""
  Android (Flutter):
    1. Copy exports/tflite/waste_yolo11n_seg.tflite
       → flutter_app/assets/models/waste_model.tflite
    2. Copy exports/tflite/model_metadata.json
       → flutter_app/assets/models/model_metadata.json
    3. Add to pubspec.yaml:
         flutter:
           assets:
             - assets/models/

  iOS (Flutter):
    1. Copy exports/coreml/waste_yolo11n_seg.mlpackage
       → flutter_app/ios/Runner/waste_yolo11n_seg.mlpackage
    2. In Xcode, add to Copy Bundle Resources

  Cross-platform (ONNX):
    1. Copy exports/onnx/waste_yolo11n_seg.onnx
    2. Use onnxruntime_flutter package
    """)


def main():
    parser = argparse.ArgumentParser(description="Export waste detection model")
    parser.add_argument("--model",  type=str, default=str(BEST_MODEL),
                        help="Path to trained .pt model")
    parser.add_argument("--format", type=str, default="all",
                        choices=["all", "tflite", "coreml", "onnx"],
                        help="Export format")
    parser.add_argument("--imgsz",  type=int, default=640,
                        help="Input image size")
    parser.add_argument("--validate", action="store_true",
                        help="Validate exported model on test images")
    args = parser.parse_args()

    model_path = Path(args.model)
    if not model_path.exists():
        print(f"[ERROR] Model not found: {model_path}")
        print("  Run training first: python scripts/train.py")
        sys.exit(1)

    print("=" * 60)
    print("  Waste Analyzer AI — Model Export")
    print(f"  Source model: {model_path}")
    print(f"  Output dir:   {EXPORTS_DIR}")
    print(f"  Image size:   {args.imgsz}px")
    print("=" * 60)

    formats_to_export = (
        ["tflite", "coreml", "onnx"] if args.format == "all"
        else [args.format]
    )

    exporters = {
        "tflite": export_tflite,
        "coreml": export_coreml,
        "onnx":   export_onnx,
    }

    exported = []
    for fmt in formats_to_export:
        try:
            result = exporters[fmt](model_path, EXPORTS_DIR, args.imgsz)
            exported.append(fmt)
            if args.validate and result:
                validate_exported_model(Path(result), fmt)
        except Exception as e:
            print(f"  [ERROR] {fmt} export failed: {e}")

    write_model_metadata(EXPORTS_DIR, model_path)
    print_deployment_guide(EXPORTS_DIR)

    print(f"\n  Successfully exported: {', '.join(exported)}")
    print("  Next step: Integrate model into Flutter app (Phase 2)")
    print("=" * 60)


if __name__ == "__main__":
    main()
