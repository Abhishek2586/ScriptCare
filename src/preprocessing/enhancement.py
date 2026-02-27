"""
enhancement.py  –  ScriptCare Preprocessing Module
Contrast enhancement methods for prescription images.
"""

import cv2
import numpy as np


def clahe(image: np.ndarray,
          clip_limit: float = 2.0,
          tile_grid_size: tuple[int, int] = (8, 8)) -> np.ndarray:
    """
    CLAHE – Contrast Limited Adaptive Histogram Equalisation.
    Prevents over-amplification of noise. Works on grayscale or individually on channels.
    """
    enhancer = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
    if image.ndim == 2:
        return enhancer.apply(image)
    else:
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        l_eq = enhancer.apply(l)
        merged = cv2.merge([l_eq, a, b])
        return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)


def histogram_equalization(image: np.ndarray) -> np.ndarray:
    """Global histogram equalization – simple but effective."""
    if image.ndim == 2:
        return cv2.equalizeHist(image)
    else:
        ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb)
        y, cr, cb = cv2.split(ycrcb)
        y_eq = cv2.equalizeHist(y)
        merged = cv2.merge([y_eq, cr, cb])
        return cv2.cvtColor(merged, cv2.COLOR_YCrCb2BGR)


def gamma_correction(image: np.ndarray, gamma: float = 1.0) -> np.ndarray:
    """
    Gamma correction – brightens (gamma<1) or darkens (gamma>1) the image.
    Range: 0.5–2.0
    """
    inv_gamma = 1.0 / max(gamma, 1e-6)
    table = np.array([(i / 255.0) ** inv_gamma * 255 for i in range(256)],
                     dtype=np.uint8)
    return cv2.LUT(image, table)


def unsharp_mask(image: np.ndarray,
                 kernel_size: int = 5,
                 sigma: float = 1.0,
                 amount: float = 1.0,
                 threshold: int = 0) -> np.ndarray:
    """
    Unsharp masking – controlled sharpening for edge enhancement.
    amount: how strongly to apply sharpening (0.5–2.0)
    """
    if kernel_size % 2 == 0:
        kernel_size += 1
    blurred = cv2.GaussianBlur(image, (kernel_size, kernel_size), sigma)
    sharpened = cv2.addWeighted(image, 1 + amount, blurred, -amount, 0)
    if threshold > 0:
        low_contrast = np.abs(image.astype(np.int16) - blurred.astype(np.int16)) < threshold
        sharpened[low_contrast] = image[low_contrast]
    return sharpened


def enhance(image: np.ndarray,
            method: str = "clahe",
            **kwargs) -> np.ndarray:
    """
    Unified enhancement interface.
    method: 'clahe' | 'histogram_eq' | 'gamma' | 'unsharp_mask'
    """
    methods = {
        "clahe":         clahe,
        "histogram_eq":  histogram_equalization,
        "gamma":         gamma_correction,
        "unsharp_mask":  unsharp_mask,
    }
    if method not in methods:
        raise ValueError(f"Unknown method '{method}'. Choose from: {list(methods)}")
    return methods[method](image, **kwargs)
