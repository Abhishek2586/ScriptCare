"""
LLM-based entity extractor for noisy TrOCR outputs.
"""
import os
import json
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

class LLMExtractor:
    def __init__(self):
        self.api_key = os.environ.get("FASTROUTER_API_KEY")
        self.is_available = HAS_OPENAI and bool(self.api_key)
        self.client = None
        
        if self.is_available:
            try:
                self.client = OpenAI(
                    base_url="https://api.fastrouter.ai/api/v1",
                    api_key=self.api_key
                )
            except Exception as e:
                logger.error(f"[llm_extractor] Failed to initialize FastRouter client: {e}")
                self.is_available = False

    def extract_medications(self, raw_text: str) -> List[Dict[str, Any]]:
        """
        Passes raw OCR text to Llama 3 70B via NVIDIA API and parses the structured JSON response.
        Returns a list of medication dictionaries matching the pipeline schema.
        """
        if not self.is_available or not raw_text.strip():
            return []

        prompt = (
            "You are an expert pharmacist and medical AI. "
            "I have scanned a handwritten doctor's prescription using OCR, but the text is messy and contains hallucinations, typos, and gibberish (e.g. 'Tcb Am0xcln 500mg').\n\n"
            f"Raw OCR Text:\n\"\"\"{raw_text}\"\"\"\n\n"
            "Analyze the text carefully, correct any misspelled drug names to their proper medical spelling, and extract the medications into a strict JSON format.\n"
            "Respond ONLY with a valid JSON object matching this schema, without any markdown formatting or extra text:\n"
            '{\n'
            '  "medications": [\n'
            '    {\n'
            '      "drug_name": "string",\n'
            '      "dosage_amount": "string",\n'
            '      "dosage_unit": "string",\n'
            '      "frequency": "string",\n'
            '      "duration": "string"\n'
            '    }\n'
            '  ]\n'
            '}\n'
            'If the text is completely unreadable or does not contain any drugs, return {"medications": []}.'
        )

        try:
            response = self.client.chat.completions.create(
                model="anthropic/claude-opus-4.7",
                messages=[{"role": "user", "content": prompt}],
            )
            
            result_json = response.choices[0].message.content
            if result_json.startswith("```json"):
                result_json = result_json[7:]
            if result_json.startswith("```"):
                result_json = result_json[3:]
            if result_json.endswith("```"):
                result_json = result_json[:-3]
            result_json = result_json.strip()
            
            parsed_data = json.loads(result_json)
            
            formatted_meds = []
            meds_list = parsed_data.get("medications", [])
            for med in meds_list:
                drug_name = str(med.get("drug_name", "")).strip()
                if not drug_name or drug_name.lower() == "none" or drug_name.lower() == "null":
                    continue
                    
                formatted_meds.append({
                    "drug": {"name": drug_name, "confidence": 0.95},
                    "dosage": {
                        "amount": str(med.get("dosage_amount", "")).strip(),
                        "unit": str(med.get("dosage_unit", "")).strip().lower(),
                        "confidence": 0.95
                    },
                    "frequency": {
                        "value": str(med.get("frequency", "")).strip(),
                        "expanded": str(med.get("frequency", "")).strip(),
                        "confidence": 0.95
                    },
                    "duration": {
                        "value": str(med.get("duration", "")).strip(),
                        "unit": "",
                        "confidence": 0.95
                    }
                })
                
            logger.info(f"[llm_extractor] Successfully extracted {len(formatted_meds)} medications via Llama 3 70B.")
            return formatted_meds
            
        except Exception as e:
            logger.error(f"[llm_extractor] LLM extraction failed: {e}")
            return []

