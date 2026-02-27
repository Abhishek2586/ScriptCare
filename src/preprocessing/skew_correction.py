"""
skew_correction.py  –  ScriptCare Preprocessing Module
Detects and corrects document skew using three methods.
"""

import cv2
import numpy as np


def _to_gray_binary(image: np.ndarray) -> np.ndarray:
    if image.ndim == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    return binary


def detect_skew_hough(image: np.ndarray) -> float:
    """
    Detect skew angle using Probabilistic Hough Transform on edges.
    Returns angle in degrees.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image.copy()
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=100,
                             minLineLength=100, maxLineGap=10)
    if lines is None:
        return 0.0
    angles = []
    for line in lines:
        x1, y1, x2, y2 = line[0]
        if x2 - x1 != 0:
            angles.append(np.degrees(np.arctan2(y2 - y1, x2 - x1)))
    if not angles:
        return 0.0
    angle = np.median(angles)
    # Normalise to (-45, 45)
    if angle > 45:
        angle -= 90
    elif angle < -45:
        angle += 90
    return angle


def detect_skew_contour(image: np.ndarray) -> float:
    """
    Detect skew using minimum area rectangle around text contours.
    Returns angle in degrees.
    """
    binary = _to_gray_binary(image)
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return 0.0
    all_pts = np.concatenate(contours)
    rect = cv2.minAreaRect(all_pts)
    angle = rect[-1]
    if angle < -45:
        angle += 90
    return angle


def detect_skew_projection(image: np.ndarray, angle_range: tuple = (-45, 45), steps: int = 90) -> float:
    """
    Projection profile method: find angle with maximum horizontal variance.
    Returns angle in degrees.
    """
    binary = _to_gray_binary(image)
    best_angle = 0.0
    best_var   = -1.0

    for angle in np.linspace(angle_range[0], angle_range[1], steps):
        rotated = _rotate(binary, angle, pad=True)
        proj = np.sum(rotated, axis=1).astype(np.float64)
        var  = np.var(proj)
        if var > best_var:
            best_var   = var
            best_angle = angle

    return best_angle


def _rotate(image: np.ndarray, angle: float, pad: bool = True) -> np.ndarray:
    """Rotate image by given angle; optionally pad to avoid cropping."""
    h, w = image.shape[:2]
    cx, cy = w // 2, h // 2
    M = cv2.getRotationMatrix2D((cx, cy), angle, 1.0)

    if pad:
        cos_ = abs(M[0, 0])
        sin_ = abs(M[0, 1])
        new_w = int(h * sin_ + w * cos_)
        new_h = int(h * cos_ + w * sin_)
        M[0, 2] += (new_w - w) / 2
        M[1, 2] += (new_h - h) / 2
    else:
        new_w, new_h = w, h

    border = cv2.BORDER_REPLICATE if image.ndim == 3 else cv2.BORDER_CONSTANT
    return cv2.warpAffine(image, M, (new_w, new_h),
                          flags=cv2.INTER_LINEAR,
                          borderMode=border)


def correct_skew(image: np.ndarray,
                 method: str = "hough",
                 pad: bool = True) -> tuple[np.ndarray, float]:
    """
    Detect and correct skew.

    Parameters
    ----------
    image  : BGR or grayscale image
    method : 'hough' | 'contour' | 'projection'
    pad    : if True, pad image to avoid cropping after rotation

    Returns
    -------
    (corrected_image, detected_angle_degrees)
    """
    detectors = {
        "hough":      detect_skew_hough,
        "contour":    detect_skew_contour,
        "projection": detect_skew_projection,
    }
    if method not in detectors:
        raise ValueError(f"Unknown method '{method}'. Choose from: {list(detectors)}")

    angle = detectors[method](image)

    # Clamp to safe range
    angle = max(-45.0, min(45.0, angle))

    if abs(angle) < 0.1:
        return image.copy(), angle

    corrected = _rotate(image, -angle, pad=pad)
    return corrected, angle
