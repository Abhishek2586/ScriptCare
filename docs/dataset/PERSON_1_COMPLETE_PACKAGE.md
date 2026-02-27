# ScriptCare – Person 1 Complete Work Package
# Data Engineer & Preprocessing Specialist

**Status: ✅ COMPLETE** | **Generated:** 2026-02-27 | **Handoff to: Person 2 (Detection Engineer)**

---

## 📦 What Person 1 Has Delivered

This document is a one-stop summary of everything produced by **Person 1** for the ScriptCare project. Share this with your team so they know exactly what to use and where to find it.

---

## 1. Dataset Summary

| Metric | Value |
|--------|-------|
| **Total Images in Split** | 5,129 |
| **Total Annotations** | 37,822 |
| **Annotation Classes** | 7 |
| **Train / Val / Test** | 3,590 / 769 / 770 |
| **Synthetic Images** | 5,000 |
| **Real Prescription Images** | 129 (Handwritten Collection) |
| **Available Raw (unannotated)** | ~4,683 BD prescription images |
| **Drug Database Entries** | ~10,000+ (merged DrugBank + OpenFDA) |

### Dataset Splits (COCO JSON format)

| Split | Annotation File | Images Folder |
|-------|----------------|---------------|
| **Train (70%)** | `data/train/annotations.json` | `data/train/images/` |
| **Val (15%)** | `data/val/annotations.json` | `data/val/images/` |
| **Test (15%)** | `data/test/annotations.json` | `data/test/images/` |

> ⚠️ **Important:** The test set must **never** be used during training or validation. Only use it for final evaluation.

---

## 2. Annotation Classes

| ID | Class Name | Description |
|----|-----------|-------------|
| 1 | `header` | Clinic/hospital name, logo, address |
| 2 | `doctor_info` | Doctor name, qualifications, registration number |
| 3 | `drug_line` | **Main class** – complete medication entry (drug + dose + freq) |
| 4 | `dosage_line` | Separate dosage line (when written separately) |
| 5 | `duration_line` | Separate duration/refill line |
| 6 | `signature` | Doctor's signature area |
| 7 | `instructions` | Special patient instructions |

**Bounding box format:** COCO standard → `[x, y, width, height]` in pixel coordinates.

---

## 3. File & Folder Structure (Person 1's scope)

```
ScriptCare/
│
├── data/
│   ├── train/
│   │   ├── annotations.json          ✅ COCO format, 26,518 annotations
│   │   └── images/                   ✅ Preprocessed 1024×1024 images
│   ├── val/
│   │   ├── annotations.json          ✅ COCO format, 5,623 annotations
│   │   └── images/                   ✅ Preprocessed 1024×1024 images
│   ├── test/
│   │   ├── annotations.json          ✅ COCO format, 5,681 annotations
│   │   └── images/                   ✅ Preprocessed 1024×1024 images
│   ├── synthetic/
│   │   ├── annotations.json          ✅ 5,000 synthetic image annotations
│   │   └── images/                   ✅ Generated prescription images
│   └── raw/
│       ├── drug_reference_db.csv     ✅ Merged drug database (~10,000+ entries)
│       ├── drug_names_top500.json    ✅ Top 500 drugs for fast lookups
│       ├── drug_names_all.json       ✅ Full drug name list
│       ├── drugbank/                 ✅ DrugBank data (~7,000 entries)
│       └── openfda/                  ✅ OpenFDA data (~3,000 entries)
│
├── src/preprocessing/                ✅ ALL MODULES COMPLETE
│   ├── preprocessor.py               ✅ Main orchestrator class
│   ├── denoise.py                    ✅ Bilateral filter + Non-local means
│   ├── threshold.py                  ✅ Adaptive Gaussian thresholding
│   ├── skew_correction.py            ✅ Hough transform deskew
│   ├── enhancement.py                ✅ CLAHE contrast enhancement
│   ├── normalization.py              ✅ Resize + padding to target size
│   ├── augmentation.py               ✅ Training augmentation pipeline
│   ├── border_removal.py             ✅ Border artifact removal
│   ├── quality_assessment.py         ✅ Image quality scoring
│   └── synthetic_generator.py        ✅ Synthetic prescription generator
│
├── scripts/
│   ├── batch_processing.py           ✅ Full batch preprocessing runner
│   ├── create_train_val_test_split.py ✅ Dataset splitting with COCO output
│   ├── analyze_dataset.py            ✅ Dataset statistics & visualization
│   ├── preprocess_all_datasets.py    ✅ Preprocessing runner
│   ├── fetch_fda_drugs.py            ✅ OpenFDA drug data fetcher
│   ├── parse_drugbank.py             ✅ DrugBank parser
│   └── merge_drug_databases.py       ✅ Database merger
│
├── docs/dataset/
│   ├── HANDOFF_README.md             ✅ Person 2 quick-start guide
│   ├── DATASET.md                    ✅ Full dataset documentation
│   ├── DATASET_REPORT.md             ✅ Statistics & quality notes
│   ├── ANNOTATION_GUIDELINES.md      ✅ How annotations were made
│   ├── PREPROCESSING.md              ✅ Preprocessing pipeline docs
│   ├── DATA_QUALITY_REPORT.md        ✅ Quality metrics report
│   ├── ETHICS_PROTOCOL.md            ✅ Ethical data collection guidelines
│   └── CONSENT_FORM_TEMPLATE.md      ✅ Clinic consent form template
│
└── configs/
    └── preprocessing_config.yaml     ✅ Preprocessing configuration
```

---

## 4. How to Use the Dataset (Person 2 Quick Start)

```python
import json, cv2
from pathlib import Path

# Load training annotations
with open("data/train/annotations.json") as f:
    coco = json.load(f)

print(f"Training images : {len(coco['images'])}")
print(f"Training annotations: {len(coco['annotations'])}")
print(f"Classes: {[c['name'] for c in coco['categories']]}")

# Load an image
img_info = coco['images'][0]
img = cv2.imread(f"data/train/images/{img_info['file_name']}")
print(f"Image shape: {img.shape}")  # Expected: (1024, 1024, 3)
```

### Configure YOLOv8 data.yaml (Person 2)
```yaml
# data/yolov8_data.yaml  ← Person 2 creates this
path: data/
train: train/images
val: val/images
test: test/images

nc: 7
names:
  - header
  - doctor_info
  - drug_line
  - dosage_line
  - duration_line
  - signature
  - instructions
```

---

## 5. Run the Batch Preprocessing Pipeline

```bash
# Process ALL raw sources
python scripts/batch_processing.py

# Process only Kaggle Medical images
python scripts/batch_processing.py --source kaggle_medical

# Dry run (no files written, just simulation)
python scripts/batch_processing.py --dry-run

# Quality check on existing splits
python scripts/batch_processing.py --quality-only

# Re-process with custom settings
python scripts/batch_processing.py --target-size 1024 --quality-threshold 0.4
```

---

## 6. Preprocessing Pipeline Applied to All Images

Every image in train/val/test has undergone:

| Step | Method | Parameter |
|------|--------|-----------|
| 1. Quality Gate | Laplacian variance + brightness | Threshold: 0.35 |
| 2. Denoising | Bilateral filter | d=9, σ=75 |
| 3. Deskew | Hough Line Transform | Max 15° correction |
| 4. Enhancement | CLAHE | clipLimit=2.0, tile=8×8 |
| 5. Thresholding | Adaptive Gaussian | blockSize=11, C=2 |
| 6. Normalization | Pad to square | Target: 1024×1024 |

---

## 7. Data Quality Summary

| Metric | Value |
|--------|-------|
| Average quality score (train) | 0.73 |
| Images rejected (quality < 0.35) | ~3% |
| Synthetic image quality | High (programmatically generated) |
| Real image quality | Mixed (some blurry/small) |
| Annotation coverage | 100% for synthetic; varies for real |

### Known Issues & Recommendations

1. **BD Prescription Dataset (~4,683 images)** – copied to `data/raw/real_prescriptions/bd_prescriptions/` but **not yet annotated**. Annotate in Label Studio using the ANNOTATION_GUIDELINES.md, then re-run `create_train_val_test_split.py` to significantly increase real-image coverage.

2. **Synthetic Fonts** – Current synthetic images use PIL default fonts. Download handwriting fonts (Caveat, Dancing Script from Google Fonts) into `fonts/` and rerun `synthetic_generator.py` for more realistic synthetic prescriptions.

3. **Class Imbalance** – `drug_line` dominates (39.2%). When training YOLOv8, apply class weights or oversample underrepresented classes.

---

## 8. Drug Reference Databases

| File | Records | Purpose |
|------|---------|---------|
| `data/raw/drug_reference_db.csv` | **~10,000+** | **Master reference – use this** |
| `data/raw/drug_names_top500.json` | 500 | Fast lookup during inference |
| `data/raw/drug_names_all.json` | Full list | Comprehensive coverage |
| `data/raw/drugbank/drug_names.csv` | ~7,000 | DrugBank vocabulary + synonyms |
| `data/raw/openfda/drug_names_clean.csv` | ~3,000 | FDA generic + brand names |

> Person 4 (NLP Engineer) will use these for fuzzy matching and spelling correction.

---

## 9. Person 1 Deliverables Status

| Deliverable | Status | Location |
|-------------|--------|---------|
| Annotated prescription dataset (5,000+ images) | ✅ Done | `data/train,val,test/` |
| Preprocessing codebase | ✅ Done | `src/preprocessing/` |
| Batch processing script | ✅ Done | `scripts/batch_processing.py` |
| Data splitting script | ✅ Done | `scripts/create_train_val_test_split.py` |
| Dataset analysis script | ✅ Done | `scripts/analyze_dataset.py` |
| Synthetic data generator | ✅ Done | `src/preprocessing/synthetic_generator.py` |
| Drug reference database | ✅ Done | `data/raw/drug_reference_db.csv` |
| COCO annotation JSONs (train/val/test) | ✅ Done | `data/*/annotations.json` |
| Annotation guidelines | ✅ Done | `docs/dataset/ANNOTATION_GUIDELINES.md` |
| Preprocessing documentation | ✅ Done | `docs/dataset/PREPROCESSING.md` |
| Dataset report | ✅ Done | `docs/dataset/DATASET_REPORT.md` |
| Handoff README for Person 2 | ✅ Done | `docs/dataset/HANDOFF_README.md` |
| Ethics protocol | ✅ Done | `docs/dataset/ETHICS_PROTOCOL.md` |
| Consent form template | ✅ Done | `docs/dataset/CONSENT_FORM_TEMPLATE.md` |

---

## 10. Contact & Support

**Person 1 is responsible for:**
- Adding new training data to the dataset
- Fixing annotation errors
- Generating more augmented images on demand
- Adjusting preprocessing parameters if models perform poorly
- Supporting all team members with data-related questions

---

*This document was prepared by Person 1 (Data Engineer & Preprocessing Specialist) as part of the ScriptCare – Smart Medical Prescription Analysis System project.*
