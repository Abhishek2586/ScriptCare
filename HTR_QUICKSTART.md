# HTR Quick Start Guide

## Complete Workflow in 5 Steps

### Step 1: Install Dependencies

```bash
cd d:\SCare\ScriptCare
pip install -r requirements.txt
```

### Step 2: Crop Text Regions from Prescription Images

```bash
# Using your trained YOLO detection model
python crop_regions.py path/to/prescription/images
```

Output: `cropped/` directory with detected text regions

### Step 3: Prepare Annotations

```bash
# Create annotation template
python scripts/prepare_htr_annotations.py \
    --cropped_dir cropped\
    --output_dir data/htr_prepared\
    --mode manual \
    --split
```

Then edit the generated JSON files to add ground truth text.

### Step 4: Train TrOCR Model

```bash
python scripts/train_htr.py \
    --train_images data/htr_prepared/train \
    --train_annotations data/htr_prepared/train_annotations.json \
    --val_images data/htr_prepared/val \
    --val_annotations data/htr_prepared/val_annotations.json \
    --output_dir results/htr/my_model \
    --epochs 50 \
    --batch_size 8
```

Model will be saved to: `results/htr/my_model/best_model`

### Step 5: Run Inference

```bash
# Process cropped images
python scripts/batch_process_htr.py \
    --model_path results/htr/my_model/best_model \
    --input_dir cropped\
    --output_dir results/htr/predictions \
    --batch_size 16
```

Results: `results/htr/predictions/all_predictions.json`

---

## Timeline (Person3 Deliverables)

### Week 3-4: Setup ✅
- [x] Install dependencies
- [x] Set up TrOCR model
- [x] Create dataset class
- [ ] Annotate 500+ samples

### Week 5-6: Training ✅
- [ ] Fine-tune TrOCR
- [ ] Monitor CER/WER
- [ ] Save best checkpoints
- [ ] Achieve CER < 0.2

### Week 7: Optimization ✅
- [ ] Benchmark inference speed
- [ ] Optimize batch size
- [ ] Test on full dataset
- [ ] Document performance

### Week 8: Integration ✅
- [ ] Create inference API
- [ ] Integrate with detection (Person 2)
- [ ] Connect to NER (Person 4)
- [ ] Final evaluation report

---

## Key Commands Reference

### Training
```bash
python scripts/train_htr.py --help
```

### Evaluation
```bash
python scripts/evaluate_htr.py \
    --model_path results/htr/my_model/best_model \
    --test_images data/test \
    --test_annotations data/test_annotations.json \
    --output_dir results/htr/eval
```

### Batch Processing
```bash
python scripts/batch_process_htr.py \
    --model_path results/htr/my_model/best_model \
    --input_dir cropped\
    --benchmark
```

### Integration Example
```bash
python examples/integration_example.py test_image.jpg
```

---

## Expected Outputs

After training, you should have:

```
results/htr/my_model/
├── best_model/           # Best performing model
│   ├── config.json
│   ├── pytorch_model.bin
│   └── processor_config.json
├── checkpoints/          # All checkpoints
│   ├── checkpoint_epoch_5.pt
│   ├── checkpoint_epoch_10.pt
│   └── best_model.pt
└── logs/
    ├── metrics_history.json
    ├── training_log.jsonl
    ├── training_curves.png
    └── EVALUATION_REPORT.md
```

---

## Performance Targets

| Metric | Target | Status |
|--------|--------|--------|
| CER (Validation) | < 0.15 | ⏳ |
| WER (Validation) | < 0.25 | ⏳ |
| Inference Speed (GPU) | > 30 img/s | ⏳ |
| Inference Speed (CPU) | > 3 img/s | ⏳ |

---

## Common Issues & Solutions

### Issue: Out of Memory
```bash
# Reduce batch size
--batch_size 4
```

### Issue: Slow Training
```bash
# Use GPU acceleration
--device cuda
```

### Issue: Poor Accuracy
1. Check annotation quality
2. Increase training data
3. Train for more epochs
4. Adjust learning rate (try 3e-5 or 7e-5)

---

## Next Steps After HTR

1. **Integrate with Detection** (Person 2)
   - Use `crop_regions.py` to extract text
   - Pass crops to HTR model

2. **Integrate with NER** (Person 4)
   - Send recognized text to NER module
   - Extract drug names, dosages, instructions

3. **Deploy API** (Person 5)
   - Create REST endpoint
   - Serve model via FastAPI/Flask

---

## Contact & Support

- Module location: `ScriptCare/src/htr/`
- Training script: `ScriptCare/scripts/train_htr.py`
- Documentation: `ScriptCare/HTR_README.md`
- Examples: `ScriptCare/examples/`
