"""
NER pipeline for medical prescription extraction.

This connects:
- HTR output (recognized text per region)
- Entity extraction (rule-based, optionally model-based)
- Drug validation + spelling correction
- Confidence scoring
- Output formatting for Person 5 integration
"""

from __future__ import annotations

import re
import string
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from .abbreviation import AbbreviationExpander
from .confidence import ConfidenceScorer
from .rule_based import RuleBasedExtractor
from .validation import DrugValidator, SpellingCorrector
from .llm_extractor import LLMExtractor


class NERPipeline:
    """
    End-to-end NER/validation pipeline that produces Person 4 handoff JSON.

    Input expectation (from Person 3 / HTR module):
    {
      "image_id": "...",
      "recognized_text": [
        {"class": "drug_line", "text": "Tab Amoxicillin 500mg BD", "confidence": 0.89, "bbox": [...]},
        ...
      ]
    }
    """

    def __init__(
        self,
        *,
        project_root: Optional[Union[str, Path]] = None,
        drug_db_path: Optional[Union[str, Path]] = None,
        drug_database_csv: Optional[Union[str, Path]] = None,
        model_path: Optional[Union[str, Path]] = None,
        model_first: bool = False,
        enable_spelling_correction: bool = True,
        min_drug_confidence: float = 0.55,
    ) -> None:
        # pipeline.py: .../ScriptCare/src/ner/pipeline.py
        # parents[2] == .../ScriptCare
        self.project_root = Path(project_root).resolve() if project_root else Path(__file__).resolve().parents[2]
        data_root = self.project_root / "data"

        if drug_db_path is None:
            drug_db_path = data_root / "ner" / "drug_database.db"
        self.drug_db_path = Path(drug_db_path)

        if drug_database_csv is None:
            drug_database_csv = data_root / "raw" / "drug_reference_db.csv"
        self.drug_database_csv = Path(drug_database_csv)

        # Core components
        self.drug_validator = DrugValidator(drug_db_path=str(self.drug_db_path))
        self.rule_extractor = RuleBasedExtractor(drug_database_path=str(self.drug_database_csv))
        self.confidence_scorer = ConfidenceScorer(drug_validator=self.drug_validator)
        self.abbrev_expander = AbbreviationExpander()
        
        self.llm_extractor = LLMExtractor()

        self.model_first = bool(model_first)
        self.model_path = (
            Path(model_path).resolve()
            if model_path
            else (self.project_root / "results" / "ner" / "bioclinical_bert")
        )
        self._model = None

        self.spelling_corrector: Optional[SpellingCorrector]
        if enable_spelling_correction:
            try:
                self.spelling_corrector = SpellingCorrector(self.drug_validator)
            except Exception:
                # Spelling correction is optional; pipeline should still work.
                self.spelling_corrector = None
        else:
            self.spelling_corrector = None

        self.min_drug_confidence = float(min_drug_confidence)

    # ── Gibberish / OCR noise detection ──────────────────────────────────────
    _CHEMICAL_NOISE_RE = re.compile(
        r'[()\[\]{}]'           # brackets
        r'|\d+-\d+'             # number-hyphen-number
        r'|^[A-Z]-'             # leading single-cap-hyphen
        r'|-$'                  # trailing hyphen
    )

    @staticmethod
    def _is_gibberish_text(text: str) -> bool:
        """Return True if OCR text looks like gibberish / chemical notation."""
        t = text.strip()
        if len(t) < 2:
            return True
        # More than 40% non-alpha → likely noise
        alpha_count = sum(1 for c in t if c.isalpha())
        if alpha_count / max(len(t), 1) < 0.55:
            return True
        # Chemical notation patterns
        if NERPipeline._CHEMICAL_NOISE_RE.search(t):
            return True
        return False

    def extract_from_htr(
        self, htr_output: Dict[str, Any], *, prescription_id: Optional[str] = None
    ) -> Dict[str, Any]:
        prescription_id = (
            prescription_id
            or htr_output.get("prescription_id")
            or htr_output.get("image_id")
            or htr_output.get("id")
            or "UNKNOWN"
        )

        recognized = htr_output.get("recognized_text") or htr_output.get("recognized_regions") or []
        if not isinstance(recognized, list):
            recognized = []

        texts: List[str] = []
        confidences: List[float] = []
        for item in recognized:
            if not isinstance(item, dict):
                continue
            
            # Ignore regions explicitly marked as headers to avoid extracting fake drugs
            if item.get("class") == "header":
                continue

            t = item.get("text") or ""
            # ── NEW: skip gibberish / chemical-notation OCR output ──
            if t and self._is_gibberish_text(t):
                continue

            if t:
                texts.append(str(t))
            c = item.get("confidence")
            if isinstance(c, (int, float)):
                confidences.append(float(c))

        full_text = " ".join(texts).strip()
        region_conf = sum(confidences) / len(confidences) if confidences else None

        # ── Step 1: Try LLM Extraction First ──
        medications = []
        if self.llm_extractor.is_available:
            medications = self.llm_extractor.extract_medications(full_text)
            
        # ── Step 2: Fallback to existing rigid NER pipeline ──
        if not medications:
            medications = self.extract_medications_from_text(full_text, region_confidence=region_conf)

        return {
            "prescription_id": prescription_id,
            "medications": medications,
        }

    def extract_medications_from_text(
        self, text: str, *, region_confidence: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        if not text or not text.strip():
            return []

        # Extract raw entities and attach multi-dimensional confidence.
        # Entity 'start'/'end' positions are based on the extractor's normalized text.
        entities = self._extract_entities_model_first(text) if self.model_first else self.rule_extractor.extract_entities(text)
        scored_entities = self.confidence_scorer.score_entities(entities, context=text)

        medications_entities = self._group_entities_into_medications(scored_entities)

        # Convert entity groups into Person 4 handoff schema.
        medications: List[Dict[str, Any]] = []
        for med in medications_entities:
            formatted = self._format_medication(med, region_confidence=region_confidence)
            if formatted["drug"]["confidence"] > 0.0:
                medications.append(formatted)

        # ── Deduplicate: keep only highest-confidence entry per drug name ──
        medications = self._deduplicate_medications(medications)

        return medications

    def _get_model(self):
        if self._model is not None:
            return self._model
        if not self.model_path.exists():
            self._model = None
            return None
        try:
            from .model import BioClinicalBERTNER
            from .dataset import NERDataset
        except Exception:
            self._model = None
            return None

        try:
            ner_dataset = NERDataset()
            label_list = ner_dataset.get_label_list()
            model = BioClinicalBERTNER()
            model.load_model(str(self.model_path))
            # Ensure label_list is available for predictions.
            model.label_list = label_list
            self._model = model
            return self._model
        except Exception:
            self._model = None
            return None

    @staticmethod
    def _word_char_positions(text: str) -> List[Tuple[int, int]]:
        tokens = text.split()
        char_positions: List[Tuple[int, int]] = []
        current_pos = 0
        for token in tokens:
            start_pos = text.find(token, current_pos)
            end_pos = start_pos + len(token)
            char_positions.append((start_pos, end_pos))
            current_pos = end_pos + 1
        return char_positions

    def _entities_from_word_spans(self, text: str, word_spans: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        tokens = text.split()
        if not tokens:
            return []
        char_positions = self._word_char_positions(text)

        out: List[Dict[str, Any]] = []
        for e in word_spans:
            try:
                w_start = int(e.get("start", 0))
                w_end = int(e.get("end", w_start))
            except Exception:
                continue
            if w_start < 0 or w_end < w_start or w_start >= len(tokens):
                continue
            w_end = min(w_end, len(tokens) - 1)
            c_start = char_positions[w_start][0]
            c_end = char_positions[w_end][1]
            out.append(
                {
                    "text": text[c_start:c_end],
                    "label": str(e.get("label", "")),
                    "start": c_start,
                    "end": c_end,
                    "confidence": float(e.get("confidence", 0.0)),
                }
            )
        return out

    def _extract_entities_model_first(self, text: str) -> List[Dict[str, Any]]:
        model = self._get_model()
        if model is None:
            return self.rule_extractor.extract_entities(text)

        try:
            model_word_entities = model.predict(text)
            model_entities = self._entities_from_word_spans(text, model_word_entities)
        except Exception:
            model_entities = []

        # Fallback: if model returns nothing (common early-training failure mode),
        # revert to the rule-based extractor.
        if not model_entities:
            return self.rule_extractor.extract_entities(text)

        # Merge strategy: model-first entities + rule-based supplements for missing types.
        model_labels = {e.get("label") for e in model_entities}
        rb_entities = self.rule_extractor.extract_entities(text)
        supplements = [e for e in rb_entities if e.get("label") not in model_labels]
        merged = model_entities + supplements

        # De-duplicate overlapping/duplicate entities (common with noisy token models).
        best_by_key: Dict[Tuple[int, int, str], Dict[str, Any]] = {}
        for e in merged:
            try:
                key = (int(e.get("start", -1)), int(e.get("end", -1)), str(e.get("label", "")))
            except Exception:
                continue
            prev = best_by_key.get(key)
            if prev is None:
                best_by_key[key] = e
                continue
            prev_c = float(prev.get("confidence", prev.get("overall_confidence", 0.0)) or 0.0)
            cur_c = float(e.get("confidence", e.get("overall_confidence", 0.0)) or 0.0)
            if cur_c >= prev_c:
                best_by_key[key] = e

        return list(best_by_key.values())

    def _group_entities_into_medications(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not entities:
            return []

        allowed = {"DRUG", "STRENGTH", "FREQUENCY", "DURATION", "ROUTE", "DOSAGE"}
        sorted_entities = sorted(
            (e for e in entities if e.get("label") in allowed),
            key=lambda e: (int(e.get("start", 0)), -float(e.get("overall_confidence", e.get("confidence", 0.5)))),
        )

        medications: List[Dict[str, Any]] = []
        current: Optional[Dict[str, Any]] = None

        for e in sorted_entities:
            label = e.get("label")
            if label == "DRUG":
                if current:
                    medications.append(current)
                current = {
                    "drug": e,
                    "strength": None,
                    "frequency": None,
                    "duration": None,
                    "route": None,
                }
                continue

            if not current:
                # Ignore entities before first DRUG (keeps things simple).
                continue

            if label == "STRENGTH":
                current["strength"] = self._pick_better_entity(current.get("strength"), e)
            elif label == "FREQUENCY":
                current["frequency"] = self._pick_better_entity(current.get("frequency"), e)
            elif label == "DURATION":
                current["duration"] = self._pick_better_entity(current.get("duration"), e)
            elif label == "ROUTE":
                current["route"] = self._pick_better_entity(current.get("route"), e)

        if current:
            medications.append(current)

        return medications

    @staticmethod
    def _pick_better_entity(a: Optional[Dict[str, Any]], b: Dict[str, Any]) -> Dict[str, Any]:
        if a is None:
            return b
        a_score = float(a.get("overall_confidence", a.get("confidence", 0.5)))
        b_score = float(b.get("overall_confidence", b.get("confidence", 0.5)))
        return b if b_score >= a_score else a

    @staticmethod
    def _deduplicate_medications(medications: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Keep only the highest-confidence entry for each drug name."""
        if not medications:
            return medications
        best_by_name: Dict[str, Dict[str, Any]] = {}
        for med in medications:
            name = (med.get("drug", {}).get("name") or "").strip().lower()
            if not name:
                continue
            conf = float(med.get("drug", {}).get("confidence", 0.0))
            existing = best_by_name.get(name)
            if existing is None or conf > float(existing.get("drug", {}).get("confidence", 0.0)):
                best_by_name[name] = med
        return list(best_by_name.values())

    def _format_medication(self, med: Dict[str, Any], *, region_confidence: Optional[float]) -> Dict[str, Any]:
        region_scale = float(region_confidence) if region_confidence is not None else 1.0
        region_scale = max(0.0, min(1.0, region_scale))

        drug_entity = med.get("drug")
        strength_entity = med.get("strength")
        frequency_entity = med.get("frequency")
        duration_entity = med.get("duration")

        drug_name, drug_conf = self._validate_and_confidence_drug(drug_entity, region_scale)
        dosage = self._parse_strength_to_dosage(strength_entity, region_scale)
        frequency = self._parse_frequency(frequency_entity, region_scale)
        duration = self._parse_duration(duration_entity, region_scale)

        return {
            "drug": {"name": drug_name, "confidence": drug_conf},
            "dosage": dosage,
            "frequency": frequency,
            "duration": duration,
        }

    def _entity_overall_conf(self, e: Optional[Dict[str, Any]]) -> float:
        if not e:
            return 0.0
        return float(e.get("overall_confidence", e.get("confidence", 0.5)))

    def _validate_and_confidence_drug(self, drug_entity: Optional[Dict[str, Any]], region_scale: float) -> Tuple[str, float]:
        if not drug_entity or not drug_entity.get("text"):
            return "", 0.0

        raw_drug = str(drug_entity["text"]).strip()
        base_conf = self._entity_overall_conf(drug_entity) * region_scale

        try:
            validation = self.drug_validator.validate_drug(raw_drug)
        except Exception:
            validation = {"valid": False, "match_type": "none", "similarity": 0.0}

        if validation.get("valid"):
            if validation.get("match_type") == "fuzzy":
                # Return the valid, corrected drug name from the database.
                corrected_name = validation.get("suggested_correction", raw_drug)
                sim = float(validation.get("similarity", 0.5))
                return corrected_name, float(max(base_conf, sim))
            # Exact match: keep original extracted spelling.
            return raw_drug, float(max(base_conf, 0.9))

        # Invalid drug name
        drug_conf = float(min(base_conf, 0.4))
        if drug_conf < self.min_drug_confidence:
            return "", 0.0
        return raw_drug, drug_conf

    def _parse_strength_to_dosage(self, strength_entity: Optional[Dict[str, Any]], region_scale: float) -> Dict[str, Any]:
        if not strength_entity or not strength_entity.get("text"):
            return {"amount": "", "unit": "", "confidence": 0.0}

        raw = str(strength_entity["text"]).strip()
        base_conf = self._entity_overall_conf(strength_entity) * region_scale

        parsed = self._parse_amount_and_unit(raw)
        if parsed is None:
            return {"amount": raw, "unit": "", "confidence": float(base_conf)}

        amount, unit = parsed
        return {"amount": amount, "unit": unit, "confidence": float(base_conf)}

    def _parse_amount_and_unit(self, raw: str) -> Optional[Tuple[str, str]]:
        # Examples we support:
        #   500mg | 500 mg | 10IU | 100ml | 0.5g | 15mcg | 5µg
        normalized = raw.replace(" ", "")
        m = re.search(
            r"(?P<amount>\d+(?:\.\d+)?)\s*(?P<unit>mg|g|mcg|ug|µg|iu|ml|l|%)",
            normalized,
            flags=re.IGNORECASE,
        )
        if not m:
            return None

        amount = m.group("amount")
        unit = m.group("unit").lower()
        unit = "µg" if unit in {"ug", "µg"} else unit
        unit = "IU" if unit == "iu" else unit
        return amount, unit

    def _parse_frequency(self, frequency_entity: Optional[Dict[str, Any]], region_scale: float) -> Dict[str, Any]:
        if not frequency_entity or not frequency_entity.get("text"):
            return {"value": "", "expanded": "", "confidence": 0.0}

        raw = str(frequency_entity["text"]).strip()
        base_conf = self._entity_overall_conf(frequency_entity) * region_scale

        expanded = self.abbrev_expander.expand_frequency(raw)
        value = raw.upper() if raw.strip().upper() in self.abbrev_expander.FREQUENCY_MAP else raw

        return {
            "value": value,
            "expanded": expanded.expanded,
            "confidence": float(max(0.0, min(1.0, base_conf * expanded.confidence))),
        }

    def _parse_duration(self, duration_entity: Optional[Dict[str, Any]], region_scale: float) -> Dict[str, Any]:
        if not duration_entity or not duration_entity.get("text"):
            return {"value": "", "unit": "", "confidence": 0.0}

        raw = str(duration_entity["text"]).strip()
        base_conf = self._entity_overall_conf(duration_entity) * region_scale

        parsed = self._parse_duration_value_unit(raw)
        if parsed is None:
            return {"value": raw, "unit": "", "confidence": float(base_conf)}

        value, unit = parsed
        return {"value": value, "unit": unit, "confidence": float(base_conf)}

    @staticmethod
    def _parse_duration_value_unit(raw: str) -> Optional[Tuple[str, str]]:
        # Supports:
        #   "7 days", "7 d", "1 week", "30 days", "2 w", "3 months", etc.
        s = raw.strip()
        m = re.search(
            r"(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>days?|weeks?|months?|years?|d|w|m|y)\b",
            s,
            flags=re.IGNORECASE,
        )
        if not m:
            return None

        value = m.group("value")
        unit_raw = m.group("unit").lower()
        unit_map = {"d": "days", "w": "weeks", "m": "months", "y": "years"}
        unit_norm = unit_map.get(unit_raw, unit_raw)
        return value, unit_norm

