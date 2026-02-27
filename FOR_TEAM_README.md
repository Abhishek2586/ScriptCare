# 📦 ScriptCare – Shared Dataset Package
## For Team Members (Person 2, 3, 4, 5)

**Prepared by:** Person 1 (Dataset & Preprocessing Engineer)  
**Date:** 2026-02-27  
**Version:** 1.0

---

## ⚡ Start Here (Person 2 – Detection Engineer)

**Dataset is ready. You can start training today.**

```python
# Install requirements first:
# pip install opencv-python pillow numpy pyyaml

from src.utils.data_loader import ScriptCareDataset, verify_dataset

# Verify everything is intact
verify_dataset("data/train/annotations.json", "data/train/images/")

# Load training set
ds = ScriptCareDataset("data/train/annotations.json", "data/train/images/")
print(f"Training images: {len(ds)}")

# Iterate
for image, annotations in ds:
    # image       → numpy array H×W×3 (BGR, uint8)
    # annotations → list of dicts:
    #   {id, image_id, category_id, bbox:[x,y,w,h], area, text, iscrowd}
    pass

# Visualize sample with annotations drawn
ds.visualize(0)  # Shows first image with colored bboxes
```

---

## 📊 What's Ready

| Item | Status | Location |
|------|--------|----------|
| Train set | ✅ 3,590 images + 26,518 annotations | `data/train/` |
| Val set | ✅ 769 images + 5,623 annotations | `data/val/` |
| Test set | ✅ 770 images + 5,681 annotations | `data/test/` |
| Drug reference DB | ✅ 10,000+ drug names | `data/raw/drug_reference_db.csv` |
| Dataset stats | ✅ 6 charts generated | `results/dataset_statistics/` |
| Preprocessing code | ✅ 9 modules | `src/preprocessing/` |
| Data loader | ✅ Ready | `src/utils/data_loader.py` |

---

## 🏷️ Annotation Classes

| ID | Name | Description |
|----|------|-------------|
| 1 | `header` | Clinic/hospital name, logo, address |
| 2 | `doctor_info` | Doctor name, qualification, reg. number |
| 3 | `drug_line` | **Complete medication line** (most important!) |
| 4 | `dosage_line` | Separate dosage (when split) |
| 5 | `duration_line` | Separate duration (when split) |
| 6 | `signature` | Doctor's handwritten signature |
| 7 | `instructions` | Patient instructions |

---

## 📁 Key Files

```
ScriptCare/
├── data/train/annotations.json   ← COCO format, 3,590 images
├── data/val/annotations.json     ← 769 images
├── data/test/annotations.json    ← 770 images (DON'T touch during training!)
├── data/raw/drug_reference_db.csv ← Drug name lookup (~10,000 entries)
├── configs/data_config.yaml      ← Dataset config (paths, classes)
├── configs/preprocessing_config.yaml ← Pipeline settings
├── src/utils/data_loader.py      ← Load data with this
├── docs/dataset/HANDOFF_README.md ← Detailed Person 2 guide
└── results/dataset_statistics/   ← 6 charts + dataset_summary.json
```

---

## 💊 Drug Reference Database

```python
import pandas as pd
drugs = pd.read_csv("data/raw/drug_reference_db.csv")
# Column: drug_name (~10,000 entries from DrugBank + FDA)
```

**FDA API** (for additional queries):  
`https://api.fda.gov/drug/label.json?api_key=i0JHO7TTZmMwAHMcAIqZQLd61H8bdyQE3iVPMraP`

---

## ⚙️ Preprocessing Pipeline

To preprocess your own new images using our pipeline:

```python
from src.preprocessing.preprocessor import Preprocessor

pp = Preprocessor("configs/preprocessing_config.yaml")

import cv2
image = cv2.imread("your_prescription.jpg")
result = pp.process_image(image)

if result["accepted"]:
    processed = result["image"]  # 1024×1024 normalized image
```

---

## 📋 For Person 3 (HTR Engineer)

The `text` field in each annotation contains the transcription:

```python
for image, anns in ds:
    for ann in anns:
        if ann["category_id"] == 3:  # drug_line
            region_text = ann["text"]  # e.g. "Tab Amoxicillin 500mg BD x 7 days"
            bbox = ann["bbox"]         # [x, y, w, h]
```

---

## 📋 For Person 4 (NER Engineer)

Drug names for NER training come from:
- `data/raw/drug_reference_db.csv` — complete merged drug list
- `data/raw/drug_names_top500.json` — top 500 for quick testing

Common entities to extract from `drug_line` text:
- **Drug Name** (e.g., Amoxicillin)
- **Dosage** (e.g., 500mg)
- **Frequency** (e.g., BD, TDS, OD)
- **Duration** (e.g., 7 days, 2 weeks)
- **Route** (PO, IV, IM)
- **Instructions** (after meals, before sleep)

---

## ⚠️ Important Notes

1. **Do NOT move or rename** files in `data/train/`, `data/val/`, `data/test/` — paths are hardcoded in annotation JSON
2. **Test set is held out** — don't use `data/test/` during training
3. **BD prescription images** (~4,683 real images) are in `data/raw/real_prescriptions/bd_prescriptions/` but **not yet annotated** — team annotation sprint needed
4. **Synthetic images** use PIL default font — quality improves if handwriting `.ttf` fonts are added to `fonts/` and regenerated

---

## 📞 Questions?

Contact **Person 1** for:
- Additional augmented data
- More synthetic images
- Data quality issues
- Extra test sets (blurred/rotated/low-quality)
- Any custom drug name additions
