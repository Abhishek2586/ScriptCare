"""
denoise.py  –  ScriptCare Preprocessing Module
Implements multiple denoising strategies for prescription images.
"""

import cv2
import numpy as np


def bilateral_filter(image: np.ndarray,
                     d: int = 9,
                     sigma_color: float = 75.0,
                     sigma_space: float = 75.0) -> np.ndarray:
    """
    Edge-preserving bilateral filter.
    Works on both grayscale and colour images.
    """
    if image.ndim == 2:
        return cv2.bilateralFilter(image, d, sigma_color, sigma_space)
    else:
        return cv2.bilateralFilter(image, d, sigma_color, sigma_space)


def non_local_means(image: np.ndarray,
                    h: float = 10.0,
                    template_window: int = 7,
                    search_window: int = 21) -> np.ndarray:
    """
    Non-local means denoising – better for textured document images.
    Handles both grayscale and colour automatically.
    """
    if image.ndim == 2:
        return cv2.fastNlMeansDenoising(
            image, None, h, template_window, search_window)
    else:
        return cv2.fastNlMeansDenoisingColored(
            image, None, h, h, template_window, search_window)


def gaussian_blur(image: np.ndarray,
                  kernel_size: int = 3,
                  sigma: float = 0.0) -> np.ndarray:
    """
    Light Gaussian blur for slight noise reduction.
    kernel_size must be odd (3 or 5 recommended for documents).
    """
    if kernel_size % 2 == 0:
        kernel_size += 1
    return cv2.GaussianBlur(image, (kernel_size, kernel_size), sigma)


def median_blur(image: np.ndarray, kernel_size: int = 3) -> np.ndarray:
    """Median blur – effective against salt-and-pepper noise."""
    if kernel_size % 2 == 0:
        kernel_size += 1
    return cv2.medianBlur(image, kernel_size)


def denoise(image: np.ndarray,
            method: str = "bilateral",
            **kwargs) -> np.ndarray:
    """
    Unified denoising interface.

    Parameters
    ----------
    image   : BGR or grayscale numpy array
    method  : 'bilateral' | 'nlm' | 'gaussian' | 'median'
    **kwargs: passed to the underlying method

    Returns
    -------
    Denoised image (same dtype/shape as input)
    """
    methods = {
        "bilateral": bilateral_filter,
        "nlm":       non_local_means,
        "gaussian":  gaussian_blur,
        "median":    median_blur,
    }
    if method not in methods:
        raise ValueError(f"Unknown method '{method}'. Choose from: {list(methods)}")
    return methods[method](image, **kwargs)


def denoise_pipeline(image: np.ndarray,
                     steps: list[tuple[str, dict]] | None = None) -> np.ndarray:
    """
    Apply multiple denoising steps sequentially.

    Example
    -------
    >>> result = denoise_pipeline(img, [("bilateral", {"d": 9}),
    ...                                  ("gaussian",  {"kernel_size": 3})])
    """
    if steps is None:
        steps = [("bilateral", {})]
    result = image.copy()
    for method, params in steps:
        result = denoise(result, method, **params)
    return result
