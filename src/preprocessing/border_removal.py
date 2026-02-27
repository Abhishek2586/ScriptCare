"""
border_removal.py  –  ScriptCare Preprocessing Module
Detects and removes scanner/photo borders from document images.
"""

import cv2
import numpy as np


def _to_gray(image: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image.copy()


def remove_border_threshold(image: np.ndarray,
                             threshold_val: int = 30,
                             padding: int = 5) -> np.ndarray:
    """
    Threshold-based border removal.
    Finds the content region by looking for non-dark pixels.
    """
    gray = _to_gray(image)
    _, mask = cv2.threshold(gray, threshold_val, 255, cv2.THRESH_BINARY)
    coords = cv2.findNonZero(mask)
    if coords is None:
        return image.copy()
    x, y, w, h = cv2.boundingRect(coords)
    # Add padding
    ih, iw = image.shape[:2]
    x  = max(0, x - padding)
    y  = max(0, y - padding)
    w  = min(iw - x, w + 2 * padding)
    h  = min(ih - y, h + 2 * padding)
    return image[y:y + h, x:x + w]


def remove_border_contour(image: np.ndarray,
                           padding: int = 5) -> np.ndarray:
    """
    Contour-based border removal.
    Finds the largest contour (main document area) and crops to it.
    """
    gray = _to_gray(image)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return image.copy()
    largest = max(contours, key=cv2.contourArea)
    x, y, w, h = cv2.boundingRect(largest)
    ih, iw = image.shape[:2]
    x  = max(0, x - padding)
    y  = max(0, y - padding)
    w  = min(iw - x, w + 2 * padding)
    h  = min(ih - y, h + 2 * padding)
    return image[y:y + h, x:x + w]


def remove_border(image: np.ndarray,
                  method: str = "threshold",
                  padding: int = 5,
                  **kwargs) -> np.ndarray:
    """
    Unified border removal interface.
    method: 'threshold' | 'contour'
    Returns cropped image.
    """
    original_shape = image.shape
    if method == "threshold":
        result = remove_border_threshold(image, padding=padding, **kwargs)
    elif method == "contour":
        result = remove_border_contour(image, padding=padding, **kwargs)
    else:
        raise ValueError(f"Unknown method '{method}'. Choose: 'threshold' or 'contour'")

    # Safety: if result is too small (border detection failed), return original
    if result.shape[0] < 50 or result.shape[1] < 50:
        return image.copy()
    return result
