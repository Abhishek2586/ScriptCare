"""
Vision LLM-based entity extractor that reads the entire prescription image directly.
Uses Gemini Vision API to bypass intermediate TrOCR errors.
"""
import os
import json
import logging
from typing import List, Dict, Any, Optional
from PIL import Image
import io
import re

logger = logging.getLogger(__name__)

# Try to load google-generativeai
try:
    import google.generativeai as genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

GEMINI_MODELS = [
    "gemini-2.5-flash",
    "gemini-flash-latest",
    "gemini-1.5-flash-latest",
    "gemini-1.5-pro-latest"
]

class VisionExtractor:
    def __init__(self):
        from dotenv import load_dotenv
        load_dotenv()
        # Allow passing the key explicitly, or rely on the environment
        self.api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.is_available = HAS_GENAI and bool(self.api_key)
        self.last_error = None
        
        if self.is_available:
            try:
                genai.configure(api_key=self.api_key)
            except Exception as e:
                logger.error(f"[vision_extractor] Failed to configure Gemini: {e}")
                self.is_available = False

    def extract_from_image(self, image_path: str, ocr_hint: str = "") -> Optional[Dict[str, Any]]:
        """
        Passes the prescription image directly to Gemini Vision API and parses the structured JSON response.
        Returns a dictionary containing "medications" (list) and "full_text" (str).
        """
        self.last_error = None
        
        if not self.is_available:
            self.last_error = "Gemini API key or google-generativeai package missing."
            return None

        prompt = """Read this Indian medical prescription image carefully.
Return ONLY valid JSON (no markdown or extra text):
{
  "full_text": "all readable text",
  "patient_name": "extracted patient name (or 'Unknown')",
  "medications": [
    {
      "drug_name": "full brand name",
      "dosage_amount": "e.g. 500, 20",
      "dosage_unit": "e.g. mg, ml",
      "frequency": "e.g. 1-0-1, 1+1+1, twice a day",
      "duration": "e.g. 5 days, 1 month"
    }
  ]
}
Include EVERY Tab./Cap./Syp./Inj. line. Use full drug names, not abbreviations. If an attribute is missing, leave it as an empty string.
"""
        if ocr_hint:
            prompt += f"OCR hint (may contain errors): {ocr_hint[:500]}\n"

        try:
            pil_img = Image.open(image_path).convert("RGB")
            # Downscale large images for faster upload (Gemini handles 1024px fine)
            max_dim = 1280
            if max(pil_img.size) > max_dim:
                ratio = max_dim / max(pil_img.size)
                new_size = (int(pil_img.size[0] * ratio), int(pil_img.size[1] * ratio))
                pil_img = pil_img.resize(new_size, Image.LANCZOS)
            buf = io.BytesIO()
            pil_img.save(buf, format="JPEG", quality=70)  # Lower quality = faster upload
            img_bytes = buf.getvalue()
            logger.info(f"[vision_extractor] Image prepared: {len(img_bytes)//1024}KB")
        except Exception as e:
            self.last_error = f"Failed to read image: {e}"
            logger.error(f"[vision_extractor] {self.last_error}")
            return None

        errors = []
        for model_name in GEMINI_MODELS:
            try:
                model = genai.GenerativeModel(model_name)
                response = model.generate_content(
                    [prompt, {"mime_type": "image/jpeg", "data": img_bytes}],
                    generation_config=genai.GenerationConfig(temperature=0.1)
                )
                text = (response.text or "").strip()
                text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
                
                parsed_data = json.loads(text)
                if parsed_data.get("medications") or parsed_data.get("full_text"):
                    parsed_data["_model"] = model_name
                    
                    # Format to ScriptCare Schema
                    formatted_meds = []
                    for med in parsed_data.get("medications", []):
                        drug_name = str(med.get("drug_name", "")).strip()
                        if not drug_name or drug_name.lower() in ("none", "null", ""):
                            continue
                            
                        formatted_meds.append({
                            "drug": {"name": drug_name, "confidence": 0.96}, # High confidence from Vision
                            "dosage": {
                                "amount": str(med.get("dosage_amount", "")).strip(),
                                "unit": str(med.get("dosage_unit", "")).strip().lower(),
                                "confidence": 0.96
                            },
                            "frequency": {
                                "value": str(med.get("frequency", "")).strip(),
                                "expanded": str(med.get("frequency", "")).strip(),
                                "confidence": 0.96
                            },
                            "duration": {
                                "value": str(med.get("duration", "")).strip(),
                                "unit": "",
                                "confidence": 0.96
                            }
                        })
                        
                    logger.info(f"[vision_extractor] Successfully extracted {len(formatted_meds)} medications via {model_name}.")
                    return {
                        "medications": formatted_meds,
                        "patient_name": parsed_data.get("patient_name", "Unknown"),
                        "full_text": parsed_data.get("full_text", ""),
                        "model": model_name
                    }
                errors.append(f"{model_name}: empty response")
            except json.JSONDecodeError as e:
                errors.append(f"{model_name}: bad JSON ({e})")
            except Exception as e:
                errors.append(f"{model_name}: {str(e)[:120]}")

        self.last_error = "; ".join(errors[:3]) if errors else "All Gemini models failed"
        logger.error(f"[vision_extractor] Failed: {self.last_error}")
        return None
