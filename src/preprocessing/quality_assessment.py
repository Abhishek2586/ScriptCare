"""
quality_assessment.py  –  ScriptCare Preprocessing Module
Evaluates image quality to decide whether to accept, review, or reject images.
"""

import cv2
import numpy as np


def blur_score(image: np.ndarray) -> float:
    """
    Laplacian variance – measures sharpness.
    Higher = sharper.  Thresholds: >100 sharp, 50-100 medium, <50 blurred.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def brightness_score(image: np.ndarray) -> float:
    """
    Mean pixel intensity (0-255).
    <60: dark, 60-200: normal, >200: overexposed.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    return float(np.mean(gray))


def contrast_score(image: np.ndarray) -> float:
    """
    RMS contrast.
    <30: low, 30-70: medium, >70: high.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    return float(np.std(gray.astype(np.float32)))


def resolution_score(image: np.ndarray) -> dict:
    """Returns image dimensions and a quality class."""
    h, w = image.shape[:2]
    if w < 500 or h < 500:
        cls = "low"
    elif w < 1000 or h < 1000:
        cls = "medium"
    else:
        cls = "high"
    return {"width": w, "height": h, "class": cls}


def assess(image: np.ndarray) -> dict:
    """
    Full quality assessment.

    Returns
    -------
    dict with keys:
        blur_var     : float  (Laplacian variance)
        blur_class   : str    ('sharp' | 'medium' | 'blurred')
        brightness   : float  (mean intensity)
        brightness_c : str    ('dark' | 'normal' | 'overexposed')
        contrast     : float  (RMS)
        contrast_c   : str    ('low' | 'medium' | 'high')
        resolution   : dict
        score        : float  0.0–1.0
        recommendation: str  ('accept' | 'review' | 'reject')
    """
    blur  = blur_score(image)
    bri   = brightness_score(image)
    cont  = contrast_score(image)
    res   = resolution_score(image)

    # Classify blur
    blur_cls = "sharp" if blur > 100 else ("medium" if blur > 50 else "blurred")
    # Classify brightness
    bri_cls  = "dark" if bri < 60 else ("overexposed" if bri > 200 else "normal")
    # Classify contrast
    cont_cls = "low" if cont < 30 else ("high" if cont > 70 else "medium")

    # Compute sub-scores 0–1
    s_blur = min(blur / 150.0, 1.0)
    s_bri  = 1.0 - abs(bri - 128) / 128.0
    s_cont = min(cont / 60.0, 1.0)
    s_res  = {"low": 0.3, "medium": 0.7, "high": 1.0}[res["class"]]

    score  = 0.35 * s_blur + 0.25 * s_bri + 0.25 * s_cont + 0.15 * s_res

    if score >= 0.6:
        rec = "accept"
    elif score >= 0.4:
        rec = "review"
    else:
        rec = "reject"

    return {
        "blur_var"      : round(blur, 2),
        "blur_class"    : blur_cls,
        "brightness"    : round(bri, 2),
        "brightness_c"  : bri_cls,
        "contrast"      : round(cont, 2),
        "contrast_c"    : cont_cls,
        "resolution"    : res,
        "score"         : round(score, 4),
        "recommendation": rec,
    }


def filter_images(image_list: list[np.ndarray],
                  min_score: float = 0.4) -> tuple[list[int], list[int]]:
    """
    Splits a list of images into accepted and rejected indices.
    """
    accepted, rejected = [], []
    for i, img in enumerate(image_list):
        result = assess(img)
        if result["score"] >= min_score:
            accepted.append(i)
        else:
            rejected.append(i)
    return accepted, rejected
