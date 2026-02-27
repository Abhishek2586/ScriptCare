# ScriptCare Dataset Report – v1.0

**Generated:** 2026-02-27  
**Person 1 (Dataset Engineer)**

---

## Summary Table

| Metric | Value |
|--------|-------|
| Total Images | **5,129** |
| Total Annotations | **37,822** |
| Annotation Classes | 7 |
| Real Images | 129 (Handwritten Collection) |
| Synthetic Images | 5,000 |
| Average Ann./Image | 7.4 |
| Max Ann./Image | 10 |
| Target Image Size | 1024 × 1024 px |

---

## Split Statistics

| Split | Images | Annotations | % of Total |
|-------|--------|-------------|-----------|
| Train | 3,590 | 26,518 | 70% |
| Val | 769 | 5,623 | 15% |
| Test | 770 | 5,681 | 15% |

---

## Class Distribution

| ID | Class | Count | % of Annotations |
|----|-------|-------|-----------------|
| 1 | header | 5,000 | 13.2% |
| 2 | doctor_info | 10,000 | 26.4% |
| 3 | drug_line | 14,840 | 39.2% |
| 4 | dosage_line | 0 | 0.0% |
| 5 | duration_line | 0 | 0.0% |
| 6 | signature | 5,000 | 13.2% |
| 7 | instructions | 2,982 | 7.9% |

> Note: `dosage_line` and `duration_line` are included as annotation classes but presently only `drug_line` is used (dosage/duration embedded in the drug line). These classes become active when annotation sprint annotates real images with split lines.

---

## Source Distribution

| Source | Images | % |
|--------|--------|---|
| Synthetic (Generated) | 5,000 | 97.5% |
| Handwritten Collection | 129 | 2.5% |
| BD Prescriptions (pre-split) | 0* | 0% |

> *BD dataset images (~4,683) were copied to `data/raw/real_prescriptions/bd_prescriptions/` but were **not included** in the split because they currently have no bounding box annotations. They must be annotated in Label Studio first, then re-run `create_train_val_test_split.py`.

---

## Visualizations

All charts saved to `results/dataset_statistics/`:

| Chart | Description |
|-------|-------------|
| `class_distribution.png` | Bar chart of annotation counts per class |
| `split_distribution.png` | Bar + pie showing train/val/test sizes |
| `annotations_per_image.png` | Distribution of how many annotations per image |
| `bbox_sizes.png` | Distribution of bounding box widths and heights |
| `source_distribution.png` | Pie chart of image sources |
| `sample_images_grid.png` | 20 sample training images with annotations overlaid |

---

## Drug Database Statistics

| Database | Entries |
|----------|---------|
| DrugBank Vocabulary | ~7,000+ (incl. synonyms) |
| OpenFDA API | ~3,000+ (generic + brand) |
| Merged Reference DB | ~10,000+ unique entries |

---

## Data Quality Notes

1. **Synthetic images** were generated using PIL default font (no .ttf fonts installed yet). Recommend downloading Caveat/Dancing Script fonts and regenerating for more realistic handwriting.
2. **Real prescription images** in the Handwritten Collection vary in quality (some very small/blurry). Quality assessment filtered out images scoring < 0.35.
3. **BD dataset** needs human annotation before inclusion in training splits.
4. **Class imbalance** exists: `drug_line` (39.2%) dominates, while `dosage_line` and `duration_line` are absent (not yet used). Monitor during training and apply class weights if needed.

---

## Recommendations

1. Annotate BD prescription images → significantly increase real image coverage
2. Download handwriting fonts → improve synthetic image quality
3. Run `scripts/preprocess_all_datasets.py` → get quality scores for all images
4. Target more data diversity: varied layouts, lighting conditions, paper types
