"""
integrate_datasets.py
Copies available prescription datasets into the correct ScriptCare project structure.
Run from: d:\\SCare\\ScriptCare\\
"""

import os
import shutil
import glob
from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────
DATASETS_BASE = Path(r"d:\SCare\Datasets")
PROJECT_RAW   = Path(r"d:\SCare\ScriptCare\data\raw")

SOURCES = {
    "handwritten_collection": {
        "src": DATASETS_BASE / "Handwritten Medical Prescriptions Collection",
        "dst": PROJECT_RAW / "real_prescriptions" / "handwritten_collection",
        "pattern": "*.jpg",
    },
    "bd_training": {
        "src": DATASETS_BASE / "Doctor's Handwritten Prescription BD dataset" / "Training",
        "dst": PROJECT_RAW / "real_prescriptions" / "bd_prescriptions" / "train",
        "pattern": "**/*",
    },
    "bd_validation": {
        "src": DATASETS_BASE / "Doctor's Handwritten Prescription BD dataset" / "Validation",
        "dst": PROJECT_RAW / "real_prescriptions" / "bd_prescriptions" / "val",
        "pattern": "**/*",
    },
    "bd_testing": {
        "src": DATASETS_BASE / "Doctor's Handwritten Prescription BD dataset" / "Testing",
        "dst": PROJECT_RAW / "real_prescriptions" / "bd_prescriptions" / "test",
        "pattern": "**/*",
    },
    "drugbank": {
        "src": DATASETS_BASE / "drugbank_all_drugbank_vocabulary.csv" / "drugbank vocabulary.csv",
        "dst": PROJECT_RAW / "drugbank" / "drugbank_vocabulary.csv",
        "is_file": True,
    },
}

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif"}


def copy_directory(src: Path, dst: Path, pattern: str = "**/*"):
    """Recursively copy all image files from src to dst."""
    dst.mkdir(parents=True, exist_ok=True)
    files = list(src.glob(pattern)) if pattern != "*.jpg" else list(src.glob("*.jpg")) + list(src.glob("*.jpeg")) + list(src.glob("*.png"))
    count = 0
    for f in files:
        if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS:
            dest_file = dst / f.name
            if not dest_file.exists():
                shutil.copy2(f, dest_file)
            count += 1
    return count


def copy_file(src: Path, dst: Path):
    """Copy a single file."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        shutil.copy2(src, dst)
    return 1


def main():
    total_images = 0
    print("=" * 60)
    print("ScriptCare Dataset Integration")
    print("=" * 60)

    for name, config in SOURCES.items():
        src = config["src"]
        dst = config["dst"]

        if not src.exists():
            print(f"[WARN]  Source not found: {src}")
            continue

        if config.get("is_file"):
            n = copy_file(src, dst)
            print(f"[OK]    {name}: copied file → {dst}")
        else:
            pattern = config.get("pattern", "**/*")
            n = copy_directory(src, dst, pattern)
            total_images += n
            print(f"[OK]    {name}: {n} images → {dst}")

    print("-" * 60)
    print(f"Total images integrated: {total_images}")
    print("DrugBank vocabulary: data/raw/drugbank/drugbank_vocabulary.csv")
    print("\nNext step: Run scripts/fetch_fda_drugs.py to download FDA data")


if __name__ == "__main__":
    main()
