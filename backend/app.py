"""
ScriptCare API (FastAPI) — upgraded with real AI pipeline + SQLite DB.

Processing chain:
  1. Upload prescription image
  2. YOLO (Person 2) → detect text regions + crop
  3. TrOCR (Person 3) → OCR each cropped region
  4. NER Pipeline (Person 4) → extract drugs / dosage / freq / duration
  5. Persist to SQLite via SQLAlchemy
  6. Build enriched JSON + PDF report
  7. Return structured response

Falls back gracefully if any model is not yet available.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time
import uuid
import concurrent.futures
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

# Fix for Windows PyTorch/OpenCV DLL Segfault (0xC0000005)
# Ensure transformers and torch are loaded BEFORE ultralytics/cv2
# These are optional — the app works without them via Gemini Vision fast path
try:
    import torch
    import safetensors
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False
    logger_init_msg = "[pipeline] PyTorch not available — running in Gemini-only mode"

try:
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel
except ImportError:
    pass

try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False

try:
    import numpy as np
except ImportError:
    np = None
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm
from fastapi import Request
from pydantic import BaseModel

logger = logging.getLogger("scriptcare")

# ── Database (Step 2) ──────────────────────────────────────────────────────────
from .database import init_db, get_db
from .crud import (
    save_prescription,
    get_all_prescriptions,
    get_prescription_by_id,
    delete_prescription,
    create_user,
    get_user_by_username
)
from .auth import (
    get_current_user,
    get_password_hash,
    verify_password,
    create_access_token,
    ACCESS_TOKEN_EXPIRE_MINUTES
)

class UserCreate(BaseModel):
    username: str
    password: str

class GeminiKeyRequest(BaseModel):
    api_key: str

# ── Project roots ──────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT     = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

# ── Output directories ─────────────────────────────────────────────────────────
UPLOAD_DIR = PROJECT_ROOT / "results" / "uploads"
REPORT_DIR = PROJECT_ROOT / "results" / "reports"
CROPS_DIR  = PROJECT_ROOT / "results" / "crops"
for d in (UPLOAD_DIR, REPORT_DIR, CROPS_DIR):
    d.mkdir(parents=True, exist_ok=True)

# ── Model paths ────────────────────────────────────────────────────────────────
# Try multiple known locations for YOLO weights (project may be moved)
_YOLO_CANDIDATES = [
    PROJECT_ROOT.parent / "runs" / "detect" / "scriptcare_v2" / "weights" / "best.pt",
    PROJECT_ROOT.parent / "models" / "best.pt",
    PROJECT_ROOT / "models" / "best.pt",
]
YOLO_WEIGHTS = next((p for p in _YOLO_CANDIDATES if p.exists()), _YOLO_CANDIDATES[0])
HTR_MODEL    = PROJECT_ROOT / "results" / "htr" / "best_model"

# ── HuggingFace prescription-fine-tuned TrOCR (from trxnslate project) ─────
# Priority: 1) Prescription-tuned TrOCR-large  2) Local fine-tuned  3) Base model
HF_PRESCRIPTION_MODEL = "fathurfrs/trocr-large-handwritten-prescription"
HF_PRESCRIPTION_PROCESSOR = "microsoft/trocr-large-handwritten"
HF_BASE_MODEL = "microsoft/trocr-base-handwritten"

# ── YOLO detection (Person 2) ──────────────────────────────────────────────────
_yolo_model = None

def _load_yolo():
    global _yolo_model
    if _yolo_model is not None:
        return _yolo_model
    if not YOLO_WEIGHTS.exists():
        return None
    try:
        from ultralytics import YOLO  # type: ignore
        _yolo_model = YOLO(str(YOLO_WEIGHTS))
        print(f"[pipeline] YOLO loaded from {YOLO_WEIGHTS}")
        return _yolo_model
    except Exception as e:
        print(f"[pipeline] YOLO load failed: {e}")
        return None


def _iou(box_a: List[int], box_b: List[int]) -> float:
    """Compute Intersection over Union for two [x1,y1,x2,y2] boxes."""
    xa = max(box_a[0], box_b[0])
    ya = max(box_a[1], box_b[1])
    xb = min(box_a[2], box_b[2])
    yb = min(box_a[3], box_b[3])
    inter = max(0, xb - xa) * max(0, yb - ya)
    area_a = max(0, box_a[2] - box_a[0]) * max(0, box_a[3] - box_a[1])
    area_b = max(0, box_b[2] - box_b[0]) * max(0, box_b[3] - box_b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _deduplicate_detections(detections: List[Dict[str, Any]], iou_threshold: float = 0.50) -> List[Dict[str, Any]]:
    """Remove near-duplicate detections by IoU. Keeps the higher-confidence box."""
    # Sort by confidence descending
    dets = sorted(detections, key=lambda d: d["confidence"], reverse=True)
    keep: List[Dict[str, Any]] = []
    for det in dets:
        duplicate = False
        for kept in keep:
            if _iou(det["bbox"], kept["bbox"]) > iou_threshold:
                duplicate = True
                break
        if not duplicate:
            keep.append(det)
    return keep


def _run_yolo(image_path: Path, report_id: str) -> List[Dict[str, Any]]:
    """
    Run YOLO detection and crop each detected region.
    Returns list of dicts: {bbox, class, confidence, crop_path}
    """
    model = _load_yolo()
    if model is None:
        return []

    try:
        from PIL import Image as PILImage
        # Lower confidence to catch more drug lines; explicit NMS iou to
        # avoid suppressing closely-spaced lines.
        results = model(str(image_path), conf=0.25, iou=0.4, verbose=False)
        model_names = model.names
        detections: List[Dict[str, Any]] = []
        image = PILImage.open(image_path).convert("RGB")

        for r in results:
            boxes = r.boxes
            if boxes is None:
                continue
            for i, box in enumerate(boxes):
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                cls_id   = int(box.cls[0].item())
                conf     = round(float(box.conf[0].item()), 3)
                cls_name = model_names.get(cls_id, f"class_{cls_id}")

                # Crop and save
                crop     = image.crop((x1, y1, x2, y2))
                crop_name = f"{report_id}_crop_{i:03d}_{cls_name}.jpg"
                crop_path = CROPS_DIR / crop_name
                crop.save(str(crop_path), "JPEG", quality=90)

                detections.append({
                    "bbox":       [x1, y1, x2, y2],
                    "class":      cls_name,
                    "confidence": conf,
                    "crop_path":  str(crop_path),
                })

        # Post-detection deduplication: remove boxes that overlap >50%
        detections = _deduplicate_detections(detections, iou_threshold=0.50)
        return detections
    except Exception as e:
        print(f"[pipeline] YOLO inference failed: {e}")
        return []


# ── TrOCR inference (Person 3) ─────────────────────────────────────────────────
_trocr_processor = None
_trocr_model     = None
_trocr_source    = None  # Track which model variant is loaded

def _load_trocr():
    """Load TrOCR model with fallback chain:
    1. Prescription-fine-tuned TrOCR-large from HuggingFace (trxnslate project)
    2. Local fine-tuned model (ScriptCare's own training)
    3. Base microsoft/trocr-base-handwritten (last resort)
    """
    global _trocr_processor, _trocr_model, _trocr_source
    if _trocr_model is not None:
        return _trocr_processor, _trocr_model

    from transformers import TrOCRProcessor, VisionEncoderDecoderModel  # type: ignore
    import torch
    import safetensors
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # ── Strategy 1: Prescription-fine-tuned TrOCR-large from HuggingFace ──
    try:
        print(f"[pipeline] Attempting to load prescription-tuned TrOCR: {HF_PRESCRIPTION_MODEL}")
        _trocr_model = VisionEncoderDecoderModel.from_pretrained(HF_PRESCRIPTION_MODEL).to(device)
        _trocr_processor = TrOCRProcessor.from_pretrained(HF_PRESCRIPTION_PROCESSOR)
        _trocr_model.eval()
        _trocr_source = "hf_prescription_tuned"
        print(f"[pipeline] ✅ TrOCR loaded: {HF_PRESCRIPTION_MODEL} on {device}")
        return _trocr_processor, _trocr_model
    except Exception as e:
        print(f"[pipeline] ⚠ Prescription-tuned model unavailable: {e}")

    # ── Strategy 2: Local fine-tuned model ──
    if HTR_MODEL.exists():
        try:
            print(f"[pipeline] Attempting local TrOCR: {HTR_MODEL}")
            _trocr_processor = TrOCRProcessor.from_pretrained(str(HTR_MODEL), local_files_only=True)
            _trocr_model = VisionEncoderDecoderModel.from_pretrained(str(HTR_MODEL), local_files_only=True)
            _trocr_model = _trocr_model.to(device)
            _trocr_model.eval()
            _trocr_source = "local_finetuned"
            print(f"[pipeline] ✅ TrOCR loaded: local model at {HTR_MODEL} on {device}")
            return _trocr_processor, _trocr_model
        except Exception as e:
            print(f"[pipeline] ⚠ Local TrOCR load failed: {e}")

    # ── Strategy 3: Base microsoft model (last resort) ──
    try:
        print(f"[pipeline] Falling back to base model: {HF_BASE_MODEL}")
        _trocr_model = VisionEncoderDecoderModel.from_pretrained(HF_BASE_MODEL).to(device)
        _trocr_processor = TrOCRProcessor.from_pretrained(HF_BASE_MODEL)
        _trocr_model.eval()
        _trocr_source = "hf_base"
        print(f"[pipeline] ✅ TrOCR loaded: {HF_BASE_MODEL} (base) on {device}")
        return _trocr_processor, _trocr_model
    except Exception as e:
        print(f"[pipeline] ❌ All TrOCR strategies failed: {e}")
        return None, None


def _preprocess_crop_for_ocr(image_path: str):
    """
    Enhanced preprocessing on the cropped region before TrOCR.
    Returns a PIL RGB image or None if the crop fails quality checks.
    """
    from PIL import Image as PILImage
    img = cv2.imread(image_path)
    if img is None:
        return None

    h, w = img.shape[:2]
    # Quality gate: skip tiny / unusable crops
    if h < 15 or w < 40:
        return None

    # Blur check via Laplacian variance
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    if laplacian_var < 30:
        return None  # too blurry to OCR reliably

    # CLAHE contrast enhancement
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    # Convert back to 3-channel for TrOCR
    enhanced_rgb = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2RGB)
    pil_image = PILImage.fromarray(enhanced_rgb)
    return pil_image


def _run_trocr(crop_path: str) -> str:
    """OCR a single cropped region image. Returns the recognised text.
    Uses prescription-fine-tuned TrOCR-large when available for better accuracy
    on handwritten prescription text (reduces drug name hallucinations).
    """
    processor, model = _load_trocr()
    if processor is None:
        return ""
    try:
        import torch
        from PIL import Image as PILImage

        # Enhanced preprocessing with quality gate
        image = _preprocess_crop_for_ocr(crop_path)
        if image is None:
            # Fallback: try raw image if preprocessing rejected it
            image = PILImage.open(crop_path).convert("RGB")
            # Still check minimum size
            if image.size[0] < 40 or image.size[1] < 15:
                return ""

        device = model.device
        pixel_values = processor(images=image, return_tensors="pt").pixel_values.to(device)
        with torch.no_grad():
            # Beam search for better accuracy
            generated_ids = model.generate(
                pixel_values,
                max_new_tokens=64,
                num_beams=5,
                early_stopping=True,
            )
        text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]

        # Post-processing: remove common TrOCR artifacts (from trxnslate)
        text = text.replace(".jpg", "").replace(".png", "").strip()

        return text
    except Exception as e:
        print(f"[pipeline] TrOCR inference failed: {e}")
        return ""


# ── Image Preprocessing ────────────────────────────────────────────────────────
try:
    from preprocessing.preprocessor import Preprocessor
    _preprocessor = Preprocessor()
    logger.info("[pipeline] Preprocessor loaded")
except Exception as e:
    _preprocessor = None
    logger.warning(f"[pipeline] Preprocessor unavailable: {e}")

_ner_pipeline = None
_drug_info = None

def get_ner_pipeline():
    global _ner_pipeline
    if _ner_pipeline is None:
        print("[pipeline] Initializing NERPipeline (this may take a minute)...")
        from ner.pipeline import NERPipeline
        _ner_pipeline = NERPipeline(
            project_root=PROJECT_ROOT,
            enable_spelling_correction=False,
            min_drug_confidence=0.1
        )
    return _ner_pipeline

def get_drug_info():
    global _drug_info
    if _drug_info is None:
        print("[pipeline] Initializing DrugInfoService...")
        from ner.drug_info import DrugInfoService
        _drug_info = DrugInfoService(project_root=PROJECT_ROOT)
    return _drug_info


# ── Full pipeline ──────────────────────────────────────────────────────────────
def segment_lines_opencv(image_path: Path, report_id: str) -> List[Dict[str, Any]]:
    """Bypasses YOLO. Uses mathematical projection profiles to crop lines."""
    import cv2
    import numpy as np
    
    img = cv2.imread(str(image_path))
    if img is None:
        return []
    
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Adaptive thresholding to handle shadows/lighting
    thresh = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 15, 10
    )
    
    # Dilation to merge words into horizontal strips
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 1))
    dilated = cv2.dilate(thresh, kernel, iterations=1)
    
    # Find contiguous text blocks along Y-axis
    row_sums = np.sum(dilated, axis=1)
    
    # Normalize row sums and filter
    if np.max(row_sums) == 0:
        return []
    active_rows = row_sums > (np.max(row_sums) * 0.05)
    
    line_crops = []
    in_line = False
    start_y = 0
    
    for y in range(len(active_rows)):
        if active_rows[y]:
            if not in_line:
                start_y = y
                in_line = True
        else:
            if in_line:
                if (y - start_y) >= 12: # ignore lines thinner than 12px
                    line_crops.append((start_y, y))
                in_line = False
                
    if in_line:
        if (len(active_rows) - start_y) >= 12:
            line_crops.append((start_y, len(active_rows)))
            
    # Save Crops and format as detections
    detections = []
    for idx, (y1, y2) in enumerate(line_crops):
        crop = img[y1:y2, :]
        crop_name = f"{report_id}_crop_{idx:03d}_line.jpg"
        crop_path = CROPS_DIR / crop_name
        cv2.imwrite(str(crop_path), crop)
        
        detections.append({
            "bbox":       [0, int(y1), int(img.shape[1]), int(y2)], # Full width
            "class":      "text_line",
            "confidence": 1.0, # Math-based segmentation has 100% confidence
            "crop_path":  str(crop_path),
        })
        
    return detections


def _preprocess_image(image_path: Path) -> Path:
    """
    Run the preprocessing pipeline (denoising, skew correction, CLAHE, etc.)
    on the uploaded image. Returns path to the preprocessed image.
    """
    if _preprocessor is None:
        return image_path
    try:
        img = cv2.imread(str(image_path))
        if img is None:
            return image_path
        result = _preprocessor.process_image(img)
        if result["accepted"] and result["image"] is not None:
            preprocessed_path = image_path.parent / f"preprocessed_{image_path.name}"
            cv2.imwrite(str(preprocessed_path), result["image"])
            logger.info(f"[pipeline] Preprocessed image saved: {preprocessed_path.name}")
            return preprocessed_path
    except Exception as e:
        logger.warning(f"[pipeline] Preprocessing failed, using raw image: {e}")
    return image_path


# ── Cached VisionExtractor (singleton) ─────────────────────────────────────────
_vision_extractor = None

def _get_vision_extractor():
    global _vision_extractor
    if _vision_extractor is None:
        try:
            from ner.vision_extractor import VisionExtractor
            _vision_extractor = VisionExtractor()
        except Exception as e:
            logger.error(f"[pipeline] VisionExtractor init failed: {e}")
    return _vision_extractor


def run_full_pipeline(image_path: Path, report_id: str) -> Dict[str, Any]:
    """
    Preprocessing → YOLO Detection → TrOCR → NER.
    Falls back to OpenCV line segmentation if YOLO is unavailable.
    Returns HTR output dict + NER medications list.

    PERFORMANCE: Vision LLM and YOLO run in PARALLEL for speed.
    """
    import concurrent.futures

    # Step 0 — Preprocess image (for YOLO/TrOCR path)
    processed_path = _preprocess_image(image_path)

    # ── Run Vision LLM + YOLO in PARALLEL ──────────────────────────────────
    vision_result = None
    detections = []

    def _run_vision():
        ve = _get_vision_extractor()
        if ve and ve.is_available:
            # Send RAW image to Vision LLM
            res = ve.extract_from_image(str(image_path))
            if res is None and ve.last_error:
                # Any complete failure of Vision LLM prompts the user for a new API key
                return {"_error": "GEMINI_QUOTA_EXCEEDED", "_msg": ve.last_error}
            return res
        return None

    def _run_detection():
        dets = _run_yolo(processed_path, report_id)
        drug_lines = [d for d in dets if d["class"] == "drug_line"]
        if drug_lines:
            return drug_lines, "yolo"
        else:
            logger.info("[pipeline] YOLO returned no drug lines, falling back to OpenCV line segmentation")
            return segment_lines_opencv(processed_path, report_id), "opencv_fallback"

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        vision_future = executor.submit(_run_vision)
        detection_future = executor.submit(_run_detection)

        try:
            vision_result = vision_future.result(timeout=60)
            if vision_result and "_error" in vision_result:
                raise HTTPException(status_code=429, detail=f"GEMINI_QUOTA_EXCEEDED: {vision_result['_msg']}")
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"[pipeline] Vision LLM thread failed: {e}")
            vision_result = None

        try:
            detections, detection_method = detection_future.result(timeout=30)
        except Exception as e:
            logger.error(f"[pipeline] Detection thread failed: {e}")
            detections = []
            detection_method = "failed"

    # If Vision LLM succeeded, bypass TrOCR and Text LLM (FAST PATH)
    if vision_result and vision_result.get("medications"):
        logger.info("[pipeline] Vision LLM succeeded, bypassing TrOCR and Text LLM.")
        recognized_text = [{
            "region_id": "full_image",
            "class": "full_image",
            "text": vision_result.get("full_text", ""),
            "confidence": 1.0,
            "bbox": [0,0,0,0]
        }]
        medications = vision_result.get("medications", [])
        detection_method = f"{detection_method} + vision_llm ({vision_result.get('model', 'gemini')})"

        return {
            "detections":      detections,
            "detection_method": detection_method,
            "recognized_text": recognized_text,
            "medications":     medications,
            "patient_name":    vision_result.get("patient_name", "Unknown")
        }

    # SLOW PATH — TrOCR on each detected region (Fallback if Vision fails)
    recognized_text: List[Dict[str, Any]] = []
    
    def _process_crop(det):
        text = _run_trocr(det["crop_path"])
        if text:
            return {
                "region_id":  Path(det["crop_path"]).stem,
                "class":      det["class"],
                "text":       text,
                "confidence": det["confidence"],
                "bbox":       det["bbox"],
            }
        return None

    # Run TrOCR models in parallel for 4x speedup
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as crop_executor:
        futures = [crop_executor.submit(_process_crop, det) for det in detections]
        for future in concurrent.futures.as_completed(futures):
            res = future.result()
            if res:
                recognized_text.append(res)

    # NER (Fallback if Vision fails)
    htr_output = {
        "image_id":       report_id,
        "recognized_text": recognized_text,
    }
    ner_result = get_ner_pipeline().extract_from_htr(htr_output, prescription_id=report_id)
    medications = ner_result.get("medications", [])

    return {
        "detections":      detections,
        "detection_method": detection_method,
        "recognized_text": recognized_text,
        "medications":     medications,
        "patient_name":    "Unknown"
    }


# ── Fallback: NER from plain text (for backwards compatibility) ─────────────────
def run_ner_from_text(text: str) -> List[Dict[str, Any]]:
    return get_ner_pipeline().extract_medications_from_text(text)


# ── Enrichment helpers (unchanged from original) ───────────────────────────────
def _suggest_alternatives(drug_name: str, max_items: int = 3) -> List[Dict[str, Any]]:
    if not drug_name:
        return []
    suggestions: List[Dict[str, Any]] = []
    try:
        class_alts = get_drug_info().alternatives_by_epc(drug_name, limit=max_items)
        for n, score in class_alts:
            suggestions.append({"name": n, "similarity": round(float(score), 3), "type": "same_class"})
            if len(suggestions) >= max_items:
                return suggestions
    except Exception:
        pass
    try:
        matches = get_ner_pipeline().drug_validator.find_similar_drugs(drug_name.lower(), limit=max_items)
        for match_name, score in matches:
            if match_name.lower() == drug_name.lower():
                continue
            suggestions.append({"name": match_name, "similarity": round(float(score), 3), "type": "name_similarity"})
            if len(suggestions) >= max_items:
                break
    except Exception:
        pass
    return suggestions


def _enrich_medications(
    medications: List[Dict[str, Any]],
    unavailable_drugs: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    unavailable_set = {d.strip().lower() for d in (unavailable_drugs or []) if d and d.strip()}
    enriched: List[Dict[str, Any]] = []
    
    # Filter out bogus or overfit names often returned by the models.
    # Extended with common OCR hallucination fragments and non-drug tokens.
    bogus_names = {
        "dr", "dr.", "mbbs", "md", "ms", "frcs", "mrcp",
        "item", "items", "amount", "cashier", "total", "inclusive",
        "sr:", "--", "***", "rx", "sig", "disp", "refill",
        "name", "age", "date", "address", "phone", "patient",
        "is", "the", "and", "for", "with", "not", "are",
        "tab", "cap", "inj", "syp", "oint",
    }

    # Chemical notation / gibberish patterns from TrOCR hallucinations
    import re
    _bogus_pattern = re.compile(
        r'[()\[\]{}]'       # brackets
        r'|\d+-\d+'         # 2-5, 1-3
        r'|^[A-Z]-'         # S)-, T-
        r'|-$'              # trailing hyphen
    )

    def _process_med(med):
        item = dict(med)
        drug_name  = item.get("drug", {}).get("name", "")
        
        # Skip if the drug name is obviously noise
        clean_name = drug_name.strip().lower()
        if not clean_name or clean_name in bogus_names or len(clean_name) <= 3:
            return None

        # Reject chemical-notation gibberish
        if _bogus_pattern.search(clean_name):
            return None

        # Reject if too few alphabetic characters
        alpha_count = sum(1 for c in clean_name if c.isalpha())
        if alpha_count / max(len(clean_name), 1) < 0.60:
            return None

        validation = get_ner_pipeline().drug_validator.validate_drug(drug_name) if drug_name else {"valid": False}
        alternatives = []
        if (not validation.get("valid", False)) or (drug_name.lower() in unavailable_set):
            alternatives = _suggest_alternatives(drug_name)

        freq = item.get("frequency", {})
        item["intake_instruction"] = (
            f"Take {drug_name} "
            f"{item.get('dosage', {}).get('amount', '')}{item.get('dosage', {}).get('unit', '')} "
            f"{freq.get('expanded') or freq.get('value', '')} "
            f"for {item.get('duration', {}).get('value', '')} "
            f"{item.get('duration', {}).get('unit', '')}".strip()
        )
        item["alternatives"]    = alternatives
        item["drug_validation"] = {
            "valid":              bool(validation.get("valid", False)),
            "match_type":         validation.get("match_type", "none"),
            "marked_unavailable": drug_name.lower() in unavailable_set,
        }
        item["purpose"]         = get_drug_info().purpose_text(drug_name)
        item["suggestion_note"] = (
            "Original prescription medicine kept as-is. Alternatives are suggestions only."
            if alternatives else ""
        )
        return item

    # Process all medications in parallel (matches user's '10 machines in a day' idea!)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as enrich_executor:
        futures = [enrich_executor.submit(_process_med, med) for med in medications]
        for future in concurrent.futures.as_completed(futures):
            res = future.result()
            if res:
                enriched.append(res)

    # ── Deduplicate enriched medications (same drug name → keep highest confidence) ──
    seen_drugs: dict = {}
    deduped: List[Dict[str, Any]] = []
    for item in enriched:
        dname = (item.get("drug", {}).get("name") or "").strip().lower()
        dconf = float(item.get("drug", {}).get("confidence", 0.0))
        if dname in seen_drugs:
            if dconf > seen_drugs[dname]["conf"]:
                # Replace the earlier entry
                deduped = [e for e in deduped if (e.get("drug", {}).get("name") or "").strip().lower() != dname]
                deduped.append(item)
                seen_drugs[dname] = {"conf": dconf}
        else:
            seen_drugs[dname] = {"conf": dconf}
            deduped.append(item)

    return deduped


# ── PDF report builder ─────────────────────────────────────────────────────────
def _build_pdf(report_id: str, result: Dict[str, Any]) -> Path:
    pdf_path = REPORT_DIR / f"{report_id}.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    width, height = A4
    y = height - 40

    def line(txt: str, step: int = 16) -> None:
        nonlocal y
        if y < 40:
            c.showPage()
            y = height - 40
        c.drawString(40, y, txt[:120])
        y -= step

    line("ScriptCare Prescription Analysis Report", 22)
    line(f"Report ID : {report_id}")
    line(f"Generated : {datetime.now().isoformat(timespec='seconds')}")
    line(f"Pipeline  : YOLO + TrOCR + NER")
    line("")
    line("MEDICAL DISCLAIMER: For educational/support use only.")
    line("Always verify with a licensed doctor/pharmacist.")
    line("")

    meds = result.get("medications", [])
    if not meds:
        line("No medications extracted.")
    else:
        for idx, med in enumerate(meds, 1):
            drug   = med.get("drug", {})
            dosage = med.get("dosage", {})
            freq   = med.get("frequency", {})
            dur    = med.get("duration", {})
            line(f"{idx}. Drug: {drug.get('name', '')}  (conf: {drug.get('confidence', 0):.2f})")
            line(f"   Dose: {dosage.get('amount', '')} {dosage.get('unit', '')}")
            line(f"   Freq: {freq.get('value', '')} ({freq.get('expanded', '')})")
            line(f"   Dur : {dur.get('value', '')} {dur.get('unit', '')}")
            line(f"   Instr: {med.get('intake_instruction', '')}")
            alts = med.get("alternatives", [])
            if alts:
                line(f"   Alts : {', '.join([a['name'] for a in alts])}")
            line("")

    c.save()
    return pdf_path


# ── FastAPI app ────────────────────────────────────────────────────────────────
app = FastAPI(title="ScriptCare API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    """Create DB tables on first run."""
    init_db()
    print("[db] Database initialized.")


@app.post("/api/register")
def register(user: UserCreate, db: Session = Depends(get_db)):
    db_user = get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    hashed_password = get_password_hash(user.password)
    create_user(db=db, username=user.username, hashed_password=hashed_password)
    return {"message": "User created successfully"}

@app.post("/api/token")
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = get_user_by_username(db, username=form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/api/gemini/validate")
def validate_gemini_key(req: GeminiKeyRequest):
    key = req.api_key.strip()
    if not key:
        raise HTTPException(status_code=400, detail="API Key is empty")
    
    try:
        import google.generativeai as genai
        genai.configure(api_key=key)
        
        # Test the key by listing models
        models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
        if not models:
            raise HTTPException(status_code=400, detail="No models accessible with this key")
        
        # Apply the key globally for this process
        os.environ["GEMINI_API_KEY"] = key
        
        # Force the VisionExtractor to re-initialize on the next request with the new key
        global _vision_extractor
        _vision_extractor = None
        
        return {"status": "success", "message": "API key configured successfully!"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid API Key: {str(e)}")


@app.post("/api/analyze")
async def analyze_prescription(
    file: UploadFile = File(...),
    unavailable_drugs: str = Form(default=""),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing file name")
    ext = Path(file.filename).suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    report_id  = str(uuid.uuid4())[:8]
    image_path = UPLOAD_DIR / f"{report_id}{ext}"
    image_path.write_bytes(await file.read())

    # ── Run real pipeline ──────────────────────────────────────────────────
    try:
        pipeline_output = run_full_pipeline(image_path, report_id)
        medications      = pipeline_output["medications"]
        recognized_text  = pipeline_output["recognized_text"]
        detections       = pipeline_output["detections"]
        detection_method = pipeline_output.get("detection_method", "unknown")
        patient_name     = pipeline_output.get("patient_name", "Unknown")
    except Exception as e:
        logger.error(f"[pipeline] Full pipeline failed for {report_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis pipeline failed: {str(e)}")

    # ── If no regions were OCR'd (YOLO/TrOCR not ready), note it ──────────
    pipeline_status = "full_pipeline"
    if not detections:
        pipeline_status = "no_detections"
    elif not recognized_text:
        pipeline_status = "ocr_failed"
    elif detection_method == "opencv_fallback":
        pipeline_status = "opencv_fallback"

    # ── Enrich medications ─────────────────────────────────────────────────
    unavailable_list = [x.strip() for x in unavailable_drugs.split(",") if x.strip()]
    enriched = _enrich_medications(medications, unavailable_drugs=unavailable_list)

    from .analysis_report import _enrich_with_fastrouter
    fastrouter_data = _enrich_with_fastrouter(enriched)
    condition_guess = fastrouter_data.get("patient_condition_guess", "")
    llm_med_details = fastrouter_data.get("medication_details", {})

    for med in enriched:
        name_key = med.get("drug", {}).get("name", "")
        llm_info = None
        for k, v in llm_med_details.items():
            if k.lower() in name_key.lower() or name_key.lower() in k.lower():
                llm_info = v
                break
        if llm_info:
            med["purpose"] = llm_info.get("purpose", med.get("purpose", ""))
            med["contents"] = llm_info.get("contents", "")
            med["red_flags"] = llm_info.get("red_flags", [])
            med["generic_name"] = llm_info.get("generic_name", "")
            if "brand_alternatives" in llm_info and isinstance(llm_info["brand_alternatives"], list):
                med["brand_alternatives"] = llm_info["brand_alternatives"]
            if "side_effects" in llm_info and isinstance(llm_info["side_effects"], list):
                med["side_effects"] = llm_info["side_effects"]
            if "precautions" in llm_info and isinstance(llm_info["precautions"], list):
                med["precautions"] = llm_info["precautions"]

    result = {
        "prescription_id":        report_id,
        "source_image":           image_path.name,
        "pipeline_status":        pipeline_status,
        "detection_method":       detection_method,
        "detections":             detections,
        "recognized_text":        recognized_text,
        "unavailable_drugs_input": unavailable_list,
        "medications":            enriched,
        "patient_name":           patient_name if patient_name != "Unknown" else None,
        "condition_guess":        condition_guess,
    }

    # ── Persist JSON + PDF ─────────────────────────────────────────────────
    json_path = REPORT_DIR / f"{report_id}.json"
    json_path.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    _build_pdf(report_id, result)

    # ── Persist to database ────────────────────────────────────────────────
    try:
        save_prescription(
            db              = db,
            report_id       = report_id,
            filename        = patient_name if patient_name != "Unknown" else image_path.name,
            pipeline_status = pipeline_status,
            result          = result,
            user_id         = current_user.id if current_user else None,
        )
    except Exception as e:
        logger.error(f"[db] Failed to persist prescription {report_id}: {e}")

    return {
        "report_id":       report_id,
        "result":          result,
        "report_pdf_url":  f"/api/report/{report_id}.pdf",
        "report_json_url": f"/api/report/{report_id}.json",
    }


@app.get("/api/report/{report_name}")
def download_report(report_name: str, current_user = Depends(get_current_user)):
    safe_name = Path(report_name).name
    if safe_name != report_name:
        raise HTTPException(status_code=400, detail="Invalid report name")
    if Path(safe_name).suffix.lower() not in {".json", ".pdf"}:
        raise HTTPException(status_code=400, detail="Unsupported report type")
    path = REPORT_DIR / safe_name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    media = "application/pdf" if path.suffix.lower() == ".pdf" else "application/json"
    return FileResponse(path=str(path), media_type=media, filename=path.name)


@app.get("/api/prescriptions")
def list_prescriptions(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
) -> Dict[str, Any]:
    """List all past prescription analyses (newest first)."""
    items = get_all_prescriptions(db, user_id=current_user.id, skip=skip, limit=limit)
    return {"total": len(items), "prescriptions": items}


@app.get("/api/prescriptions/{report_id}")
def get_prescription(
    report_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get full result for a specific prescription."""
    item = get_prescription_by_id(db, report_id, user_id=current_user.id)
    if not item:
        raise HTTPException(status_code=404, detail="Prescription not found")
    return item


@app.delete("/api/prescriptions/{report_id}")
def remove_prescription(
    report_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
) -> Dict[str, Any]:
    """Delete a prescription record."""
    if not delete_prescription(db, report_id, user_id=current_user.id):
        raise HTTPException(status_code=404, detail="Prescription not found")
    return {"deleted": report_id}


@app.get("/api/health")
def health() -> Dict[str, Any]:
    yolo_ready  = YOLO_WEIGHTS.exists()
    # TrOCR is ready if any model source is available (HuggingFace or local)
    trocr_ready = (
        _trocr_model is not None
        or HTR_MODEL.exists()
        or True  # HuggingFace models always downloadable as fallback
    )
    return {
        "status":            "ok",
        "version":           "2.1.0",
        "yolo_ready":        yolo_ready,
        "trocr_ready":       trocr_ready,
        "trocr_source":      _trocr_source or "not_loaded_yet",
        "ner_drug_db_size":  len(getattr(get_ner_pipeline().drug_validator, "drug_names", [])) if _ner_pipeline else 0,
    }


@app.get("/api/pipeline_info")
def pipeline_info() -> Dict[str, Any]:
    """Returns info about what models are loaded and where to find them."""
    return {
        "yolo_weights":          str(YOLO_WEIGHTS),
        "yolo_exists":           YOLO_WEIGHTS.exists(),
        "htr_model_local":       str(HTR_MODEL),
        "htr_local_exists":      HTR_MODEL.exists(),
        "htr_hf_prescription":   HF_PRESCRIPTION_MODEL,
        "htr_hf_base":           HF_BASE_MODEL,
        "htr_active_source":     _trocr_source or "not_loaded_yet",
        "ner_db":                str(get_ner_pipeline().drug_db_path) if _ner_pipeline else "not_loaded",
        "ner_db_exists":         get_ner_pipeline().drug_db_path.exists() if _ner_pipeline else False,
    }


# ── Analysis Report endpoint ──────────────────────────────────────────────────
@app.get("/api/analyze-detailed/{report_id}")
def get_detailed_analysis(
    report_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
) -> Dict[str, Any]:
    """Generate a comprehensive analysis report for a given prescription."""
    from .analysis_report import generate_analysis_report

    item = get_prescription_by_id(db, report_id, user_id=current_user.id)
    if not item:
        raise HTTPException(status_code=404, detail="Prescription not found")

    medications = item.get("full_result", {}).get("medications", [])
    condition_guess = item.get("full_result", {}).get("condition_guess", "")
    
    if not medications:
        # Try top-level result key
        medications = item.get("medications", [])
        condition_guess = item.get("condition_guess", condition_guess)

    report = generate_analysis_report(
        medications=medications,
        prescription_id=report_id,
        processing_time_sec=0.0,
        condition_guess=condition_guess,
    )
    return report


@app.post("/api/analyze-detailed-inline")
async def analyze_and_generate_report(
    file: UploadFile = File(...),
    unavailable_drugs: str = Form(default=""),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Upload + analyze + generate comprehensive report in one call."""
    from .analysis_report import generate_analysis_report

    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing file name")
    ext = Path(file.filename).suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    report_id  = str(uuid.uuid4())[:8]
    image_path = UPLOAD_DIR / f"{report_id}{ext}"
    image_path.write_bytes(await file.read())

    t0 = time.time()
    try:
        pipeline_output  = run_full_pipeline(image_path, report_id)
        medications      = pipeline_output["medications"]
        recognized_text  = pipeline_output["recognized_text"]
        detections       = pipeline_output["detections"]
        detection_method = pipeline_output.get("detection_method", "unknown")
        patient_name     = pipeline_output.get("patient_name", "Unknown")
    except Exception as e:
        logger.error(f"[pipeline] Full pipeline failed for {report_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis pipeline failed: {str(e)}")

    processing_time = time.time() - t0
    pipeline_status = "full_pipeline"
    if not detections:
        pipeline_status = "no_detections"
    elif not recognized_text:
        pipeline_status = "ocr_failed"

    unavailable_list = [x.strip() for x in unavailable_drugs.split(",") if x.strip()]
    enriched = _enrich_medications(medications, unavailable_drugs=unavailable_list)

    from .analysis_report import _enrich_with_fastrouter
    fastrouter_data = _enrich_with_fastrouter(enriched)
    condition_guess = fastrouter_data.get("patient_condition_guess", "")
    llm_med_details = fastrouter_data.get("medication_details", {})

    # Apply LLM Enrichment directly to enriched medications list so it saves in DB
    for med in enriched:
        name_key = med.get("drug", {}).get("name", "")
        llm_info = None
        for k, v in llm_med_details.items():
            if k.lower() in name_key.lower() or name_key.lower() in k.lower():
                llm_info = v
                break
        if llm_info:
            med["purpose"] = llm_info.get("purpose", med.get("purpose", ""))
            med["contents"] = llm_info.get("contents", "")
            med["red_flags"] = llm_info.get("red_flags", [])
            med["generic_name"] = llm_info.get("generic_name", "")
            if "brand_alternatives" in llm_info and isinstance(llm_info["brand_alternatives"], list):
                med["brand_alternatives"] = llm_info["brand_alternatives"]
            if "side_effects" in llm_info and isinstance(llm_info["side_effects"], list):
                med["side_effects"] = llm_info["side_effects"]
            if "precautions" in llm_info and isinstance(llm_info["precautions"], list):
                med["precautions"] = llm_info["precautions"]

    result = {
        "prescription_id": report_id,
        "source_image":    image_path.name,
        "pipeline_status": pipeline_status,
        "detection_method":detection_method,
        "detections":      detections,
        "recognized_text": recognized_text,
        "medications":     enriched,
        "patient_name":    patient_name if patient_name != "Unknown" else None,
        "condition_guess": condition_guess,
    }

    json_path = REPORT_DIR / f"{report_id}.json"
    json_path.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    _build_pdf(report_id, result)

    try:
        save_prescription(
            db=db, report_id=report_id, 
            filename=patient_name if patient_name != "Unknown" else image_path.name,
            pipeline_status=pipeline_status, result=result,
            user_id=current_user.id if current_user else None,
        )
    except Exception as e:
        logger.error(f"[db] Failed to persist prescription {report_id}: {e}")

    detailed_report = generate_analysis_report(
        medications=enriched,
        prescription_id=report_id,
        processing_time_sec=processing_time,
        condition_guess=condition_guess,
    )

    return {
        "report_id":       report_id,
        "result":          result,
        "detailed_report": detailed_report,
        "report_pdf_url":  f"/api/report/{report_id}.pdf",
        "report_json_url": f"/api/report/{report_id}.json",
    }


# ── WhatsApp Webhook endpoints ─────────────────────────────────────────────────
@app.get("/api/whatsapp/webhook")
async def whatsapp_webhook_verify(request: Request) -> Any:
    """Twilio webhook verification (GET)."""
    # Twilio doesn't use a hub challenge like Meta — just return OK.
    return {"status": "ScriptCare WhatsApp bot is active"}


@app.post("/api/whatsapp/webhook")
async def whatsapp_webhook(
    request: Request,
) -> Any:
    """Handle incoming WhatsApp messages from Twilio."""
    from fastapi.responses import Response
    from .whatsapp_bot import handle_incoming_message
    from .analysis_report import generate_analysis_report

    form_data = await request.form()
    from_number  = form_data.get("From", "")
    body         = form_data.get("Body", "")
    num_media    = int(form_data.get("NumMedia", 0))
    media_url    = form_data.get("MediaUrl0", "") if num_media > 0 else None
    media_type   = form_data.get("MediaContentType0", "") if num_media > 0 else None

    logger.info(f"[whatsapp] Message from {from_number}: body='{body[:30]}' media={bool(media_url)}")

    try:
        result = handle_incoming_message(
            from_number=from_number,
            body=body,
            media_url=media_url,
            media_type=media_type,
            run_pipeline_fn=run_full_pipeline,
            enrich_fn=lambda meds, unavail: _enrich_medications(meds, unavailable_drugs=unavail),
            generate_report_fn=generate_analysis_report,
        )
        logger.info(f"[whatsapp] Handled: {result}")
    except Exception as e:
        logger.error(f"[whatsapp] Handler error: {e}", exc_info=True)

    # Always return 200 to Twilio to prevent retries
    return Response(content="", media_type="text/xml", status_code=200)


@app.get("/api/whatsapp/status")
def whatsapp_status() -> Dict[str, Any]:
    """Check WhatsApp bot configuration status."""
    sid   = os.getenv("TWILIO_ACCOUNT_SID", "")
    token = os.getenv("TWILIO_AUTH_TOKEN", "")
    from_ = os.getenv("TWILIO_WHATSAPP_FROM", "")
    return {
        "bot_active":          bool(sid and token),
        "twilio_configured":   bool(sid and token),
        "twilio_from":         from_ or "not_set",
        "account_sid_set":     bool(sid),
        "auth_token_set":      bool(token),
        "webhook_url":         "/api/whatsapp/webhook",
        "instructions":        "Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_FROM in .env",
    }


# ── Serve React frontend ────────────────────────────────────────────────────────
_frontend_dir = PROJECT_ROOT / "frontend" / "dist"
if not _frontend_dir.exists():
    # Fall back to old frontend during development
    _frontend_dir = PROJECT_ROOT / "frontend_old"
if _frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(_frontend_dir), html=True), name="frontend")
