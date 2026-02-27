# HANDOFF README – For Person 2 (Detection Engineer)

## Quick Start

**Dataset Location:** `d:\SCare\ScriptCare\data\`

### Load the Dataset

```python
from src.utils.data_loader import ScriptCareDataset, verify_dataset

# Verify dataset integrity
verify_dataset("data/train/annotations.json", "data/train/images/")

# Load training set
train_ds = ScriptCareDataset("data/train/annotations.json", "data/train/images/")

# Iterate
for image, annotations in train_ds:
    # image: numpy array (H x W x 3, BGR)
    # annotations: list of dicts with keys:
    #   id, image_id, category_id, bbox [x,y,w,h], area, text, iscrowd
    pass

# Visualize sample
train_ds.visualize(0)
```

---

## Dataset Summary

| Split | Images | Annotations |
|-------|--------|-------------|
| Train | ~3,400+ | ~20,000+ |
| Val   | ~700+  | ~4,000+  |
| Test  | ~700+  | ~4,000+  |

**Sources:**
- `bd` prefix → Doctor's Handwritten Prescription BD dataset (pre-split by authors)
- `hw` prefix → Handwritten Medical Prescriptions Collection (129 images)
- `sy` prefix → Synthetic generated prescriptions (5,000+)

---

## Annotation Format (COCO JSON)

**File:** `data/train/annotations.json`

```json
{
  "images": [
    {"id": 1, "file_name": "bd_000001.jpg", "source": "bd"}
  ],
  "annotations": [
    {
      "id": 1,
      "image_id": 1,
      "category_id": 3,
      "bbox": [80, 120, 400, 24],
      "area": 9600,
      "text": "Tab Amoxicillin 500mg BD x 7 days",
      "iscrowd": 0
    }
  ],
  "categories": [
    {"id": 1, "name": "header"},
    {"id": 2, "name": "doctor_info"},
    {"id": 3, "name": "drug_line"},
    {"id": 4, "name": "dosage_line"},
    {"id": 5, "name": "duration_line"},
    {"id": 6, "name": "signature"},
    {"id": 7, "name": "instructions"}
  ]
}
```

**bbox format:** `[x, y, width, height]` (COCO standard, pixel coordinates)

---

## 7 Annotation Classes

| ID | Name | Description |
|----|------|-------------|
| 1 | header | Clinic/hospital name, logo, address |
| 2 | doctor_info | Doctor name, qualifications, reg. number |
| 3 | drug_line | Complete medication line (most important!) |
| 4 | dosage_line | Separate dosage if on its own line |
| 5 | duration_line | Separate duration if on its own line |
| 6 | signature | Doctor's signature |
| 7 | instructions | Special patient instructions |

---

## Drug Reference Databases

Three drug name files are available for validation:

| File | Records | Use |
|------|---------|-----|
| `data/raw/drugbank/drug_names.csv` | ~7,000 | DrugBank vocabulary + synonyms |
| `data/raw/openfda/drug_names_clean.csv` | ~2,000 | FDA generic + brand names |
| `data/raw/drug_reference_db.csv` | Merged | **Use this one** |
| `data/raw/drug_names_top500.json` | 500 | Top 500 for fast lookups |

---

## Preprocessing Applied

All images in `data/train/`, `data/val/`, `data/test/` have been preprocessed:
1. Quality assessment (rejected if score < 0.35)
2. Bilateral denoising
3. Border removal
4. Skew correction (Hough transform)
5. CLAHE contrast enhancement
6. Normalized to 1024×1024 (pad strategy)

**Config:** `configs/preprocessing_config.yaml`

---

## Important Notes

1. **BD dataset is pre-split** – respect the original train/val/test splits (do not shuffle BD images across splits to avoid data leakage).
2. **Synthetic images** have 100% annotation coverage; real images may not.
3. **Text transcription** available in `ann["text"]` field – useful for HTR (Person 3).
4. **Image size** after preprocessing: all `1024×1024` (padded, not cropped).
5. **Quality scores** logged in `data/preprocessed/*/processing_report.json`.

---

## Contact

**Person 1 (Dataset Engineer)** – contact for:
- Missing annotations
- Quality issues
- Additional data requests
- Augmentation parameter adjustments
