"""
normalization.py  –  ScriptCare Preprocessing Module
Size and intensity normalization for prescription images.
"""

import cv2
import numpy as np


def resize_with_aspect(image: np.ndarray,
                        target_size: tuple[int, int] = (1024, 1024),
                        strategy: str = "pad") -> np.ndarray:
    """
    Resize to target_size while controlling aspect ratio.

    strategy:
        'pad'     – pad shorter dimension (white padding)
        'stretch' – stretch to exact size (distorts aspect ratio)
        'crop'    – center-crop after scaling to fit
    """
    target_h, target_w = target_size
    h, w = image.shape[:2]

    if strategy == "stretch":
        return cv2.resize(image, (target_w, target_h), interpolation=cv2.INTER_AREA)

    scale = min(target_w / w, target_h / h)
    new_w = int(w * scale)
    new_h = int(h * scale)
    resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)

    if strategy == "pad":
        if image.ndim == 3:
            padded = np.full((target_h, target_w, image.shape[2]), 255, dtype=np.uint8)
        else:
            padded = np.full((target_h, target_w), 255, dtype=np.uint8)
        top  = (target_h - new_h) // 2
        left = (target_w - new_w) // 2
        padded[top:top + new_h, left:left + new_w] = resized
        return padded

    elif strategy == "crop":
        # Scale so the smallest dim covers the target, then center-crop
        scale = max(target_w / w, target_h / h)
        new_w = int(w * scale)
        new_h = int(h * scale)
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
        top  = (new_h - target_h) // 2
        left = (new_w - target_w) // 2
        return resized[top:top + target_h, left:left + target_w]

    return resized


def normalize_intensity(image: np.ndarray,
                         mode: str = "minmax",
                         mean: float | None = None,
                         std: float | None = None) -> np.ndarray:
    """
    Normalise pixel intensities.

    mode:
        'minmax'   – scale to [0, 1]  (float32)
        'uint8'    – keep [0, 255] but bring to full range
        'meanstd'  – subtract mean, divide by std  (float32)
    """
    img = image.astype(np.float32)
    if mode == "minmax":
        mn, mx = img.min(), img.max()
        if mx > mn:
            img = (img - mn) / (mx - mn)
        return img
    elif mode == "uint8":
        mn, mx = img.min(), img.max()
        if mx > mn:
            img = (img - mn) / (mx - mn) * 255
        return img.astype(np.uint8)
    elif mode == "meanstd":
        m  = mean if mean is not None else img.mean()
        s  = std  if std  is not None else img.std()
        if s > 0:
            img = (img - m) / s
        return img
    else:
        raise ValueError(f"Unknown mode '{mode}'")


def normalize(image: np.ndarray,
              target_size: tuple[int, int] = (1024, 1024),
              resize_strategy: str = "pad",
              intensity_mode: str = "uint8") -> np.ndarray:
    """
    Full normalisation pipeline: resize then intensity normalise.
    """
    resized    = resize_with_aspect(image, target_size, resize_strategy)
    normalised = normalize_intensity(resized, intensity_mode)
    return normalised
