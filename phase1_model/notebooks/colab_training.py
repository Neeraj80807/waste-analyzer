# ─────────────────────────────────────────────────────────────────────────────
# Waste Analyzer AI — Google Colab Training Notebook
# Copy-paste each cell into a Colab notebook (Runtime → GPU: A100 or T4)
# ─────────────────────────────────────────────────────────────────────────────
#
# HOW TO USE:
# 1. Go to https://colab.research.google.com
# 2. New notebook → Runtime → Change runtime type → GPU (T4 or A100)
# 3. Copy each CELL section below into separate Colab cells
# 4. Run cells top to bottom
#
# ─────────────────────────────────────────────────────────────────────────────

# ═══════════════════════════════════════════════════════════
# CELL 1 — Check GPU and install dependencies
# ═══════════════════════════════════════════════════════════
"""
!nvidia-smi
!pip install -q ultralytics roboflow huggingface_hub

import torch
print(f"PyTorch: {torch.__version__}")
print(f"CUDA available: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    print(f"VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
"""

# ═══════════════════════════════════════════════════════════
# CELL 2 — Mount Google Drive (to save checkpoints)
# ═══════════════════════════════════════════════════════════
"""
from google.colab import drive
drive.mount('/content/drive')

import os
SAVE_DIR = '/content/drive/MyDrive/waste_analyzer_models'
os.makedirs(SAVE_DIR, exist_ok=True)
print(f"Checkpoints will be saved to: {SAVE_DIR}")
"""

# ═══════════════════════════════════════════════════════════
# CELL 3 — Clone waste_analyzer project from GitHub
#          (push your local project to GitHub first, or upload manually)
# ═══════════════════════════════════════════════════════════
"""
# Option A: Clone from GitHub
# !git clone https://github.com/YOUR_USERNAME/waste_analyzer.git
# %cd waste_analyzer/phase1_model

# Option B: Upload zip manually
# from google.colab import files
# uploaded = files.upload()  # upload phase1_model.zip
# !unzip phase1_model.zip -d /content/waste_analyzer/
# %cd /content/waste_analyzer/phase1_model

# Option C: Download from Google Drive
# !cp /content/drive/MyDrive/waste_analyzer/phase1_model.zip .
# !unzip phase1_model.zip
"""

# ═══════════════════════════════════════════════════════════
# CELL 4 — Download datasets
# ═══════════════════════════════════════════════════════════
"""
import os
os.chdir('/content/waste_analyzer/phase1_model')

# Option A: Auto-download via script
!python scripts/download_datasets.py --dataset taco
!python scripts/download_datasets.py --dataset trashbox

# Option B: Download DetectWaste from Hugging Face (28,000+ images)
from huggingface_hub import snapshot_download
snapshot_download(
    repo_id="detectwaste/detectwaste",
    repo_type="dataset",
    local_dir="data/raw/detectwaste/dataset"
)

# Option C: Download from Roboflow (if you have a project set up)
# from roboflow import Roboflow
# rf = Roboflow(api_key="YOUR_API_KEY")
# project = rf.workspace("YOUR_WORKSPACE").project("waste-detection")
# dataset = project.version(1).download("yolov8")
"""

# ═══════════════════════════════════════════════════════════
# CELL 5 — Prepare unified dataset
# ═══════════════════════════════════════════════════════════
"""
!python scripts/prepare_dataset.py --datasets all --split 0.8 0.1 0.1

# Check class distribution
import json
stats = json.load(open('data/processed/stats.json'))
print(f"Total objects: {stats['total_objects']:,}")
for cls, info in stats['class_distribution'].items():
    bar = '█' * (info['percent'] // 2)
    print(f"  {cls:<12} {info['count']:>7,}  ({info['percent']:>5.1f}%)  {bar}")
"""

# ═══════════════════════════════════════════════════════════
# CELL 6 — Train YOLOv11 model
# ═══════════════════════════════════════════════════════════
"""
from ultralytics import YOLO
import yaml

# Load our training config
with open('configs/train_config.yaml') as f:
    cfg = yaml.safe_load(f)

# Load YOLOv11 nano segmentation (pretrained on COCO for transfer learning)
model = YOLO('yolo11n-seg.pt')

# Train
results = model.train(
    data     = 'data/processed/dataset.yaml',
    task     = 'segment',
    epochs   = 100,
    imgsz    = 640,
    batch    = 16,          # Use 8 if T4 runs out of memory
    device   = 0,           # GPU
    project  = 'models',
    name     = 'waste_v1',
    optimizer= 'AdamW',
    lr0      = 0.001,
    mosaic   = 1.0,
    copy_paste = 0.1,
    degrees  = 15.0,
    patience = 25,
    save_period = 10,
)

print(f"\\nTraining complete!")
print(f"Best weights: {results.save_dir}/weights/best.pt")
print(f"mAP@50: {results.results_dict.get('metrics/mAP50(B)', 0):.4f}")
"""

# ═══════════════════════════════════════════════════════════
# CELL 7 — Evaluate model
# ═══════════════════════════════════════════════════════════
"""
from ultralytics import YOLO

model = YOLO('models/waste_v1/weights/best.pt')

# Validate on test split
metrics = model.val(data='data/processed/dataset.yaml', split='test')

print(f"\\nmAP@50 (Box):  {metrics.box.map50:.4f}")
print(f"mAP@50-95:     {metrics.box.map:.4f}")
print(f"mAP@50 (Mask): {metrics.seg.map50:.4f}")

# Per-class mAP
print("\\nPer-class mAP@50:")
for i, (name, ap) in enumerate(zip(metrics.names.values(), metrics.box.ap50)):
    print(f"  {name:<12} {ap:.4f}")
"""

# ═══════════════════════════════════════════════════════════
# CELL 8 — Export models
# ═══════════════════════════════════════════════════════════
"""
from ultralytics import YOLO

model = YOLO('models/waste_v1/weights/best.pt')

# TFLite INT8 for Android
tflite_path = model.export(format='tflite', int8=True, imgsz=640, nms=True)
print(f"TFLite: {tflite_path}")

# Core ML for iOS
coreml_path = model.export(format='coreml', half=True, imgsz=640, nms=True)
print(f"CoreML: {coreml_path}")

# ONNX for cross-platform
onnx_path = model.export(format='onnx', imgsz=640, simplify=True)
print(f"ONNX: {onnx_path}")
"""

# ═══════════════════════════════════════════════════════════
# CELL 9 — Save to Google Drive + download
# ═══════════════════════════════════════════════════════════
"""
import shutil, os

DRIVE_SAVE = '/content/drive/MyDrive/waste_analyzer_models/v1'
os.makedirs(DRIVE_SAVE, exist_ok=True)

# Copy best weights
shutil.copy('models/waste_v1/weights/best.pt',    f'{DRIVE_SAVE}/waste_yolo11n_seg_best.pt')
shutil.copy('models/waste_v1/weights/last.pt',    f'{DRIVE_SAVE}/waste_yolo11n_seg_last.pt')

# Copy exports
for fmt in ['tflite', 'coreml', 'onnx']:
    src = f'exports/{fmt}'
    if os.path.exists(src):
        shutil.copytree(src, f'{DRIVE_SAVE}/{fmt}', dirs_exist_ok=True)

print(f"Saved to Google Drive: {DRIVE_SAVE}")

# Download directly to local machine
from google.colab import files
files.download('models/waste_v1/weights/best.pt')
"""

# ═══════════════════════════════════════════════════════════
# CELL 10 — Quick inference test (sanity check)
# ═══════════════════════════════════════════════════════════
"""
from ultralytics import YOLO
from PIL import Image
import matplotlib.pyplot as plt
import numpy as np

model = YOLO('models/waste_v1/weights/best.pt')

# Test on a sample image from validation set
import glob
test_imgs = glob.glob('data/processed/images/val/*.jpg')[:3]

results = model(test_imgs, conf=0.25, verbose=False)

fig, axes = plt.subplots(1, len(results), figsize=(6 * len(results), 5))
if len(results) == 1:
    axes = [axes]

for ax, result in zip(axes, results):
    annotated = result.plot(masks=True, boxes=True, conf=True)
    ax.imshow(annotated[:, :, ::-1])  # BGR → RGB
    ax.axis('off')
    detections = [(model.names[int(b.cls)], float(b.conf))
                  for b in result.boxes] if result.boxes else []
    ax.set_title('\\n'.join([f"{n}: {c:.2f}" for n, c in detections[:3]]),
                 fontsize=8)

plt.tight_layout()
plt.savefig('sample_inference.png', dpi=150, bbox_inches='tight')
plt.show()
print("Sample inference complete!")
"""
