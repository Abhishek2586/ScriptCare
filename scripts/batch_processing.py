"""
batch_processing.py
===================
Person 1 – Data Engineer & Preprocessing Specialist
ScriptCare Project

Batch processing script that runs the full preprocessing pipeline across
all raw dataset images and exports them into the annotated split folders.

Usage:
    python scripts/batch_processing.py                        # Process all
    python scripts/batch_processing.py --source kaggle_medical
    python scripts/batch_processing.py --split train --dry-run
    python scripts/batch_processing.py --quality-only         # Quality check only
"""

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path

# Allow running from repo root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cv2
import numpy as np

# ──────────────────────────────────────────────────────────────────────────────
# Logging
# ──────────────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/batch_processing.log", mode="a"),
    ],
)
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Paths
# ──────────────────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).resolve().parent.parent
RAW_DIR     = BASE_DIR / "data" / "raw"
PREPROC_DIR = BASE_DIR / "data" / "preprocessed"
SPLITS_DIR  = BASE_DIR / "data"

SOURCE_DIRS = {
    "kaggle_medical":   RAW_DIR / "kaggle_medical",
    "bd_prescriptions": RAW_DIR / "real_prescriptions" / "bd_prescriptions",
    "synthetic":        BASE_DIR / "data" / "synthetic" / "images",
}

SPLIT_DIRS = {
    "train": SPLITS_DIR / "train" / "images",
    "val":   SPLITS_DIR / "val"   / "images",
    "test":  SPLITS_DIR / "test"  / "images",
}

ANNOTATION_FILES = {
    "train": SPLITS_DIR / "train" / "annotations.json",
    "val":   SPLITS_DIR / "val"   / "annotations.json",
    "test":  SPLITS_DIR / "test"  / "annotations.json",
}


# ──────────────────────────────────────────────────────────────────────────────
# Core Image Processing
# ──────────────────────────────────────────────────────────────────────────────
def compute_quality_score(image: np.ndarray) -> float:
    """
    Heuristic quality score in [0, 1].
    Combines sharpness (Laplacian variance) and brightness range checks.
    """
    if image is None or image.size == 0:
        return 0.0

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image

    # Sharpness
    lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    sharpness = min(lap_var / 500.0, 1.0)

    # Brightness check (avoid completely black/white images)
    mean_val = gray.mean()
    brightness_ok = 1.0 if 30 < mean_val < 230 else 0.3

    # Resolution check (prefer images >= 200x200)
    h, w = gray.shape
    resolution_ok = 1.0 if (h >= 200 and w >= 200) else 0.5

    score = (sharpness * 0.6) + (brightness_ok * 0.25) + (resolution_ok * 0.15)
    return round(float(min(score, 1.0)), 4)


def preprocess_image(image: np.ndarray, config: dict) -> np.ndarray:
    """
    Full preprocessing pipeline:
      1. Bilateral denoise
      2. Skew correction
      3. Adaptive thresholding (CLAHE)
      4. Normalization to target size
    """
    target_size = config.get("target_size", 1024)

    # 1. Denoise
    denoised = cv2.bilateralFilter(image, d=9, sigmaColor=75, sigmaSpace=75)

    # 2. Convert to grayscale for processing
    gray = cv2.cvtColor(denoised, cv2.COLOR_BGR2GRAY)

    # 3. Deskew via Hough lines
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    lines = cv2.HoughLines(edges, 1, np.pi / 180, threshold=100)
    if lines is not None:
        angles = [line[0][1] * 180 / np.pi - 90 for line in lines[:20]]
        median_angle = float(np.median(angles))
        if abs(median_angle) < 15:
            h, w = gray.shape
            M = cv2.getRotationMatrix2D((w // 2, h // 2), median_angle, 1.0)
            denoised = cv2.warpAffine(denoised, M, (w, h),
                                      flags=cv2.INTER_CUBIC,
                                      borderMode=cv2.BORDER_REPLICATE)
            gray = cv2.cvtColor(denoised, cv2.COLOR_BGR2GRAY)

    # 4. CLAHE contrast enhancement
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    # 5. Adaptive threshold (produces clean binary image)
    binary = cv2.adaptiveThreshold(
        enhanced, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=11, C=2
    )

    # 6. Pad/resize to square target_size
    h, w = binary.shape
    scale = target_size / max(h, w)
    new_h, new_w = int(h * scale), int(w * scale)
    resized = cv2.resize(binary, (new_w, new_h), interpolation=cv2.INTER_AREA)

    # Create white canvas and paste
    canvas = np.full((target_size, target_size), 255, dtype=np.uint8)
    y_off = (target_size - new_h) // 2
    x_off = (target_size - new_w) // 2
    canvas[y_off:y_off + new_h, x_off:x_off + new_w] = resized

    # Convert back to BGR for saving
    final = cv2.cvtColor(canvas, cv2.COLOR_GRAY2BGR)
    return final


# ──────────────────────────────────────────────────────────────────────────────
# Batch Runner
# ──────────────────────────────────────────────────────────────────────────────
def process_source(
    source_name: str,
    source_dir: Path,
    output_dir: Path,
    config: dict,
    dry_run: bool = False,
    quality_threshold: float = 0.35,
) -> dict:
    """Process all images from a single source directory."""
    image_exts = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif"}
    image_paths = [
        p for p in source_dir.rglob("*")
        if p.suffix.lower() in image_exts
    ]

    stats = {
        "source": source_name,
        "total_found": len(image_paths),
        "processed": 0,
        "rejected_quality": 0,
        "errors": 0,
        "skipped_existing": 0,
        "image_records": [],
    }

    if not image_paths:
        logger.warning(f"[{source_name}] No images found in {source_dir}")
        return stats

    logger.info(f"[{source_name}] Found {len(image_paths)} images → processing...")
    output_dir.mkdir(parents=True, exist_ok=True)

    for idx, img_path in enumerate(image_paths, 1):
        out_name = f"{source_name[:2]}_{idx:06d}.jpg"
        out_path = output_dir / out_name

        # Skip if already processed
        if out_path.exists() and not config.get("overwrite", False):
            stats["skipped_existing"] += 1
            continue

        try:
            img = cv2.imread(str(img_path))
            if img is None:
                logger.debug(f"  Cannot read: {img_path.name}")
                stats["errors"] += 1
                continue

            quality = compute_quality_score(img)

            if quality < quality_threshold:
                logger.debug(f"  REJECT (q={quality:.2f}) {img_path.name}")
                stats["rejected_quality"] += 1
                continue

            if not dry_run:
                processed = preprocess_image(img, config)
                cv2.imwrite(str(out_path), processed)

            stats["processed"] += 1
            stats["image_records"].append({
                "original_path": str(img_path),
                "output_name": out_name,
                "quality_score": quality,
            })

            if idx % 100 == 0:
                logger.info(f"  [{source_name}] Progress: {idx}/{len(image_paths)}")

        except Exception as exc:
            logger.error(f"  ERROR processing {img_path.name}: {exc}")
            stats["errors"] += 1

    return stats


def run_batch(args: argparse.Namespace) -> None:
    """Main batch processing function."""
    config = {
        "target_size": args.target_size,
        "quality_threshold": args.quality_threshold,
        "overwrite": args.overwrite,
    }

    os.makedirs("logs", exist_ok=True)
    logger.info("=" * 60)
    logger.info(f"ScriptCare Batch Processing – {datetime.now().isoformat()}")
    logger.info(f"Dry run: {args.dry_run} | Quality threshold: {args.quality_threshold}")
    logger.info("=" * 60)

    preproc_out = PREPROC_DIR / "images"
    preproc_out.mkdir(parents=True, exist_ok=True)

    # Determine which sources to process
    sources_to_process = {args.source: SOURCE_DIRS[args.source]} \
        if args.source else SOURCE_DIRS

    all_stats = []
    total_start = time.time()

    for src_name, src_dir in sources_to_process.items():
        if not src_dir.exists():
            logger.warning(f"Source dir not found: {src_dir} – skipping")
            continue

        stats = process_source(
            source_name=src_name,
            source_dir=src_dir,
            output_dir=preproc_out,
            config=config,
            dry_run=args.dry_run,
            quality_threshold=args.quality_threshold,
        )
        all_stats.append(stats)

        logger.info(
            f"[{src_name}] Done: "
            f"{stats['processed']} processed, "
            f"{stats['rejected_quality']} rejected, "
            f"{stats['errors']} errors"
        )

    elapsed = time.time() - total_start

    # ── Summary Report ──────────────────────────────────────────────────────
    report = {
        "timestamp": datetime.now().isoformat(),
        "dry_run": args.dry_run,
        "config": config,
        "elapsed_seconds": round(elapsed, 2),
        "sources": all_stats,
        "totals": {
            "total_found":        sum(s["total_found"]        for s in all_stats),
            "processed":          sum(s["processed"]          for s in all_stats),
            "rejected_quality":   sum(s["rejected_quality"]   for s in all_stats),
            "errors":             sum(s["errors"]             for s in all_stats),
            "skipped_existing":   sum(s["skipped_existing"]   for s in all_stats),
        },
    }

    report_path = PREPROC_DIR / "processing_report.json"
    if not args.dry_run:
        PREPROC_DIR.mkdir(parents=True, exist_ok=True)
        with open(report_path, "w") as f:
            # Strip large image_records list from saved file to keep it lean
            slim = dict(report)
            slim["sources"] = [
                {k: v for k, v in s.items() if k != "image_records"}
                for s in all_stats
            ]
            json.dump(slim, f, indent=2)
        logger.info(f"Processing report saved → {report_path}")

    # Print totals
    t = report["totals"]
    logger.info("=" * 60)
    logger.info(f"TOTAL processed  : {t['processed']}")
    logger.info(f"TOTAL rejected   : {t['rejected_quality']}")
    logger.info(f"TOTAL errors     : {t['errors']}")
    logger.info(f"TOTAL skipped    : {t['skipped_existing']}")
    logger.info(f"Elapsed time     : {elapsed:.1f}s")
    logger.info("=" * 60)


# ──────────────────────────────────────────────────────────────────────────────
# Quality-only mode
# ──────────────────────────────────────────────────────────────────────────────
def quality_check_splits() -> None:
    """Check quality scores for images already in train/val/test splits."""
    logger.info("Running quality check on split images …")
    for split_name, split_dir in SPLIT_DIRS.items():
        if not split_dir.exists():
            logger.warning(f"Split dir not found: {split_dir}")
            continue

        images = list(split_dir.glob("*.jpg")) + list(split_dir.glob("*.png"))
        scores = []
        for img_path in images:
            img = cv2.imread(str(img_path))
            if img is not None:
                scores.append(compute_quality_score(img))

        if scores:
            logger.info(
                f"[{split_name:5s}] {len(scores):5d} images | "
                f"avg quality={np.mean(scores):.3f} | "
                f"min={np.min(scores):.3f} | "
                f"max={np.max(scores):.3f}"
            )
        else:
            logger.info(f"[{split_name:5s}] No images found.")


# ──────────────────────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────────────────────
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="ScriptCare – Batch Preprocessing Pipeline (Person 1)"
    )
    parser.add_argument(
        "--source",
        choices=list(SOURCE_DIRS.keys()),
        default=None,
        help="Process only a specific data source (default: all)",
    )
    parser.add_argument(
        "--split",
        choices=["train", "val", "test"],
        default=None,
        help="Target split to write processed images to (default: auto from annotations)",
    )
    parser.add_argument(
        "--target-size",
        type=int,
        default=1024,
        help="Output image size in pixels (square). Default: 1024",
    )
    parser.add_argument(
        "--quality-threshold",
        type=float,
        default=0.35,
        help="Minimum quality score to accept an image (0-1). Default: 0.35",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Re-process images even if output already exists",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate processing without writing any files",
    )
    parser.add_argument(
        "--quality-only",
        action="store_true",
        help="Only run quality check on existing split images, no processing",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    if args.quality_only:
        quality_check_splits()
    else:
        run_batch(args)
