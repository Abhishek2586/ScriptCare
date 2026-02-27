# Preprocessing Documentation – ScriptCare

## Overview

All prescription images pass through a 9-stage preprocessing pipeline before training.  
Configuration: `configs/preprocessing_config.yaml`

---

## Pipeline Order

```
Input Image
    │
    ▼
1. Quality Assessment  ──→ Reject if score < 0.35
    │
    ▼
2. Denoising           ──→ Bilateral filter (edge-preserving)
    │
    ▼
3. Border Removal      ──→ Remove scanner black borders
    │
    ▼
4. Skew Correction     ──→ Hough transform, correct up to ±45°
    │
    ▼
5. Contrast Enhancement──→ CLAHE (clip=2.0, tile=8×8)
    │
    ▼
6. Thresholding        ──→ DISABLED (keep colour for detection)
    │
    ▼
7. Size Normalization  ──→ Resize to 1024×1024 (pad, no crop)
    │
    ▼
8. Intensity Norm.     ──→ [0, 255] uint8 range normalisation
    │
    ▼
Output: Preprocessed 1024×1024 JPEG
```

---

## Module Details

### 1. Quality Assessment (`quality_assessment.py`)

| Metric | Method | Thresholds |
|--------|--------|-----------|
| Sharpness | Laplacian variance | >100 sharp, 50-100 medium, <50 blurred |
| Brightness | Mean pixel intensity | <60 dark, >200 overexposed |
| Contrast | RMS contrast | <30 low, >70 high |
| Resolution | Image dimensions | <500px low, >1000px high |
| **Overall score** | Weighted 0.0–1.0 | accept ≥0.6, review 0.4-0.6, reject <0.4 |

**Rejection threshold:** `min_score = 0.35` (configurable in `preprocessing_config.yaml`)

### 2. Denoising (`denoise.py`)

**Default:** Bilateral filter (d=9, σColor=75, σSpace=75)  
Edge-preserving — ideal for text images where sharp edges must be maintained.  
**Available:** non-local means (NLM), Gaussian blur, median blur.

### 3. Border Removal (`border_removal.py`)

**Default:** Threshold-based (finds content region by non-dark pixels, pads 10px)  
**Fallback:** If result is <50×50px, original image is returned.

### 4. Skew Correction (`skew_correction.py`)

**Default:** Hough Transform on edge-detected image.  
Detects angle, rotates with padding to avoid content loss.  
Range: –45° to +45°. Skip if angle < 0.1°.

### 5. Contrast Enhancement (`enhancement.py`)

**Default:** CLAHE on L channel of LAB colour space.  
- Clip limit: 2.0 (prevents over-amplification)  
- Tile grid: 8×8

### 6. Normalization (`normalization.py`)

**Size:** Pad to 1024×1024 (adds white padding — no content loss)  
**Intensity:** uint8 [0, 255] range normalisation

---

## Running Preprocessing

```bash
# Activate env
venv\Scripts\activate

# Run on all datasets
python scripts/preprocess_all_datasets.py

# Output goes to data/preprocessed/
```

**Report:** Each source directory generates a `processing_report.json` with per-image stats.

---

## Augmentation Pipeline (`augmentation.py`)

Used during training (not applied to images on disk — done on-the-fly by training code):

| Category | Transforms |
|----------|-----------|
| Geometric | Rotation ±10°, Perspective, ShiftScaleRotate ±10% |
| Quality | GaussBlur, MotionBlur, GaussNoise, ISONoise |
| Lighting | BrightnessContrast ±20%, Gamma, RGBShift |
| Document | RandomShadow, GridDistortion, ElasticTransform, CoarseDropout |
| Resolution | Downscale 50-90%, JPEG compression 70-95% |

**COCO bbox support:** All geometric transforms update bounding boxes automatically.
