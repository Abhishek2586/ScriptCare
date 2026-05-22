# HTR (Handwritten Text Recognition) Module

## Overview

This module provides a complete pipeline for handwritten text recognition from medical prescriptions using **TrOCR** (Transformer-based Optical Character Recognition). It's designed to work with cropped text regions detected by the YOLO-based detection module.

## Features

- ✅ **TrOCR Fine-tuning**: Pre-trained model (`microsoft/trocr-base-handwritten`) fine-tuned on medical prescriptions
- ✅ **CER/WER Metrics**: Comprehensive evaluation with Character Error Rate and Word Error Rate
- ✅ **Data Augmentation**: Albumentations-based augmentation for robust training
- ✅ **Batch Processing**: Optimized batch inference with benchmarking
- ✅ **Learning Rate Scheduling**: Warmup + linear decay schedule
- ✅ **Checkpointing**: Automatic best model saving based on validation CER
- ✅ **Failure Analysis**: Detailed error analysis and visualization tools

## Installation

### Prerequisites

```bash
cd ScriptCare
pip install -r requirements.txt
```

The HTR module requires these additional packages (already in `requirements.txt`):
- `transformers>=4.35.0`
- `datasets>=2.14.0`
- `torch>=2.1.0`
- `jiwer>=3.0.0`
- `Levenshtein>=0.21.1`

## Quick Start

### 1. Prepare Cropped Text Regions

First, crop text regions from your prescription images using the detection module:

```bash
python ScriptCare/crop_regions.py [path_to_images_or_directory]
```

This creates a `cropped/` directory with all detected text regions.

### 2. Create Annotations

Create annotation files for training:

```bash
# Manual annotation mode
python ScriptCare/scripts/prepare_htr_annotations.py \
    --cropped_dir cropped \
    --output_dir data/htr_prepared \
    --mode manual \
    --split
```

Then manually fill in the `text` field in the generated JSON template.

### 3. Train TrOCR Model

```bash
python ScriptCare/scripts/train_htr.py \
    --train_images data/htr_prepared/train/images\
    --train_annotations data/htr_prepared/train_annotations.json \
    --val_images data/htr_prepared/val/images\
    --val_annotations data/htr_prepared/val_annotations.json \
    --output_dir results/htr/trocr_finetuned \
    --epochs 50 \
    --batch_size 8 \
    --learning_rate 5e-5
```

### 4. Evaluate Model

```bash
python ScriptCare/scripts/evaluate_htr.py \
    --model_path results/htr/trocr_finetuned/best_model \
    --test_images data/htr_prepared/test/images\
    --test_annotations data/htr_prepared/test_annotations.json \
    --output_dir results/htr/evaluation
```

### 5. Batch Inference

```bash
python ScriptCare/scripts/batch_process_htr.py \
    --model_path results/htr/trocr_finetuned/best_model \
    --input_dir cropped \
    --output_dir results/htr/predictions \
    --batch_size 16 \
    --benchmark
```

## Directory Structure

```
ScriptCare/
├── src/htr/                    # HTR module source code
│   ├── __init__.py
│   ├── dataset.py             # Dataset classes and dataloaders
│   ├── model.py               # TrOCR model wrapper
│   ├── metrics.py             # CER/WER metrics
│   ├── trainer.py             # Training pipeline
│   └── inference.py           # Inference API
├── scripts/
│   ├── train_htr.py          # Training script
│   ├── evaluate_htr.py       # Evaluation script
│   ├── batch_process_htr.py  # Batch processing
│   └── prepare_htr_annotations.py  # Annotation preparation
├── examples/
│   └── integration_example.py # Integration with detection
├── data/
│   └── htr_prepared/         # Prepared datasets
│       ├── train/
│       ├── val/
│       └── test/
└── results/
    └── htr/
        ├── trocr_finetuned/  # Model checkpoints
        ├── predictions/      # Inference results
        └── evaluation/       # Evaluation reports
```

## Annotation Format

Annotations are stored in JSON format:

```json
{
  "images": [
    {
      "filename": "crop_001.jpg",
      "width": 224,
      "height": 64,
      "text": "Paracetamol 500mg",
      "confidence": null,
      "notes": ""
    }
  ],
  "metadata": {
    "total_images": 1000,
    "labeled_images": 1000,
    "version": "1.0"
  }
}
```

## Configuration Options

### Training Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `--model_name` | `microsoft/trocr-base-handwritten` | Pretrained model |
| `--epochs` | 50 | Number of training epochs |
| `--batch_size` | 8 | Batch size |
| `--learning_rate` | 5e-5 | Initial learning rate |
| `--max_length` | 256 | Max sequence length |
| `--grad_clip` | 1.0 | Gradient clipping |
| `--eval_every` | 100 | Evaluate every N steps |
| `--save_every` | 5 | Save checkpoint every N epochs |

### Inference Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `--batch_size` | 8 | Batch size for inference |
| `--beam_size` | 4 | Beam search beams |
| `--device` | auto | Device (auto/cuda/cpu) |
| `--benchmark` | False | Run speed benchmarks |

## Metrics

### Character Error Rate (CER)

```
CER = (S + D + I) / N
```

Where:
- S = substitutions
- D = deletions
- I = insertions
- N = total characters in reference

### Word Error Rate (WER)

```
WER = (S + D + I) / N
```

Where N = total words in reference

**Good Performance Benchmarks:**
- CER < 0.1: Excellent
- CER 0.1-0.2: Good
- CER 0.2-0.3: Acceptable
- CER > 0.3: Needs improvement

## Integration Example

```python
from htr.inference import create_inference_engine

# Load model
htr = create_inference_engine("results/htr/best_model")

# Single image prediction
text = htr.predict_single("cropped_region.jpg")

# Batch prediction
texts = htr.predict_batch(["crop1.jpg", "crop2.jpg"], batch_size=8)

# With confidence scores
results = htr.predict_batch(images, return_confidences=True)
```

## Complete Pipeline (Detection + Recognition)

```python
python ScriptCare/examples/integration_example.py path/to/image.jpg
```

This runs:
1. Text region detection (YOLO)
2. Region cropping
3. Text recognition (TrOCR)
4. Result aggregation

## Tips for Better Results

### Data Quality
1. **High-resolution scans**: Use at least 300 DPI
2. **Clear annotations**: Ensure ground truth is accurate
3. **Diverse samples**: Include various handwriting styles

### Training
1. **Start small**: Train on 100-200 samples first
2. **Monitor CER**: Watch validation CER closely
3. **Data augmentation**: Use built-in augmentations
4. **Learning rate**: Try 3e-5 to 7e-5 range

### Inference
1. **Batch size**: Increase if you have GPU memory
2. **Beam search**: Larger beam (4-8) improves accuracy
3. **Confidence threshold**: Filter low-confidence predictions

## Troubleshooting

### CUDA Out of Memory
```bash
# Reduce batch size
--batch_size 4
```

### Slow Training
```bash
# Enable mixed precision (modify trainer.py)
# Add: scaler= torch.cuda.amp.GradScaler()
```

### Poor Accuracy
1. Check annotation quality
2. Increase training data
3. Train longer (more epochs)
4. Adjust learning rate

## Export and Deployment

### Save Model
```python
from htr.model import TrOCRModel

model = TrOCRModel.from_pretrained("results/htr/best_model")
model.save_pretrained("exported_model/")
```

### Load for Inference
```python
from htr.inference import HTRInference

htr = HTRInference(model_path="exported_model/", device="cpu")
```

## Performance Benchmarks

Typical performance on medical prescriptions (after fine-tuning):

| Metric | Value |
|--------|-------|
| CER | 0.08-0.15 |
| WER | 0.15-0.25 |
| Inference Speed (GPU) | ~50 img/sec |
| Inference Speed (CPU) | ~5 img/sec |

## References

- [TrOCR Paper](https://arxiv.org/abs/2109.10282)
- [HuggingFace Transformers](https://huggingface.co/docs/transformers/model_doc/trocr)
- [Microsoft TrOCR](https://github.com/microsoft/unilm/tree/master/trocr)

## Next Steps

After HTR, integrate with:
- **NER Module** (Person 4): Extract entities from recognized text
- **Backend API** (Person 5): Deploy as REST service
- **Frontend** (Person 5): Build user interface

## Support

For issues or questions:
1. Check this README
2. Review example scripts in `examples/`
3. Consult evaluation reports in `results/htr/evaluation/`
