"""
preprocessor.py  –  ScriptCare Master Preprocessing Pipeline
Combines all preprocessing modules into a configurable, batch-processing pipeline.
"""

import cv2
import json
import time
import logging
import traceback
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from .denoise        import denoise_pipeline
from .border_removal import remove_border
from .skew_correction import correct_skew
from .enhancement    import enhance
from .threshold      import threshold as apply_threshold
from .normalization  import normalize
from .quality_assessment import assess

logger = logging.getLogger("preprocessor")


DEFAULT_CONFIG = {
    "quality": {
        "enabled"  : True,
        "min_score": 0.35,       # reject below this
    },
    "denoise": {
        "enabled": True,
        "steps"  : [["bilateral", {}]],
    },
    "border_removal": {
        "enabled": True,
        "method" : "threshold",
        "padding": 10,
    },
    "skew_correction": {
        "enabled": True,
        "method" : "hough",
        "pad"    : True,
    },
    "enhancement": {
        "enabled": True,
        "method" : "clahe",
        "kwargs" : {"clip_limit": 2.0, "tile_grid_size": [8, 8]},
    },
    "thresholding": {
        "enabled": False,          # disabled by default (keep colour for detection)
        "method" : "adaptive_gaussian",
        "kwargs" : {},
    },
    "normalization": {
        "enabled"         : True,
        "target_size"     : [1024, 1024],
        "resize_strategy" : "pad",
        "intensity_mode"  : "uint8",
    },
}


def load_config(config_path: str | Path | None = None) -> dict:
    if config_path is None:
        return DEFAULT_CONFIG.copy()
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


class Preprocessor:
    """
    Master preprocessing pipeline for ScriptCare prescription images.

    Usage
    -----
    >>> pp = Preprocessor("configs/preprocessing_config.yaml")
    >>> result = pp.process_image(image)
    >>> pp.process_directory("data/raw/real_prescriptions/", "data/preprocessed/")
    """

    def __init__(self, config_path: str | Path | None = None):
        self.cfg = load_config(config_path)
        self._stats: dict[str, Any] = {
            "total"     : 0,
            "success"   : 0,
            "rejected"  : 0,
            "failed"    : 0,
            "times"     : [],
        }

    # ── Single-image pipeline ─────────────────────────────────────────────────
    def process_image(self, image: np.ndarray) -> dict:
        """
        Run full preprocessing pipeline on one image.

        Returns
        -------
        dict:
            'image'         : processed np.ndarray (or None if rejected)
            'quality'       : quality assessment dict
            'skew_angle'    : detected angle degrees
            'accepted'      : bool
            'stages_applied': list[str]
        """
        stages = []
        result = {"image": None, "quality": {}, "skew_angle": 0.0,
                  "accepted": False, "stages_applied": stages}

        # 1. Quality assessment
        if self.cfg["quality"]["enabled"]:
            qa = assess(image)
            result["quality"] = qa
            if qa["score"] < self.cfg["quality"]["min_score"]:
                result["accepted"] = False
                return result
            stages.append("quality_check")

        img = image.copy()

        # 2. Denoise
        if self.cfg["denoise"]["enabled"]:
            steps = [(s[0], s[1]) for s in self.cfg["denoise"]["steps"]]
            img = denoise_pipeline(img, steps)
            stages.append("denoise")

        # 3. Border removal
        br_cfg = self.cfg["border_removal"]
        if br_cfg["enabled"]:
            img = remove_border(img, method=br_cfg["method"], padding=br_cfg["padding"])
            stages.append("border_removal")

        # 4. Skew correction
        sk_cfg = self.cfg["skew_correction"]
        if sk_cfg["enabled"]:
            img, angle = correct_skew(img, method=sk_cfg["method"], pad=sk_cfg["pad"])
            result["skew_angle"] = angle
            stages.append("skew_correction")

        # 5. Contrast enhancement
        en_cfg = self.cfg["enhancement"]
        if en_cfg["enabled"]:
            kw = en_cfg.get("kwargs", {})
            # tile_grid_size needs to be tuple
            if "tile_grid_size" in kw:
                kw["tile_grid_size"] = tuple(kw["tile_grid_size"])
            img = enhance(img, method=en_cfg["method"], **kw)
            stages.append("enhancement")

        # 6. Thresholding (optional)
        th_cfg = self.cfg["thresholding"]
        if th_cfg["enabled"]:
            img = apply_threshold(img, method=th_cfg["method"], **th_cfg.get("kwargs", {}))
            stages.append("thresholding")

        # 7. Normalization
        nm_cfg = self.cfg["normalization"]
        if nm_cfg["enabled"]:
            img = normalize(img,
                            target_size=tuple(nm_cfg["target_size"]),
                            resize_strategy=nm_cfg["resize_strategy"],
                            intensity_mode=nm_cfg["intensity_mode"])
            stages.append("normalization")

        result["image"]    = img
        result["accepted"] = True
        return result

    # ── Batch processing ──────────────────────────────────────────────────────
    def process_directory(self,
                           src_dir: str | Path,
                           dst_dir: str | Path,
                           extensions: tuple = (".jpg", ".jpeg", ".png"),
                           save_report: bool = True) -> dict:
        """
        Process all images in src_dir and save results to dst_dir.

        Returns processing statistics dict.
        """
        src_dir = Path(src_dir)
        dst_dir = Path(dst_dir)
        dst_dir.mkdir(parents=True, exist_ok=True)

        image_paths = [p for p in src_dir.rglob("*") if p.suffix.lower() in extensions]
        logger.info(f"Found {len(image_paths)} images in {src_dir}")

        report_rows = []

        for i, path in enumerate(image_paths):
            t0 = time.time()
            self._stats["total"] += 1
            try:
                img = cv2.imread(str(path))
                if img is None:
                    raise ValueError("cv2.imread returned None")

                res = self.process_image(img)
                elapsed = time.time() - t0
                self._stats["times"].append(elapsed)

                if res["accepted"]:
                    dst_path = dst_dir / path.name
                    cv2.imwrite(str(dst_path), res["image"])
                    self._stats["success"] += 1
                    status = "accepted"
                else:
                    self._stats["rejected"] += 1
                    status = "rejected"

                report_rows.append({
                    "file"      : str(path),
                    "status"    : status,
                    "score"     : res["quality"].get("score", -1),
                    "skew_angle": res["skew_angle"],
                    "time_s"    : round(elapsed, 3),
                })

            except Exception as exc:
                self._stats["failed"] += 1
                logger.error(f"Failed: {path} – {exc}")
                report_rows.append({"file": str(path), "status": "error",
                                     "error": str(exc)})

            if (i + 1) % 50 == 0:
                print(f"  Processed {i + 1}/{len(image_paths)} ...")

        if save_report:
            report_path = dst_dir / "processing_report.json"
            with open(report_path, "w") as f:
                json.dump({"stats": self._stats, "files": report_rows}, f, indent=2)
            print(f"Report saved to {report_path}")

        print("\n-- Processing complete --")
        print(f"  Total   : {self._stats['total']}")
        print(f"  Accepted: {self._stats['success']}")
        print(f"  Rejected: {self._stats['rejected']}")
        print(f"  Errors  : {self._stats['failed']}")
        if self._stats["times"]:
            avg = sum(self._stats["times"]) / len(self._stats["times"])
            print(f"  Avg time: {avg:.3f}s / image")

        return self._stats
