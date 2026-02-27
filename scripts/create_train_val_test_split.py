"""
create_train_val_test_split.py  –  ScriptCare
Combines all available datasets and creates stratified 70/15/15 splits.
Generates COCO-format annotation files for each split.

Run from: d:\\SCare\\ScriptCare\\
"""

import json
import random
import shutil
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────
RANDOM_SEED = 42
SPLIT_RATIOS = (0.70, 0.15, 0.15)  # train / val / test

ROOT = Path(r"d:\SCare\ScriptCare")
DATA = ROOT / "data"

SOURCES = {
    "bd_train":   DATA / "raw/real_prescriptions/bd_prescriptions/train",
    "bd_val":     DATA / "raw/real_prescriptions/bd_prescriptions/val",
    "bd_test":    DATA / "raw/real_prescriptions/bd_prescriptions/test",
    "handwritten": DATA / "raw/real_prescriptions/handwritten_collection",
    "synthetic":   DATA / "synthetic/images",
}

SYNTH_ANNOT = DATA / "synthetic/annotations.json"

OUT_TRAIN = DATA / "train"
OUT_VAL   = DATA / "val"
OUT_TEST  = DATA / "test"

IMG_EXT = {".jpg", ".jpeg", ".png"}

CATEGORIES = [
    {"id": 1, "name": "header"},
    {"id": 2, "name": "doctor_info"},
    {"id": 3, "name": "drug_line"},
    {"id": 4, "name": "dosage_line"},
    {"id": 5, "name": "duration_line"},
    {"id": 6, "name": "signature"},
    {"id": 7, "name": "instructions"},
]

random.seed(RANDOM_SEED)


def get_image_files(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return [p for p in directory.rglob("*") if p.suffix.lower() in IMG_EXT]


def init_coco() -> dict:
    return {
        "info"       : {"description": "ScriptCare Dataset", "version": "1.0"},
        "images"     : [],
        "annotations": [],
        "categories" : CATEGORIES,
    }


def copy_images_and_build_coco(files: list[Path],
                                split_dir: Path,
                                coco: dict,
                                img_id_start: int,
                                source_tag: str,
                                synth_lookup: dict | None = None,
                                ann_id_start: int = 1) -> tuple[int, int]:
    """
    Copies images to split_dir and adds entries to coco.
    Returns (next_img_id, next_ann_id)
    """
    img_id  = img_id_start
    ann_id  = ann_id_start
    img_dir = split_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    for src_path in files:
        dst_name = f"{source_tag}_{img_id:06d}{src_path.suffix}"
        dst_path = img_dir / dst_name
        try:
            shutil.copy2(src_path, dst_path)
        except Exception as e:
            print(f"[WARN] Could not copy {src_path}: {e}")
            continue

        coco["images"].append({
            "id"       : img_id,
            "file_name": dst_name,
            "source"   : source_tag,
        })

        # If synthetic, copy over annotations
        if synth_lookup and src_path.name in synth_lookup:
            for raw_ann in synth_lookup[src_path.name]:
                coco["annotations"].append({
                    "id"         : ann_id,
                    "image_id"   : img_id,
                    "category_id": raw_ann["category_id"],
                    "bbox"       : raw_ann["bbox"],
                    "area"       : raw_ann["area"],
                    "text"       : raw_ann.get("text", ""),
                    "iscrowd"    : 0,
                })
                ann_id += 1

        img_id += 1

    return img_id, ann_id


def load_synthetic_lookup(annot_path: Path) -> tuple[dict, dict]:
    """Returns {filename: [annotations]} and {filename: image_meta}"""
    if not annot_path.exists():
        return {}, {}
    with open(annot_path) as f:
        coco = json.load(f)
    img_map = {img["file_name"]: img for img in coco["images"]}
    ann_idx = {}
    for ann in coco["annotations"]:
        img_id = ann["image_id"]
        fname  = next((m["file_name"] for m in coco["images"] if m["id"] == img_id), None)
        if fname:
            ann_idx.setdefault(fname, []).append(ann)
    return ann_idx, img_map


def split_list(lst: list, ratios: tuple) -> tuple[list, list, list]:
    random.shuffle(lst)
    n      = len(lst)
    n_tr   = int(n * ratios[0])
    n_val  = int(n * ratios[1])
    return lst[:n_tr], lst[n_tr:n_tr + n_val], lst[n_tr + n_val:]


def main():
    print("=" * 60)
    print("ScriptCare  –  Train / Val / Test Split Creator")
    print("=" * 60)

    # Load synthetic annotations
    synth_ann_idx, synth_img_map = load_synthetic_lookup(SYNTH_ANNOT)
    print(f"Synthetic annotations: {len(synth_ann_idx)} images indexed")

    # Collect files from each source
    bd_train_files  = get_image_files(SOURCES["bd_train"])
    bd_val_files    = get_image_files(SOURCES["bd_val"])
    bd_test_files   = get_image_files(SOURCES["bd_test"])
    hw_files        = get_image_files(SOURCES["handwritten"])
    synth_files     = get_image_files(SOURCES["synthetic"])

    print(f"\nFound:")
    print(f"  BD Train   : {len(bd_train_files)}")
    print(f"  BD Val     : {len(bd_val_files)}")
    print(f"  BD Test    : {len(bd_test_files)}")
    print(f"  Handwritten: {len(hw_files)}")
    print(f"  Synthetic  : {len(synth_files)}")

    # Split handwritten and synthetic (BD is pre-split)
    hw_tr,  hw_val,  hw_te  = split_list(hw_files,    SPLIT_RATIOS)
    sy_tr,  sy_val,  sy_te  = split_list(synth_files, SPLIT_RATIOS)

    # Combine
    train_files = bd_train_files + hw_tr + sy_tr
    val_files   = bd_val_files   + hw_val + sy_val
    test_files  = bd_test_files  + hw_te  + sy_te

    print(f"\nFinal splits:")
    print(f"  Train: {len(train_files)}")
    print(f"  Val  : {len(val_files)}")
    print(f"  Test : {len(test_files)}")

    img_id = 1
    ann_id = 1

    for split_name, files, out_dir in [
        ("train", train_files, OUT_TRAIN),
        ("val",   val_files,   OUT_VAL),
        ("test",  test_files,  OUT_TEST),
    ]:
        (out_dir / "annotations").mkdir(parents=True, exist_ok=True)
        coco = init_coco()

        for source, src_files in [("bd", [f for f in files if "bd_prescriptions" in str(f)]),
                                    ("hw", [f for f in files if "handwritten_collection" in str(f)]),
                                    ("sy", [f for f in files if "synthetic" in str(f)])]:
            if src_files:
                img_id, ann_id = copy_images_and_build_coco(
                    src_files, out_dir, coco,
                    img_id_start=img_id,
                    source_tag=source,
                    synth_lookup=synth_ann_idx if source == "sy" else None,
                    ann_id_start=ann_id,
                )

        ann_path = out_dir / "annotations.json"
        with open(ann_path, "w") as f:
            json.dump(coco, f, indent=2)
        print(f"  [{split_name}] {len(coco['images'])} images, "
              f"{len(coco['annotations'])} annotations → {ann_path}")

    # Manifest files
    for split_name, files, out_dir in [
        ("train", train_files, OUT_TRAIN),
        ("val",   val_files,   OUT_VAL),
        ("test",  test_files,  OUT_TEST),
    ]:
        manifest = out_dir / f"{split_name}_files.txt"
        with open(manifest, "w") as f:
            for p in files:
                f.write(str(p) + "\n")

    print("\nDone! Splits created successfully.")


if __name__ == "__main__":
    main()
