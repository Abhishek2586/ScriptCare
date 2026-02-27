"""
analyze_dataset.py  –  ScriptCare
Computes comprehensive dataset statistics and generates visualizations.
Saves all plots to results/dataset_statistics/

Run from: d:\\SCare\\ScriptCare\\
"""

import json
import sys
from pathlib import Path
from collections import Counter

import cv2
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

ROOT      = Path(r"d:\SCare\ScriptCare")
DATA      = ROOT / "data"
OUT_DIR   = ROOT / "results/dataset_statistics"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SPLITS = {"train": DATA/"train", "val": DATA/"val", "test": DATA/"test"}
CATEGORIES = {1:"header", 2:"doctor_info", 3:"drug_line",
              4:"dosage_line", 5:"duration_line", 6:"signature", 7:"instructions"}
COLORS = ["#4CAF50","#2196F3","#F44336","#FF9800","#9C27B0","#00BCD4","#FF5722"]


def load_split(split_dir: Path) -> tuple[dict, list, list]:
    """Load COCO annotations for a split. Returns (coco, images, annotations)."""
    ann_path = split_dir / "annotations.json"
    if not ann_path.exists():
        return {}, [], []
    with open(ann_path) as f:
        coco = json.load(f)
    return coco, coco.get("images", []), coco.get("annotations", [])


def get_image_stats(img_path: Path) -> dict | None:
    img = cv2.imread(str(img_path))
    if img is None:
        return None
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return {
        "width"     : w,
        "height"    : h,
        "blur"      : float(cv2.Laplacian(gray, cv2.CV_64F).var()),
        "brightness": float(np.mean(gray)),
        "aspect"    : round(w / h, 2),
        "file_size" : img_path.stat().st_size,
        "is_color"  : img.ndim == 3,
    }


def save_fig(fig, name: str):
    path = OUT_DIR / f"{name}.png"
    fig.savefig(path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {path.name}")


def plot_class_distribution(all_annotations: list):
    counts = Counter(a["category_id"] for a in all_annotations)
    labels = [CATEGORIES.get(k, str(k)) for k in sorted(counts)]
    values = [counts[k] for k in sorted(counts)]

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(labels, values, color=COLORS[:len(labels)], edgecolor="white", linewidth=0.5)
    ax.bar_label(bars, fmt="%d", padding=3, fontsize=9)
    ax.set_title("Annotation Class Distribution", fontsize=14, fontweight="bold")
    ax.set_xlabel("Class")
    ax.set_ylabel("Count")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    save_fig(fig, "class_distribution")


def plot_split_sizes(splits_info: dict):
    labels = list(splits_info.keys())
    counts = [splits_info[s]["n_images"] for s in labels]
    split_colors = ["#4CAF50", "#2196F3", "#FF9800"]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    # Bar chart
    bars = axes[0].bar(labels, counts, color=split_colors, edgecolor="white")
    axes[0].bar_label(bars, fmt="%d", padding=3, fontsize=10)
    axes[0].set_title("Images per Split", fontsize=13, fontweight="bold")
    axes[0].set_ylabel("Images")
    axes[0].grid(axis="y", alpha=0.3)

    # Pie chart
    axes[1].pie(counts, labels=[f"{l}\n{c:,}" for l, c in zip(labels, counts)],
                colors=split_colors, autopct="%1.1f%%", startangle=90,
                wedgeprops={"edgecolor": "white", "linewidth": 2})
    axes[1].set_title("Split Distribution", fontsize=13, fontweight="bold")

    fig.tight_layout()
    save_fig(fig, "split_distribution")


def plot_annotations_per_image(all_split_data: dict):
    fig, ax = plt.subplots(figsize=(10, 5))
    split_colors = {"train": "#4CAF50", "val": "#2196F3", "test": "#FF9800"}

    for split_name, data in all_split_data.items():
        ann_counts = list(data["ann_per_image"].values())
        if not ann_counts:
            continue
        ax.hist(ann_counts, bins=range(0, max(ann_counts) + 2), alpha=0.6,
                color=split_colors.get(split_name, "gray"), label=split_name, edgecolor="white")

    ax.set_title("Annotations per Image Distribution", fontsize=13, fontweight="bold")
    ax.set_xlabel("Annotations per Image")
    ax.set_ylabel("Image Count")
    ax.legend()
    ax.grid(alpha=0.3)
    save_fig(fig, "annotations_per_image")


def plot_bbox_sizes(all_annotations: list):
    widths  = [a["bbox"][2] for a in all_annotations if len(a["bbox"]) == 4]
    heights = [a["bbox"][3] for a in all_annotations if len(a["bbox"]) == 4]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    axes[0].hist(widths, bins=50, color="#2196F3", edgecolor="white", alpha=0.8)
    axes[0].set_title("Bounding Box Width", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Width (px)")
    axes[0].set_ylabel("Count")
    axes[0].grid(alpha=0.3)

    axes[1].hist(heights, bins=50, color="#F44336", edgecolor="white", alpha=0.8)
    axes[1].set_title("Bounding Box Height", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Height (px)")
    axes[1].grid(alpha=0.3)

    fig.tight_layout()
    save_fig(fig, "bbox_sizes")


def plot_source_distribution(all_images: list):
    sources  = [img.get("source", "unknown") for img in all_images]
    src_cnt  = Counter(sources)
    if not src_cnt:
        return

    src_map  = {"bd": "BD Prescriptions", "hw": "Handwritten Collection",
                "sy": "Synthetic", "unknown": "Unknown"}
    labels   = [src_map.get(k, k) for k in src_cnt]
    values   = list(src_cnt.values())
    src_cols = ["#4CAF50", "#2196F3", "#FF9800", "#9E9E9E"]

    fig, ax = plt.subplots(figsize=(8, 8))
    wedges, texts, autotexts = ax.pie(
        values, labels=labels, colors=src_cols[:len(values)],
        autopct=lambda p: f"{p:.1f}%\n({int(p*sum(values)/100)})",
        startangle=90, wedgeprops={"edgecolor": "white", "linewidth": 2},
        textprops={"fontsize": 11}
    )
    ax.set_title("Dataset Source Distribution", fontsize=14, fontweight="bold", pad=20)
    fig.tight_layout()
    save_fig(fig, "source_distribution")


def generate_sample_grid(split_dir: Path, n: int = 20) -> None:
    img_dir   = split_dir / "images"
    ann_path  = split_dir / "annotations.json"
    if not img_dir.exists() or not ann_path.exists():
        return

    with open(ann_path) as f:
        coco = json.load(f)

    img_meta  = {m["file_name"]: m for m in coco["images"]}
    ann_idx   = {}
    for ann in coco["annotations"]:
        for m in coco["images"]:
            if m["id"] == ann["image_id"]:
                ann_idx.setdefault(m["file_name"], []).append(ann)
                break

    image_files = list(img_dir.glob("*.jpg"))[:n]
    if not image_files:
        return

    cols  = 5
    rows  = (len(image_files) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(15, rows * 3))
    axes_flat = axes.flatten() if rows > 1 else [axes] if cols == 1 else axes.flatten()

    cat_colors = {1:(255,100,0), 2:(0,200,0), 3:(0,0,255),
                  4:(200,0,200), 5:(0,200,200), 6:(255,200,0), 7:(100,100,0)}

    for ax, img_path in zip(axes_flat, image_files):
        img = cv2.imread(str(img_path))
        if img is None:
            ax.axis("off")
            continue
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        # Draw bboxes
        for ann in ann_idx.get(img_path.name, []):
            bx, by, bw, bh = [int(v) for v in ann["bbox"]]
            color = tuple(c/255 for c in cat_colors.get(ann["category_id"], (128,128,128)))
            rect  = mpatches.FancyBboxPatch((bx, by), bw, bh,
                                             boxstyle="square,pad=0",
                                             edgecolor=color, facecolor="none", linewidth=1.5)
            ax.add_patch(rect)
        ax.imshow(img_rgb)
        ax.set_title(img_path.name[:15], fontsize=7)
        ax.axis("off")

    for ax in axes_flat[len(image_files):]:
        ax.axis("off")

    fig.suptitle("Sample Training Images with Annotations", fontsize=14, fontweight="bold")
    fig.tight_layout()
    path = OUT_DIR / "sample_images_grid.png"
    fig.savefig(path, dpi=100, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: sample_images_grid.png")


def main():
    print("=" * 60)
    print("ScriptCare – Dataset Statistics Generator")
    print("=" * 60)

    all_images      = []
    all_annotations = []
    all_split_data  = {}
    splits_info     = {}

    for split_name, split_dir in SPLITS.items():
        coco, images, annotations = load_split(split_dir)
        if not images:
            print(f"  [SKIP] {split_name} – no annotations.json")
            continue

        all_images      += images
        all_annotations += annotations

        # Annotations per image
        ann_per_img = {}
        for img in images:
            ann_per_img[img["id"]] = 0
        for ann in annotations:
            if ann["image_id"] in ann_per_img:
                ann_per_img[ann["image_id"]] += 1

        ann_counts  = list(ann_per_img.values())
        splits_info[split_name]   = {"n_images": len(images), "n_annotations": len(annotations)}
        all_split_data[split_name] = {"ann_per_image": ann_per_img}

        print(f"\n[{split_name}]")
        print(f"  Images      : {len(images)}")
        print(f"  Annotations : {len(annotations)}")
        if ann_counts:
            print(f"  Avg ann/img : {sum(ann_counts)/len(ann_counts):.1f}")
            print(f"  Max ann/img : {max(ann_counts)}")

    # Class distribution
    cat_counts = Counter(a["category_id"] for a in all_annotations)
    print(f"\n[Class Distribution]")
    for cat_id, name in CATEGORIES.items():
        n = cat_counts.get(cat_id, 0)
        print(f"  {name:16}: {n:>6}")

    # Source distribution
    src_counts = Counter(img.get("source", "?") for img in all_images)
    print(f"\n[Source Distribution]")
    for src, cnt in src_counts.most_common():
        label = {"bd":"BD Prescriptions","hw":"Handwritten Collection","sy":"Synthetic"}.get(src, src)
        print(f"  {label:28}: {cnt:>5}")

    print(f"\nGenerating charts …")
    plot_class_distribution(all_annotations)
    plot_split_sizes(splits_info)
    plot_annotations_per_image(all_split_data)
    plot_bbox_sizes(all_annotations)
    plot_source_distribution(all_images)
    generate_sample_grid(SPLITS["train"])

    # Save summary JSON
    summary = {
        "total_images"      : len(all_images),
        "total_annotations" : len(all_annotations),
        "splits"            : splits_info,
        "class_counts"      : {CATEGORIES[k]: v for k, v in cat_counts.items()},
        "source_counts"     : dict(src_counts),
    }
    out_json = OUT_DIR / "dataset_summary.json"
    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"  Saved: dataset_summary.json")

    print(f"\nAll charts saved to: {OUT_DIR}")
    print("Done!")


if __name__ == "__main__":
    main()
