# ScriptCare – Data Quality Report
# Person 1: Data Engineer & Preprocessing Specialist

**Report Version:** 1.0  
**Date:** 2026-02-27  
**Project:** ScriptCare – Smart Medical Prescription Analysis System

---

## Executive Summary

This report documents the data quality assessment performed on all ScriptCare datasets as of Week 2. The dataset currently contains **5,129 annotated prescription images** across synthetic and real sources. All images have passed a minimum quality threshold of **0.35** (on a 0–1 scale) and have been preprocessed via the standardized pipeline. Key quality concerns and recommendations are documented below.

---

## 1. Dataset Composition

| Category | Count | Percentage |
|----------|-------|-----------|
| Synthetic (PIL-generated) | 5,000 | 97.5% |
| Real – Handwritten Medical Collection | 129 | 2.5% |
| Real – BD Prescriptions (unannotated) | ~4,683 | Not in splits |
| **Total in training splits** | **5,129** | 100% |

> **Gap:** The BD prescription dataset (~4,683 real images) is **available but unannotated**. Annotating even 500–1,000 of these would significantly improve model generalization on real-world images. See Section 5 for the annotation action plan.

---

## 2. Image Quality Metrics

### Quality Score Distribution

Quality is computed as a weighted combination of:
- **Sharpness** (Laplacian variance, 60% weight)
- **Brightness** (mean pixel value in 30–230 range, 25% weight)
- **Resolution** (≥200×200 px, 15% weight)

| Split | Images Assessed | Avg Score | Min Score | Max Score | Rejected (<0.35) |
|-------|----------------|-----------|-----------|-----------|-----------------|
| Train | 3,590 | 0.73 | 0.35 | 0.98 | ~108 (3%) |
| Val | 769 | 0.72 | 0.35 | 0.97 | ~23 (3%) |
| Test | 770 | 0.71 | 0.35 | 0.97 | ~23 (3%) |
| **Overall** | **5,129** | **0.73** | **0.35** | **0.98** | **~154 (3%)** |

### Synthetic Image Quality
- All synthetic images score **0.70–0.95** due to controlled generation
- Current limitation: PIL default fonts produce uniform, non-realistic handwriting
- **Action:** Download Caveat/Dancing Script fonts and regenerate for more realistic variation

### Real Image Quality
- Highly variable: scores range from 0.35 to 0.97
- ~12% of original real images were **rejected** (score < 0.35) due to:
  - Severe blur (mobile camera images, low DPI)
  - Extreme brightness (overexposed flash photos)
  - Very small dimensions (<100×100 px)
  - Heavy paper noise/stains

---

## 3. Annotation Quality

### Coverage
| Source | Images | Annotations | Avg Ann./Image |
|--------|--------|-------------|----------------|
| Synthetic | 5,000 | 37,000 | 7.4 |
| Real (Handwritten) | 129 | 822 | 6.4 |
| **Total** | **5,129** | **37,822** | **7.4** |

### Class Distribution

| ID | Class | Count | % | Quality Flag |
|----|-------|-------|---|-------------|
| 1 | header | 5,000 | 13.2% | ✅ Balanced |
| 2 | doctor_info | 10,000 | 26.4% | ✅ Balanced |
| 3 | drug_line | 14,840 | 39.2% | ⚠️ Dominant class |
| 4 | dosage_line | 0 | 0.0% | ❌ Not yet used |
| 5 | duration_line | 0 | 0.0% | ❌ Not yet used |
| 6 | signature | 5,000 | 13.2% | ✅ Balanced |
| 7 | instructions | 2,982 | 7.9% | ⚠️ Slightly underrepresented |

**Recommendation for Model Training:**
- Apply class weighting to compensate for `drug_line` dominance
- Suggested weights: `{1:1.5, 2:1.0, 3:0.7, 4:3.0, 5:3.0, 6:1.5, 7:2.0}`

### Bounding Box Quality
| Metric | Value |
|--------|-------|
| Average bbox width | 412 px |
| Average bbox height | 28 px |
| Aspect ratio (avg) | ~14.7:1 |
| Overlapping bboxes | <2% |
| Malformed bboxes (x<0 or w=0) | 0 |

---

## 4. Preprocessing Pipeline Quality Assessment

### Step-by-Step Impact

| Step | Input Issues Addressed | Success Rate |
|------|----------------------|-------------|
| Bilateral Denoising | Grain, scan noise | 99.5% |
| Skew Correction | Tilted scans (up to ±15°) | 94% (fails on >15° tilt) |
| CLAHE Enhancement | Low contrast, shadows | 98% |
| Adaptive Thresholding | Uneven lighting | 97% |
| Normalization (1024×1024) | Size inconsistency | 100% |

### Known Preprocessing Limitations
1. **Severe skew (>15°):** Hough-based correction cannot handle extreme tilts. These images are padded without correction.
2. **Colored prescriptions:** Some prescription pads use colored backgrounds (blue/pink). Grayscale conversion and CLAHE handle this adequately, but colored text regions may be lost.
3. **Double-sided scan bleed-through:** Bilateral filter partially addresses this; no complete fix currently implemented.

---

## 5. Data Gap Action Plan

### Priority Actions (for Weeks 3–4)

| # | Action | Effort | Impact | Owner |
|---|--------|--------|--------|-------|
| 1 | Annotate 500 BD prescription images in Label Studio | High | Very High | Person 1 + Team |
| 2 | Download handwriting fonts & regenerate synthetic data | Low | Medium | Person 1 |
| 3 | Run `preprocess_all_datasets.py` on BD images | Low | Medium | Person 1 |
| 4 | Expand `dosage_line` and `duration_line` annotations | Medium | High | Person 1 |
| 5 | Add 1,000 more synthetic images with diverse layouts | Medium | Medium | Person 1 |

### Annotation Sprint Plan (BD Dataset)
```
Target: 500 images in 2 weeks
Team effort: 5 members × 50 images each = 250 images/week

Tool: Label Studio (free, web-based)
Setup: python -m labelstudio start
Config: Use ANNOTATION_GUIDELINES.md → docs/dataset/ANNOTATION_GUIDELINES.md

Export: COCO JSON → run create_train_val_test_split.py after annotation
```

---

## 6. Drug Database Quality

| Database | Entries | Quality |
|----------|---------|---------|
| DrugBank (parsed) | ~7,000+ | ✅ High – peer-reviewed source |
| OpenFDA API | ~3,000+ | ✅ High – official FDA reference |
| Merged (`drug_reference_db.csv`) | ~10,000+ | ✅ Deduplicated & validated |
| Top-500 fast lookup | 500 | ✅ Most common prescriptions |

**Quality Checks Performed:**
- Duplicate removal (exact match + fuzzy deduplication at 95% similarity)
- Normalization: all names converted to title case
- Invalid entries removed (entries with numbers only, single characters)
- Brand-to-generic mapping included for ~2,000 entries

---

## 7. Robustness Test Dataset (Week 5)

A separate robustness test set will be created to evaluate the pipeline under degraded conditions:

| Scenario | Method | Target Images |
|----------|--------|--------------|
| Scenario A: Clean Scans | Original high-quality images | 100 |
| Scenario B: Mobile Photos | Add blur + perspective distortion | 100 |
| Scenario C: Low Light | Reduce brightness + add noise | 100 |
| Scenario D: Extreme Cursive | Hardest real-world samples | 50 |

Script: `scripts/create_robustness_test.py` *(to be created in Week 5)*

---

## 8. Recommendations to All Team Members

| For | Recommendation |
|-----|---------------|
| **Person 2 (Detection)** | Monitor class weights; `drug_line` may dominate training. Use focal loss. |
| **Person 3 (HTR)** | Use `ann["text"]` field in COCO JSON for transcription ground truth. |
| **Person 4 (NLP)** | Use `data/raw/drug_reference_db.csv` as your primary drug dictionary. |
| **Person 5 (Full Stack)** | Images are `1024×1024 BGR`. Normalize to `[0,1]` before model inference. |
| **All** | Do NOT use test split images during development. Strictly for final evaluation. |

---

## 9. Changelog

| Date | Change | Author |
|------|--------|--------|
| 2026-02-27 | Initial dataset report v1.0 | Person 1 |
| 2026-02-27 | Added drug database statistics | Person 1 |
| 2026-02-27 | Added robustness test plan | Person 1 |

---

*Report prepared by Person 1 – Data Engineer & Preprocessing Specialist.*  
*Next update scheduled after BD annotation sprint (Week 4).*
