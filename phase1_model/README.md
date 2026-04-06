# Waste Analyzer AI — Phase 1: AI Model Training

YOLOv11 instance segmentation model for 7-class waste detection.

## Quick Start

```bash
cd waste_analyzer/phase1_model

# 1. Install dependencies
pip install -r requirements.txt

# 2. Download datasets
python scripts/download_datasets.py

# 3. Prepare unified dataset
python scripts/prepare_dataset.py

# 4. Train model
python scripts/train.py

# 5. Evaluate
python scripts/evaluate_model.py --visualize

# 6. Export for mobile
python scripts/export_model.py
```

## 7 Waste Classes & Colors

| Class | Color | Hex |
|-------|-------|-----|
| organic | Green | #4CAF50 |
| plastic | Yellow | #FFC107 |
| metal | Gray | #9E9E9E |
| glass | Teal | #00BCD4 |
| paper | Blue | #2196F3 |
| hazardous | Red | #F44336 |
| general | Black | #212121 |

## Google Colab Training
Open `notebooks/colab_training.py` and copy cells into a Colab notebook with GPU runtime.

## Directory Structure

```
phase1_model/
├── configs/
│   ├── waste.yaml           # Dataset config (classes, colors, paths)
│   └── train_config.yaml    # Training hyperparameters
├── data/
│   ├── raw/                 # Downloaded raw datasets
│   ├── processed/           # Unified YOLO-format dataset
│   └── augmented/           # (optional) augmented copies
├── scripts/
│   ├── download_datasets.py # Download TACO, TrashBox, RealWaste, DetectWaste
│   ├── prepare_dataset.py   # Merge + remap all datasets → unified format
│   ├── train.py             # Train YOLOv11n-seg
│   ├── evaluate_model.py    # Evaluate + field readiness check
│   └── export_model.py      # Export TFLite / CoreML / ONNX
├── models/
│   ├── best/                # Best trained model weights
│   └── checkpoints/         # Periodic checkpoints
├── exports/
│   ├── tflite/              # Android model (LiteRT)
│   ├── coreml/              # iOS model
│   └── onnx/                # Cross-platform model
├── notebooks/
│   └── colab_training.py    # Google Colab training guide
├── utils/
│   └── label_mapper.py      # Maps heterogeneous labels → 7 unified classes
├── tests/
│   └── test_label_mapper.py # Unit tests
└── requirements.txt
```
