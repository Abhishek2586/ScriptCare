"""
threshold.py  –  ScriptCare Preprocessing Module
Implements adaptive and global thresholding methods optimised for document images.
"""

import cv2
import numpy as np
from skimage.filters import threshold_sauvola


def _to_gray(image: np.ndarray) -> np.ndarray:
    if image.ndim == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return image.copy()


def otsu_threshold(image: np.ndarray, invert: bool = False) -> np.ndarray:
    """
    Otsu's global thresholding – best for bimodal histograms.
    Returns binary image (0 or 255).
    """
    gray = _to_gray(image)
    flag = cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU if invert else cv2.THRESH_BINARY | cv2.THRESH_OTSU
    _, binary = cv2.threshold(gray, 0, 255, flag)
    return binary


def adaptive_gaussian_threshold(image: np.ndarray,
                                 block_size: int = 11,
                                 c: float = 2.0,
                                 invert: bool = False) -> np.ndarray:
    """
    Adaptive Gaussian thresholding – handles local illumination variation.
    block_size must be odd.
    """
    gray = _to_gray(image)
    if block_size % 2 == 0:
        block_size += 1
    method = cv2.ADAPTIVE_THRESH_GAUSSIAN_C
    thresh_type = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
    return cv2.adaptiveThreshold(gray, 255, method, thresh_type, block_size, int(c))


def adaptive_mean_threshold(image: np.ndarray,
                             block_size: int = 11,
                             c: float = 2.0,
                             invert: bool = False) -> np.ndarray:
    """Adaptive mean thresholding – alternative when Gaussian fails."""
    gray = _to_gray(image)
    if block_size % 2 == 0:
        block_size += 1
    method = cv2.ADAPTIVE_THRESH_MEAN_C
    thresh_type = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
    return cv2.adaptiveThreshold(gray, 255, method, thresh_type, block_size, int(c))


def sauvola_threshold(image: np.ndarray,
                      window_size: int = 25,
                      k: float = 0.2,
                      invert: bool = False) -> np.ndarray:
    """
    Sauvola's method – specifically designed for document binarisation.
    window_size must be odd.
    """
    gray = _to_gray(image).astype(np.float64) / 255.0
    if window_size % 2 == 0:
        window_size += 1
    thresh = threshold_sauvola(gray, window_size=window_size, k=k)
    binary = (gray > thresh).astype(np.uint8) * 255
    if invert:
        binary = 255 - binary
    return binary


def contrast_ratio(binary: np.ndarray) -> float:
    """Measure the foreground/background ratio of a binary image."""
    total = binary.size
    fg = np.count_nonzero(binary)
    return fg / total if total > 0 else 0.0


def threshold(image: np.ndarray,
              method: str = "adaptive_gaussian",
              invert: bool = False,
              **kwargs) -> np.ndarray:
    """
    Unified thresholding interface.

    method : 'otsu' | 'adaptive_gaussian' | 'adaptive_mean' | 'sauvola'
    """
    methods = {
        "otsu":             otsu_threshold,
        "adaptive_gaussian":adaptive_gaussian_threshold,
        "adaptive_mean":    adaptive_mean_threshold,
        "sauvola":          sauvola_threshold,
    }
    if method not in methods:
        raise ValueError(f"Unknown method '{method}'. Choose from: {list(methods)}")
    return methods[method](image, invert=invert, **kwargs)
