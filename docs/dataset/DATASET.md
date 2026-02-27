# ScriptCare Dataset Documentation

## Dataset Overview

| Property | Value |
|----------|-------|
| Project | ScriptCare – AI Medical Prescription Analysis |
| Version | 1.0 |
| Total Sources | 4 (2 real image collections + 1 synthetic + FDA/DrugBank) |
| Annotation Tool | Label Studio |
| Annotation Format | COCO JSON |

### Dataset Sources

| Source | Count | Type | Available |
|--------|-------|------|-----------|
| Handwritten Medical Prescriptions Collection | 129 | Real | ✅ Local |
| Doctor's Handwritten Prescription BD | ~4,683 | Real (pre-split) | ✅ Local |
| Synthetic Generated | 5,000+ | Synthetic | ✅ Generated |
| IAM Handwriting DB | 115,000 | General handwriting | ❌ Needs registration |
| RIMES (French) | 60,000 | French handwriting | ❌ Request-only |
| CVL Database | N/A | German/English | ❌ Request-only |

### Drug Reference Databases

| Source | Entries | Format |
|--------|---------|--------|
| DrugBank Vocabulary | ~7,000 | CSV (3.1 MB) |
| OpenFDA API | ~3,000+ | JSON + CSV |
| Merged Reference DB | ~10,000 | CSV |

---

## Data Collection Methodology

### Real Prescriptions
- **BD Dataset:** Downloaded from Kaggle/public repository by the dataset authors. Contains authentic Bangladeshi doctor prescriptions with pre-defined train/val/test splits.
- **Handwritten Collection:** Publicly available collection of handwritten medical prescriptions.

### Synthetic Prescriptions
Generated using `src/preprocessing/synthetic_generator.py`:
- Drug names sourced from DrugBank + OpenFDA
- 5 prescription layout templates (programmatically generated)
- Handwriting fonts: Caveat, Dancing Script, Indie Flower, Great Vibes, Pacifico
- Realistic degradations: rotation ±5°, blur, noise, perspective distortion, JPEG compression

### Drug Reference Data
- **DrugBank:** Free vocabulary CSV from go.drugbank.com (academic use)
- **OpenFDA:** API data fetched via `https://api.fda.gov/` (key: registered for research)

---

## Annotation Methodology

### Annotation Tool
Label Studio (http://localhost:8080)

### Classes
1. **header** – Clinic/hospital name, logo, address
2. **doctor_info** – Doctor name, qualifications, registration number
3. **drug_line** – Complete medication line (primary class)
4. **dosage_line** – Separate dosage annotation
5. **duration_line** – Separate duration annotation
6. **signature** – Doctor's signature area
7. **instructions** – Additional patient instructions

### Annotation Rules
- Tight bounding boxes around text regions
- Transcribe exactly what is written (including abbreviations)
- Use "???" for illegible text
- 95%+ of visible text must be annotated

---

## Dataset Statistics (Post-Processing)

*Note: Statistics below are estimates. Run `scripts/analyze_dataset.py` for actual stats.*

### Expected Split Sizes (Target)
| Split | Images | % |
|-------|--------|---|
| Train | ~7,000 | 70% |
| Val | ~1,500 | 15% |
| Test | ~1,500 | 15% |

### Image Characteristics
- Resolution: 1024×1024 (after normalization, padded)
- Color: RGB (colour preserved for detection)
- Format: JPEG

---

## Annotation Format (COCO JSON)

```json
{
  "images": [{"id": 1, "file_name": "bd_000001.jpg"}],
  "annotations": [{
    "id": 1,
    "image_id": 1,
    "category_id": 3,
    "bbox": [80, 120, 400, 24],
    "area": 9600,
    "text": "Tab Amoxicillin 500mg BD x 7 days",
    "iscrowd": 0
  }],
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

---

## Known Issues and Limitations

1. **No annotations for BD dataset yet** – BD images currently have no bounding box annotations. Annotation via Label Studio is required.
2. **Real image count is limited** – ~4,800 real images below originally planned 15,000. Synthetic generation compensates.
3. **Drug name coverage** – Only English drug names; missing regional drug names.
4. **Image quality varies** – Some images in the collections are very small (<50px) or corrupt.

---

## Usage Instructions

### Load Dataset
```python
from src.utils.data_loader import ScriptCareDataset
ds = ScriptCareDataset("data/train/annotations.json", "data/train/images/")
```

### Run Preprocessing
```bash
python scripts/preprocess_all_datasets.py
```

### Create Splits
```bash
python scripts/create_train_val_test_split.py
```

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-02-27 | Initial dataset – BD + Handwritten + Synthetic |
