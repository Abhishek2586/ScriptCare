"""
augmentation.py  –  ScriptCare Preprocessing Module
Prescription-specific augmentation pipeline using Albumentations.
"""

import cv2
import numpy as np

try:
    import albumentations as A
    from albumentations.core.composition import Compose
    HAS_ALBUMENTATIONS = True
except ImportError:
    HAS_ALBUMENTATIONS = False
    print("[WARN] albumentations not installed. Run: pip install albumentations")


def build_train_pipeline(image_size: int = 1024) -> "Compose | None":
    """
    Full augmentation pipeline for training data.
    Includes geometric, quality-degradation, lighting, and document-specific augmentations.
    """
    if not HAS_ALBUMENTATIONS:
        return None

    return A.Compose([
        # ── Geometric ─────────────────────────────────────────────────
        A.Rotate(limit=10, border_mode=cv2.BORDER_REPLICATE, p=0.5),
        A.Perspective(scale=(0.02, 0.08), p=0.2),
        A.ShiftScaleRotate(shift_limit=0.1, scale_limit=0.1,
                           rotate_limit=0, border_mode=cv2.BORDER_REPLICATE, p=0.3),

        # ── Quality degradation ────────────────────────────────────────
        A.GaussianBlur(blur_limit=(3, 7), p=0.3),
        A.MotionBlur(blur_limit=(5, 9), p=0.2),
        A.GaussNoise(var_limit=(10, 50), p=0.4),
        A.ISONoise(color_shift=(0.01, 0.05), intensity=(0.1, 0.5), p=0.1),

        # ── Lighting / colour ─────────────────────────────────────────
        A.RandomBrightnessContrast(brightness_limit=0.2, contrast_limit=0.2, p=0.5),
        A.RandomGamma(gamma_limit=(80, 120), p=0.3),
        A.RGBShift(r_shift_limit=10, g_shift_limit=10, b_shift_limit=10, p=0.2),

        # ── Document-specific ─────────────────────────────────────────
        A.RandomShadow(shadow_roi=(0, 0, 1, 1), num_shadows_lower=1,
                       num_shadows_upper=2, shadow_dimension=4, p=0.15),
        A.GridDistortion(num_steps=5, distort_limit=0.1, p=0.15),
        A.ElasticTransform(alpha=1, sigma=20, alpha_affine=10, p=0.1),
        A.CoarseDropout(max_holes=4, max_height=30, max_width=30,
                        fill_value=255, p=0.1),

        # ── Resolution variation ──────────────────────────────────────
        A.Downscale(scale_min=0.5, scale_max=0.9, p=0.2),
        A.ImageCompression(quality_lower=70, quality_upper=95,
                           image_type=A.ImageCompression.ImageType.JPEG, p=0.2),
    ], bbox_params=A.BboxParams(format="coco", label_fields=["class_labels"],
                                min_visibility=0.3))


def build_val_pipeline() -> "Compose | None":
    """Minimal pipeline for validation – no random transforms."""
    if not HAS_ALBUMENTATIONS:
        return None
    return A.Compose([
        A.NoOp(),
    ], bbox_params=A.BboxParams(format="coco", label_fields=["class_labels"]))


def augment_image(image: np.ndarray,
                  bboxes: list | None = None,
                  class_labels: list | None = None,
                  pipeline: "Compose | None" = None,
                  n_versions: int = 1) -> list[dict]:
    """
    Apply augmentation pipeline to an image.

    Parameters
    ----------
    image        : HxWxC numpy array (uint8)
    bboxes       : list of [x, y, w, h] in COCO format
    class_labels : list of int/str labels for bboxes
    pipeline     : Albumentations Compose pipeline
    n_versions   : how many augmented copies to return

    Returns
    -------
    list of dicts with keys 'image', 'bboxes', 'class_labels'
    """
    if pipeline is None:
        pipeline = build_train_pipeline()
    if bboxes is None:
        bboxes = []
    if class_labels is None:
        class_labels = []

    results = []
    for _ in range(n_versions):
        out = pipeline(image=image, bboxes=bboxes, class_labels=class_labels)
        results.append({
            "image"        : out["image"],
            "bboxes"       : out["bboxes"],
            "class_labels" : out["class_labels"],
        })
    return results


def augment_no_bbox(image: np.ndarray, n_versions: int = 1) -> list[np.ndarray]:
    """Augment image without bounding boxes (for pre-annotation images)."""
    if not HAS_ALBUMENTATIONS:
        return [image] * n_versions

    basic = A.Compose([
        A.Rotate(limit=10, border_mode=cv2.BORDER_REPLICATE, p=0.5),
        A.RandomBrightnessContrast(brightness_limit=0.2, contrast_limit=0.2, p=0.5),
        A.GaussNoise(var_limit=(5, 30), p=0.3),
        A.GaussianBlur(blur_limit=(3, 5), p=0.2),
        A.ImageCompression(quality_lower=80, quality_upper=95,
                           image_type=A.ImageCompression.ImageType.JPEG, p=0.3),
    ])
    return [basic(image=image)["image"] for _ in range(n_versions)]
