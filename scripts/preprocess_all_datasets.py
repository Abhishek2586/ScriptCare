"""
preprocess_all_datasets.py  –  ScriptCare
Processes all raw prescription images through the preprocessing pipeline.

Run from: d:\\SCare\\ScriptCare\\
"""

import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.preprocessing.preprocessor import Preprocessor

ROOT     = Path(r"d:\SCare\ScriptCare")
RAW_DIR  = ROOT / "data/raw/real_prescriptions"
PREP_DIR = ROOT / "data/preprocessed"
CONFIG   = ROOT / "configs/preprocessing_config.yaml"


def main():
    print("=" * 60)
    print("ScriptCare – Preprocess All Datasets")
    print("=" * 60)

    pp = Preprocessor(CONFIG)

    sources = [
        ("handwritten_collection", RAW_DIR / "handwritten_collection"),
        ("bd_train",               RAW_DIR / "bd_prescriptions/train"),
        ("bd_val",                 RAW_DIR / "bd_prescriptions/val"),
        ("bd_test",                RAW_DIR / "bd_prescriptions/test"),
        ("crowdsourced",           RAW_DIR / "crowdsourced"),
    ]

    total_stats = {"total": 0, "success": 0, "rejected": 0, "failed": 0}

    for name, src_dir in sources:
        if not src_dir.exists():
            print(f"\n[SKIP] {name} – not found")
            continue

        dst_dir = PREP_DIR / name
        print(f"\nProcessing: {name}")
        print(f"  Source : {src_dir}")
        print(f"  Output : {dst_dir}")

        stats = pp.process_directory(src_dir, dst_dir)
        for k in total_stats:
            total_stats[k] += stats.get(k, 0)

    print("\n── Overall Summary ──")
    for k, v in total_stats.items():
        print(f"  {k:10}: {v}")
    print("\nNext step: Run scripts/create_train_val_test_split.py")


if __name__ == "__main__":
    main()
