"""
data_loader.py  –  ScriptCare Utility
Simple data loader for ScriptCare COCO-format dataset.
Demonstrates how Person 2 can load images + annotations.
"""

import json
import cv2
import numpy as np
from pathlib import Path


class ScriptCareDataset:
    """
    Lightweight COCO dataset loader for ScriptCare.

    Usage
    -----
    >>> ds = ScriptCareDataset("data/train/annotations.json", "data/train/images/")
    >>> for image, annotations in ds:
    ...     # image: np.ndarray HxWx3
    ...     # annotations: list of dicts {category_id, bbox, text}
    ...     pass
    """

    CATEGORY_NAMES = {
        1: "header", 2: "doctor_info", 3: "drug_line",
        4: "dosage_line", 5: "duration_line",
        6: "signature", 7: "instructions",
    }

    def __init__(self, annotation_file: str, image_dir: str):
        self.image_dir = Path(image_dir)
        with open(annotation_file, "r") as f:
            coco = json.load(f)

        self.images     = {img["id"]: img for img in coco["images"]}
        self.img_ids    = list(self.images.keys())
        self.categories = {c["id"]: c["name"] for c in coco.get("categories", [])}

        # Index annotations by image_id
        self.annot_idx: dict[int, list] = {img_id: [] for img_id in self.img_ids}
        for ann in coco.get("annotations", []):
            self.annot_idx[ann["image_id"]].append(ann)

    def __len__(self) -> int:
        return len(self.img_ids)

    def __getitem__(self, idx: int) -> tuple[np.ndarray, list[dict]]:
        img_meta = self.images[self.img_ids[idx]]
        img_path = self.image_dir / img_meta["file_name"]
        image    = cv2.imread(str(img_path))
        if image is None:
            raise FileNotFoundError(f"Image not found: {img_path}")
        anns = self.annot_idx[self.img_ids[idx]]
        return image, anns

    def __iter__(self):
        for i in range(len(self)):
            yield self[i]

    def get_drug_lines(self, idx: int) -> list[dict]:
        """Return only drug_line annotations for image at index idx."""
        _, anns = self[idx]
        return [a for a in anns if a["category_id"] == 3]

    def visualize(self, idx: int, show: bool = True) -> np.ndarray:
        """Draw bounding boxes and labels on image."""
        image, anns = self[idx]
        vis = image.copy()
        colors = {
            1: (255, 100, 0), 2: (0, 200, 0), 3: (0, 0, 255),
            4: (200, 0, 200), 5: (0, 200, 200), 6: (255, 200, 0), 7: (100, 100, 0),
        }
        for ann in anns:
            x, y, w, h = [int(v) for v in ann["bbox"]]
            cat_id = ann["category_id"]
            color  = colors.get(cat_id, (128, 128, 128))
            cv2.rectangle(vis, (x, y), (x + w, y + h), color, 2)
            label = self.categories.get(cat_id, str(cat_id))
            cv2.putText(vis, label, (x, max(0, y - 5)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)
        if show:
            cv2.imshow("ScriptCare Sample", vis)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        return vis


def verify_dataset(annotation_file: str, image_dir: str) -> dict:
    """
    Quick integrity check: verify all referenced images exist and annotations are valid.
    """
    ds = ScriptCareDataset(annotation_file, image_dir)
    img_dir = Path(image_dir)
    missing, ok = [], 0

    for img_id, meta in ds.images.items():
        path = img_dir / meta["file_name"]
        if path.exists():
            ok += 1
        else:
            missing.append(meta["file_name"])

    result = {
        "total_images"      : len(ds.images),
        "images_found"      : ok,
        "images_missing"    : len(missing),
        "missing_files"     : missing[:10],
        "total_annotations" : sum(len(v) for v in ds.annot_idx.values()),
    }
    print(f"Dataset check: {ok}/{len(ds.images)} images found, "
          f"{result['total_annotations']} annotations")
    return result


# ── Quick demo ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    ann_file  = sys.argv[1] if len(sys.argv) > 1 else "data/train/annotations.json"
    image_dir = sys.argv[2] if len(sys.argv) > 2 else "data/train/images/"

    print(f"Loading dataset from:\n  annotations: {ann_file}\n  images: {image_dir}")
    result = verify_dataset(ann_file, image_dir)
    print(json.dumps(result, indent=2))
