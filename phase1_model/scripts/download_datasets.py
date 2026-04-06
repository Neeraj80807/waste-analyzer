#!/usr/bin/env python3
"""
Waste Analyzer AI — Dataset Downloader
Downloads and organizes all training datasets into data/raw/

Datasets:
  1. TACO         — Real-world litter, COCO segmentation format
  2. TrashBox      — 17,785 images, 7 classes (detection)
  3. RealWaste     — 4,752 real-world images, 9 classes (classification → converted)
  4. DetectWaste   — 28,000+ unified detection dataset

Usage:
  python scripts/download_datasets.py [--dataset all|taco|trashbox|realwaste|detectwaste]
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def run(cmd: list[str], cwd=None):
    print(f"  $ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd, capture_output=False, text=True)
    if result.returncode != 0:
        print(f"  [WARNING] Command exited with code {result.returncode}")
    return result.returncode


def download_file(url: str, dest: Path, desc: str = ""):
    if dest.exists():
        print(f"  [SKIP] {dest.name} already exists")
        return
    print(f"  Downloading {desc or dest.name} ...")
    try:
        urllib.request.urlretrieve(url, dest)
        print(f"  [OK] Saved to {dest}")
    except Exception as e:
        print(f"  [ERROR] Failed to download {url}: {e}")
        raise


# ─── TACO ─────────────────────────────────────────────────────────────────────
def download_taco():
    """
    TACO (Trash Annotations in Context)
    GitHub: https://github.com/pedropro/TACO
    ~1,500 images with COCO-format instance segmentation masks
    """
    taco_dir = RAW_DIR / "taco"
    if taco_dir.exists() and any(taco_dir.iterdir()):
        print("[SKIP] TACO already downloaded")
        return

    print("\n[1/4] Downloading TACO dataset...")
    taco_dir.mkdir(exist_ok=True)

    # Clone TACO repo (contains download script)
    if not (taco_dir / "TACO").exists():
        run(["git", "clone", "--depth=1",
             "https://github.com/pedropro/TACO.git",
             str(taco_dir / "TACO")])

    # Run TACO downloader (downloads ~1,500 images from Flickr)
    taco_data_dir = taco_dir / "TACO" / "data"
    taco_data_dir.mkdir(exist_ok=True)
    downloader = taco_dir / "TACO" / "downloader.py"
    if downloader.exists():
        run([sys.executable, str(downloader),
             "--dataset_path", str(taco_data_dir),
             "--batch", "all"],
            cwd=str(taco_dir / "TACO"))
    else:
        print("  [INFO] TACO downloader not found — download manually via:")
        print("         https://github.com/pedropro/TACO")

    print("[OK] TACO download complete")


# ─── TRASHBOX ─────────────────────────────────────────────────────────────────
def download_trashbox():
    """
    TrashBox — 17,785 images across 7 categories
    GitHub: https://github.com/nikhilvenkatkumsetty/TrashBox
    Categories: glass, plastic, metal, e-waste, cardboard, paper, medical
    """
    trashbox_dir = RAW_DIR / "trashbox"
    if trashbox_dir.exists() and any(trashbox_dir.iterdir()):
        print("[SKIP] TrashBox already downloaded")
        return

    print("\n[2/4] Downloading TrashBox dataset...")
    trashbox_dir.mkdir(exist_ok=True)

    run(["git", "clone", "--depth=1",
         "https://github.com/nikhilvenkatkumsetty/TrashBox.git",
         str(trashbox_dir / "TrashBox")])

    print("[OK] TrashBox download complete")
    print("  [INFO] Full image set requires Kaggle API or manual download:")
    print("         https://www.kaggle.com/datasets/nikhilvenkatkumsetty/trashbox")


# ─── REALWASTE ────────────────────────────────────────────────────────────────
def download_realwaste():
    """
    RealWaste — 4,752 real-world images, 9 classes
    Paper: https://www.mdpi.com/2078-2489/14/12/633
    Categories: cardboard, food_organics, glass, metal, misc_trash,
                paper, plastic, textile, vegetation
    Available on: https://github.com/garythung/trashnet (see paper for RealWaste link)
    """
    realwaste_dir = RAW_DIR / "realwaste"
    if realwaste_dir.exists() and any(realwaste_dir.iterdir()):
        print("[SKIP] RealWaste already downloaded")
        return

    print("\n[3/4] Downloading RealWaste dataset...")
    realwaste_dir.mkdir(exist_ok=True)

    # RealWaste is available on Mendeley Data
    print("  [INFO] RealWaste dataset must be downloaded manually from:")
    print("         https://data.mendeley.com/datasets/fm2hk9dfsm/1")
    print("         After downloading, extract to: data/raw/realwaste/")
    print("         Expected structure:")
    print("           data/raw/realwaste/")
    print("             cardboard/   food_organics/  glass/  metal/")
    print("             misc_trash/  paper/          plastic/ textile/ vegetation/")


# ─── DETECTWASTE ──────────────────────────────────────────────────────────────
def download_detectwaste():
    """
    DetectWaste — 28,000+ images, unified detection labels
    GitHub: https://github.com/AgaMiko/waste-datasets-review
    Best dataset for robust multi-source training
    """
    detectwaste_dir = RAW_DIR / "detectwaste"
    if detectwaste_dir.exists() and any(detectwaste_dir.iterdir()):
        print("[SKIP] DetectWaste already downloaded")
        return

    print("\n[4/4] Downloading DetectWaste dataset...")
    detectwaste_dir.mkdir(exist_ok=True)

    run(["git", "clone", "--depth=1",
         "https://github.com/AgaMiko/waste-datasets-review.git",
         str(detectwaste_dir / "review")])

    print("  [INFO] Full DetectWaste dataset is available at:")
    print("         https://huggingface.co/datasets/detectwaste/detectwaste")
    print("         Install: pip install huggingface_hub")
    print("         Then:    python scripts/download_datasets.py --hf_detectwaste")


def download_detectwaste_hf():
    """Download DetectWaste from Hugging Face Hub."""
    try:
        from huggingface_hub import snapshot_download
        dest = RAW_DIR / "detectwaste" / "dataset"
        dest.mkdir(parents=True, exist_ok=True)
        print("  Downloading DetectWaste from Hugging Face Hub...")
        snapshot_download(
            repo_id="detectwaste/detectwaste",
            repo_type="dataset",
            local_dir=str(dest),
        )
        print(f"  [OK] Saved to {dest}")
    except ImportError:
        print("  [ERROR] huggingface_hub not installed. Run: pip install huggingface_hub")
    except Exception as e:
        print(f"  [ERROR] {e}")


# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Download waste detection datasets")
    parser.add_argument("--dataset", default="all",
                        choices=["all", "taco", "trashbox", "realwaste", "detectwaste"],
                        help="Which dataset to download")
    parser.add_argument("--hf_detectwaste", action="store_true",
                        help="Download DetectWaste from Hugging Face Hub")
    args = parser.parse_args()

    print("=" * 60)
    print("  Waste Analyzer AI — Dataset Downloader")
    print(f"  Saving to: {RAW_DIR}")
    print("=" * 60)

    if args.hf_detectwaste:
        download_detectwaste_hf()
        return

    if args.dataset in ("all", "taco"):
        download_taco()
    if args.dataset in ("all", "trashbox"):
        download_trashbox()
    if args.dataset in ("all", "realwaste"):
        download_realwaste()
    if args.dataset in ("all", "detectwaste"):
        download_detectwaste()

    print("\n" + "=" * 60)
    print("  Download step complete.")
    print("  Next step: python scripts/prepare_dataset.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
