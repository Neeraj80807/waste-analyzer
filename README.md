# Waste Analyzer AI

AI-powered waste detection and segregation system using YOLOv11 instance segmentation.

Point your phone camera at any dump/garbage area → the app highlights each type of waste with a distinct color in real time.

## Color Coding
| Waste Type | Color | Hex |
|---|---|---|
| Organic / Vegetable | 🟢 Green | `#4CAF50` |
| Plastic | 🟡 Yellow | `#FFC107` |
| Metal | ⚫ Gray | `#9E9E9E` |
| Glass | 🔵 Teal | `#00BCD4` |
| Paper / Cardboard | 🔵 Blue | `#2196F3` |
| Hazardous / E-waste | 🔴 Red | `#F44336` |
| General / Mixed | ⚫ Black | `#212121` |

## Project Structure
```
waste_analyzer/
├── docs/                        ← Research document (DOCX)
├── phase1_model/                ← AI model training pipeline (Python)
│   ├── configs/                 ← waste.yaml + train_config.yaml
│   ├── scripts/                 ← download → prepare → train → eval → export
│   ├── utils/label_mapper.py    ← maps dataset labels to 7 unified classes
│   ├── exports/                 ← tflite / coreml / onnx model files
│   └── notebooks/               ← Google Colab training guide
└── waste_analyzer_app/          ← Flutter mobile app (Android + iOS)
    ├── lib/main.dart
    ├── lib/screens/             ← camera + results screens
    ├── lib/widgets/             ← color overlay painter
    └── assets/models/           ← place waste_model.tflite here
```

## Quick Start

### Test with images right now (no training needed)
```bash
cd phase1_model
pip install ultralytics opencv-python Pillow
# Drop garbage images into data/test_input/
python scripts/quick_test.py
# Color-coded results → data/test_output/
```

### Train custom model (Google Colab recommended)
```bash
pip install -r phase1_model/requirements.txt
python phase1_model/scripts/download_datasets.py
python phase1_model/scripts/prepare_dataset.py
python phase1_model/scripts/train.py
python phase1_model/scripts/export_model.py
```

### Run Flutter app
```bash
# 1. Copy phase1_model/exports/tflite/waste_model.tflite
#    → waste_analyzer_app/assets/models/waste_model.tflite
cd waste_analyzer_app
flutter pub get
flutter run
```

## Roadmap
- [x] Phase 0 — Research & color coding system
- [x] Phase 1 — AI model training pipeline
- [x] Phase 2 — Flutter app (camera + color overlays)
- [ ] Phase 3 — Field testing at dump ground
- [ ] Phase 4 — Model improvement with field data
- [ ] Phase 5 — Analytics, GPS mapping, offline mode
- [ ] Phase 6 — Robot integration (NVIDIA Jetson + ROS2)

## Tech Stack
- **Model**: YOLOv11n-seg (instance segmentation)
- **Training**: Python + Ultralytics + Google Colab
- **Mobile**: Flutter (Android + iOS)
- **On-device AI**: TFLite (Android) / Core ML (iOS)
- **Datasets**: TACO, TrashBox, RealWaste, DetectWaste
