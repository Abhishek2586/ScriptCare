"""
Vision LLM-based entity extractor that reads the entire prescription image directly.
Supports both FastRouter Vision (via OpenAI spec) and Gemini Vision API.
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
        
        self.fastrouter_api_key = os.environ.get("FASTROUTER_API_KEY", "").strip()
        self.api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.use_fastrouter = bool(self.fastrouter_api_key)
        self.last_error = None
        self.is_available = False
        
        if self.use_fastrouter:
            try:
                from openai import OpenAI
                self.client = OpenAI(base_url="https://api.fastrouter.ai/api/v1", api_key=self.fastrouter_api_key)
                self.is_available = True
                logger.info("[vision_extractor] Configured to use FastRouter API.")
            except Exception as e:
                logger.error(f"[vision_extractor] Failed to configure FastRouter: {e}")
                self.use_fastrouter = False
                
        if not self.use_fastrouter:
            if HAS_GENAI and self.api_key:
                try:
                    genai.configure(api_key=self.api_key)
                    self.is_available = True
                    logger.info("[vision_extractor] Configured to use Gemini API.")
                except Exception as e:
                    logger.error(f"[vision_extractor] Failed to configure Gemini: {e}")
                    self.is_available = False
            else:
                logger.warning("[vision_extractor] Gemini API not configured or packages missing.")

    def extract_from_image(self, image_path: str, ocr_hint: str = "") -> Optional[Dict[str, Any]]:
        """
        Passes the prescription image directly to the selected Vision API (FastRouter or Gemini)
        and parses the structured JSON response.
        Returns a dictionary containing "medications" (list) and "full_text" (str).
        """
        self.last_error = None
        
        if not self.is_available:
            self.last_error = "Neither Gemini nor FastRouter configurations are available."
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
            # Use thumbnail to downscale in-place (much more memory-efficient than resize)
            pil_img.thumbnail((1280, 1280))
            buf = io.BytesIO()
            pil_img.save(buf, format="JPEG", quality=70)  # Lower quality = faster upload
            img_bytes = buf.getvalue()
            logger.info(f"[vision_extractor] Image prepared: {len(img_bytes)//1024}KB")
        except Exception as e:
            self.last_error = f"Failed to read image: {e}"
            logger.error(f"[vision_extractor] {self.last_error}")
            return None

        if self.use_fastrouter:
            import base64
            img_b64 = base64.b64encode(img_bytes).decode("utf-8")
            
            # FastRouter Vision Call using gpt-4o-mini as a high-quality cost-efficient model
            model_name = "gpt-4o-mini"
            try:
                response = self.client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{img_b64}"
                                    }
                                }
                            ]
                        }
                    ],
                    temperature=0.1
                )
                text = (response.choices[0].message.content or "").strip()
                res = self._parse_json_and_format(text, model_name)
                if res:
                    return res
                self.last_error = f"FastRouter returned invalid JSON structure: {text[:200]}"
            except Exception as e:
                self.last_error = f"FastRouter API failed: {e}"
                logger.error(f"[vision_extractor] {self.last_error}")
            return None

        # Fallback/Default path: Gemini Vision API
        errors = []
        for model_name in GEMINI_MODELS:
            try:
                model = genai.GenerativeModel(model_name)
                response = model.generate_content(
                    [prompt, {"mime_type": "image/jpeg", "data": img_bytes}],
                    generation_config=genai.GenerationConfig(temperature=0.1)
                )
                text = (response.text or "").strip()
                res = self._parse_json_and_format(text, model_name)
                if res:
                    return res
                errors.append(f"{model_name}: empty response or invalid JSON")
            except Exception as e:
                errors.append(f"{model_name}: {str(e)[:120]}")

        self.last_error = "; ".join(errors[:3]) if errors else "All Gemini models failed"
        logger.error(f"[vision_extractor] Failed: {self.last_error}")
        return None

    def _parse_json_and_format(self, text: str, model_name: str) -> Optional[Dict[str, Any]]:
        try:
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
            parsed_data = json.loads(text)
            if parsed_data.get("medications") or parsed_data.get("full_text"):
                formatted_meds = []
                for med in parsed_data.get("medications", []):
                    drug_name = str(med.get("drug_name", "")).strip()
                    if not drug_name or drug_name.lower() in ("none", "null", ""):
                        continue
                        
                    formatted_meds.append({
                        "drug": {"name": drug_name, "confidence": 0.96},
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
        except Exception as e:
            logger.error(f"[vision_extractor] Failed to parse JSON from {model_name}: {e}")
        return None
