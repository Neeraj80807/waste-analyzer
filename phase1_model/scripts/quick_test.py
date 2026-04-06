#!/usr/bin/env python3
"""
Waste Analyzer AI — Quick Field Test (No Training Required)
============================================================
Drop any garbage/dump area images into:  data/test_input/
Run this script.
Color-coded results saved to:           data/test_output/

Works immediately using YOLOv11 pretrained on COCO.
COCO objects (bottle, cup, can, etc.) are auto-mapped to waste classes.

When you have your custom-trained model, point --model to it instead.

Usage:
  pip install ultralytics opencv-python Pillow
  python scripts/quick_test.py
  python scripts/quick_test.py --model models/best/waste_yolo11n_seg_best.pt
  python scripts/quick_test.py --conf 0.3 --show
"""

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

INPUT_DIR  = ROOT / "data" / "test_input"
OUTPUT_DIR = ROOT / "data" / "test_output"
INPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# ─── Class definitions matching waste.yaml ────────────────────────────────────
CLASS_NAMES = ["organic", "plastic", "metal", "glass", "paper", "hazardous", "general"]

# BGR colors for OpenCV rendering (B, G, R)
CLASS_COLORS_BGR = {
    "organic":   (80,  175, 76),    # Green   #4CAF50
    "plastic":   (7,   193, 255),   # Yellow  #FFC107
    "metal":     (158, 158, 158),   # Gray    #9E9E9E
    "glass":     (180, 188, 0),     # Teal    #00BCD4
    "paper":     (243, 150, 33),    # Blue    #2196F3
    "hazardous": (54,  67,  244),   # Red     #F44336
    "general":   (33,  33,  33),    # Black   #212121
}

# ─── COCO class → waste class mapping ────────────────────────────────────────
# YOLOv11 pretrained on COCO knows these 80 classes.
# We map them to our 7 waste classes for immediate testing.
COCO_TO_WASTE = {
    # Organic / food
    "banana":        "organic",
    "apple":         "organic",
    "sandwich":      "organic",
    "orange":        "organic",
    "broccoli":      "organic",
    "carrot":        "organic",
    "hot dog":       "organic",
    "pizza":         "organic",
    "donut":         "organic",
    "cake":          "organic",
    "potted plant":  "organic",

    # Plastic
    "bottle":        "plastic",
    "cup":           "plastic",
    "bowl":          "plastic",
    "knife":         "plastic",
    "fork":          "plastic",
    "spoon":         "plastic",
    "backpack":      "plastic",
    "handbag":       "plastic",
    "suitcase":      "plastic",
    "frisbee":       "plastic",
    "skis":          "plastic",
    "snowboard":     "plastic",
    "toothbrush":    "plastic",

    # Metal
    "can":           "metal",
    "scissors":      "metal",
    "car":           "metal",
    "truck":         "metal",
    "bicycle":       "metal",
    "motorcycle":    "metal",

    # Glass
    "wine glass":    "glass",
    "vase":          "glass",

    # Paper
    "book":          "paper",
    "newspaper":     "paper",
    "kite":          "paper",

    # Hazardous
    "fire hydrant":  "hazardous",
    "stop sign":     "hazardous",

    # General / everything else
    "chair":         "general",
    "couch":         "general",
    "bed":           "general",
    "dining table":  "general",
    "toilet":        "general",
    "tv":            "general",
    "laptop":        "general",
    "mouse":         "general",
    "remote":        "general",
    "keyboard":      "general",
    "cell phone":    "general",
    "microwave":     "general",
    "oven":          "general",
    "toaster":       "general",
    "sink":          "general",
    "refrigerator":  "general",
    "clock":         "general",
    "teddy bear":    "general",
    "hair drier":    "general",
    "umbrella":      "general",
    "tie":           "general",
    "baseball bat":  "general",
    "baseball glove":"general",
    "skateboard":    "general",
    "surfboard":     "general",
    "tennis racket": "general",
    "person":        "general",
}


def map_coco_to_waste(coco_class_name: str) -> str:
    """Map a COCO class name to our waste class."""
    return COCO_TO_WASTE.get(coco_class_name.lower(), "general")


def draw_detections(image, result, model_names: dict, is_custom_model: bool):
    """
    Draw color-coded segmentation masks and bounding boxes on the image.
    Returns annotated image (numpy array, BGR).
    """
    import cv2
    import numpy as np

    h, w = image.shape[:2]
    overlay = image.copy()

    detections_found = []

    # ── Draw segmentation masks ───────────────────────────────────────────
    if result.masks is not None:
        masks = result.masks.data.cpu().numpy()   # (N, H, W)
        boxes = result.boxes

        for i, mask in enumerate(masks):
            cls_idx  = int(boxes.cls[i].item())
            conf     = float(boxes.conf[i].item())
            cls_name = model_names.get(cls_idx, "general")

            if is_custom_model:
                waste_class = cls_name  # already our 7 classes
            else:
                waste_class = map_coco_to_waste(cls_name)

            color_bgr = CLASS_COLORS_BGR.get(waste_class, (33, 33, 33))

            # Resize mask to image size and apply
            mask_resized = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)
            mask_bool = mask_resized > 0.5

            # Semi-transparent fill
            overlay[mask_bool] = (
                overlay[mask_bool] * 0.4 +
                np.array(color_bgr, dtype=np.float32) * 0.6
            ).astype(np.uint8)

            # Contour outline
            mask_uint8 = (mask_bool * 255).astype(np.uint8)
            contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL,
                                           cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(overlay, contours, -1, color_bgr, 2)

            # Label
            x1, y1, x2, y2 = [int(v) for v in boxes.xyxy[i].tolist()]
            label = f"{waste_class} {conf:.0%}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
            cv2.rectangle(overlay, (x1, y1 - th - 8), (x1 + tw + 4, y1), color_bgr, -1)
            text_color = (255, 255, 255) if waste_class != "plastic" else (0, 0, 0)
            cv2.putText(overlay, label, (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, text_color, 2)

            detections_found.append((waste_class, conf))

    # ── Fallback: draw boxes if no masks ─────────────────────────────────
    elif result.boxes is not None and len(result.boxes) > 0:
        for box in result.boxes:
            cls_idx  = int(box.cls.item())
            conf     = float(box.conf.item())
            cls_name = model_names.get(cls_idx, "general")
            waste_class = cls_name if is_custom_model else map_coco_to_waste(cls_name)
            color_bgr = CLASS_COLORS_BGR.get(waste_class, (33, 33, 33))

            x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
            # Fill rect semi-transparent
            roi = overlay[y1:y2, x1:x2]
            colored = roi.copy()
            colored[:] = color_bgr
            overlay[y1:y2, x1:x2] = cv2.addWeighted(roi, 0.5, colored, 0.5, 0)
            cv2.rectangle(overlay, (x1, y1), (x2, y2), color_bgr, 2)

            label = f"{waste_class} {conf:.0%}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
            cv2.rectangle(overlay, (x1, y1 - th - 8), (x1 + tw + 4, y1), color_bgr, -1)
            text_color = (255, 255, 255) if waste_class != "plastic" else (0, 0, 0)
            cv2.putText(overlay, label, (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, text_color, 2)
            detections_found.append((waste_class, conf))

    return overlay, detections_found


def draw_legend(image, detected_classes: set):
    """Draw a color legend panel in the bottom-right corner."""
    import cv2
    import numpy as np

    h, w = image.shape[:2]
    legend_w = 210
    row_h    = 28
    padding  = 10
    legend_h = padding + len(CLASS_NAMES) * row_h + padding

    # Dark background panel
    x0 = w - legend_w - 10
    y0 = h - legend_h - 10
    cv2.rectangle(image, (x0, y0), (x0 + legend_w, y0 + legend_h),
                  (20, 20, 20), -1)
    cv2.rectangle(image, (x0, y0), (x0 + legend_w, y0 + legend_h),
                  (100, 100, 100), 1)

    for i, cls_name in enumerate(CLASS_NAMES):
        color = CLASS_COLORS_BGR[cls_name]
        y = y0 + padding + i * row_h
        # Color swatch
        cv2.rectangle(image, (x0 + 8, y + 4), (x0 + 24, y + 20), color, -1)
        # Active marker
        is_active = cls_name in detected_classes
        text_color = (255, 255, 255) if is_active else (130, 130, 130)
        marker = ">" if is_active else " "
        cv2.putText(image, f"{marker} {cls_name}", (x0 + 30, y + 16),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, text_color, 1)

    return image


def draw_header(image, img_path: str, n_detections: int,
                inference_ms: float, model_label: str):
    """Draw info header bar at the top."""
    import cv2
    import numpy as np

    bar_h = 36
    cv2.rectangle(image, (0, 0), (image.shape[1], bar_h), (20, 20, 20), -1)
    text = (f"Waste Analyzer AI  |  {Path(img_path).name}  |  "
            f"{n_detections} detections  |  {inference_ms:.0f}ms  |  {model_label}")
    cv2.putText(image, text, (10, 24),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
    return image


def process_images(model_path: str | None, conf: float,
                   show: bool, save_json: bool):
    """Main processing loop."""
    import cv2
    from ultralytics import YOLO

    # Find images
    images = [p for p in INPUT_DIR.iterdir()
              if p.suffix.lower() in SUPPORTED_EXTS]

    if not images:
        print(f"\n[!] No images found in: {INPUT_DIR}")
        print("    Drop any .jpg or .png images there and re-run.\n")
        print("    Quick way to get test images:")
        print("    - Search Google Images for 'garbage dump area'")
        print("    - Download 5-10 images to the folder above")
        print("    - Run: python scripts/quick_test.py")
        return

    # Load model
    if model_path:
        mp = Path(model_path)
        if not mp.exists():
            print(f"[ERROR] Model not found: {mp}")
            sys.exit(1)
        model = YOLO(str(mp))
        is_custom = True
        model_label = f"Custom: {mp.name}"
        print(f"  Model: {model_label}")
    else:
        # Use pretrained YOLOv11 nano segmentation on COCO
        model = YOLO("yolo11n-seg.pt")   # auto-downloads ~6MB
        is_custom = False
        model_label = "Pretrained COCO (YOLOv11n-seg)"
        print(f"  Model: {model_label}")
        print("  Note: Using COCO mapping — classes like bottle→plastic,")
        print("        food→organic, etc.  Train custom model for better results.")

    print(f"\n  Found {len(images)} image(s) in: {INPUT_DIR}")
    print(f"  Results → {OUTPUT_DIR}\n")

    all_results = []
    model_names = model.names  # {0: 'person', 1: 'bicycle', ...}

    for img_path in sorted(images):
        print(f"  Processing: {img_path.name}")

        img = cv2.imread(str(img_path))
        if img is None:
            print(f"    [WARN] Cannot read image — skipping")
            continue

        # Run inference
        t0 = time.perf_counter()
        results = model(img, conf=conf, verbose=False)
        inference_ms = (time.perf_counter() - t0) * 1000
        result = results[0]

        # Draw overlays
        annotated, detections = draw_detections(img.copy(), result,
                                                model_names, is_custom)
        detected_classes = {d[0] for d in detections}

        # Legend + header
        draw_legend(annotated, detected_classes)
        draw_header(annotated, str(img_path), len(detections),
                    inference_ms, model_label)

        # Save output
        out_path = OUTPUT_DIR / f"result_{img_path.stem}.jpg"
        cv2.imwrite(str(out_path), annotated, [cv2.IMWRITE_JPEG_QUALITY, 95])

        # Print summary
        if detections:
            by_class: dict[str, list] = {}
            for cls, conf_score in detections:
                by_class.setdefault(cls, []).append(conf_score)
            summary = "  |  ".join(
                f"{cls}×{len(scores)} ({sum(scores)/len(scores):.0%})"
                for cls, scores in sorted(by_class.items())
            )
            print(f"    {len(detections)} detections: {summary}")
            print(f"    Inference: {inference_ms:.0f}ms  →  saved: {out_path.name}")
        else:
            print(f"    No detections (try --conf {max(0.1, conf-0.1):.1f})")

        all_results.append({
            "image": img_path.name,
            "detections": len(detections),
            "inference_ms": round(inference_ms, 1),
            "classes_found": sorted(list(detected_classes)),
        })

        if show:
            cv2.imshow(f"Waste Analyzer — {img_path.name}", annotated)
            cv2.waitKey(0)
            cv2.destroyAllWindows()

    # ── Final report ──────────────────────────────────────────────────────
    print("\n" + "=" * 55)
    print("  RESULTS SUMMARY")
    print("=" * 55)
    total_det = sum(r["detections"] for r in all_results)
    avg_ms    = sum(r["inference_ms"] for r in all_results) / max(len(all_results), 1)
    print(f"  Images processed : {len(all_results)}")
    print(f"  Total detections : {total_det}")
    print(f"  Avg inference    : {avg_ms:.0f}ms")

    all_classes: dict[str, int] = {}
    for r in all_results:
        for c in r["classes_found"]:
            all_classes[c] = all_classes.get(c, 0) + 1
    if all_classes:
        print(f"\n  Waste types detected:")
        for cls, count in sorted(all_classes.items(), key=lambda x: -x[1]):
            bar = "█" * count
            color_note = ""
            if cls == "organic":   color_note = "(Green overlay)"
            elif cls == "plastic": color_note = "(Yellow overlay)"
            elif cls == "metal":   color_note = "(Gray overlay)"
            elif cls == "glass":   color_note = "(Teal overlay)"
            elif cls == "paper":   color_note = "(Blue overlay)"
            elif cls == "hazardous": color_note = "(Red overlay)"
            else:                  color_note = "(Black overlay)"
            print(f"    {cls:<12} {bar:<20} {count} image(s) {color_note}")

    print(f"\n  Output images: {OUTPUT_DIR}")
    print("=" * 55)

    if not is_custom:
        print("\n  TIP: For better accuracy on real dump areas,")
        print("  train the custom model:")
        print("    python scripts/train.py")
        print("  Then re-run with:")
        print("    python scripts/quick_test.py --model models/best/waste_yolo11n_seg_best.pt")


def main():
    parser = argparse.ArgumentParser(
        description="Quick waste detection test on local images")
    parser.add_argument("--model", type=str, default=None,
                        help="Path to custom .pt model (default: pretrained COCO)")
    parser.add_argument("--conf",  type=float, default=0.25,
                        help="Detection confidence threshold (default 0.25)")
    parser.add_argument("--show",  action="store_true",
                        help="Show result windows interactively")
    parser.add_argument("--input", type=str, default=None,
                        help="Override input folder path")
    args = parser.parse_args()

    global INPUT_DIR, OUTPUT_DIR
    if args.input:
        INPUT_DIR = Path(args.input)

    print("=" * 55)
    print("  Waste Analyzer AI — Quick Image Test")
    print("=" * 55)
    print(f"  Input:  {INPUT_DIR}")
    print(f"  Output: {OUTPUT_DIR}")
    print(f"  Conf:   {args.conf}")

    process_images(args.model, args.conf, args.show, save_json=True)


if __name__ == "__main__":
    main()
