"""
Abbreviation expansion utilities for medical prescriptions.

This is used by Person 4 (NER + validation) to standardize outputs like
frequency abbreviations (e.g., BD -> twice daily).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class ExpansionResult:
    expanded: str
    confidence: float


class AbbreviationExpander:
    """Expand common medical abbreviations in prescription text."""

    # Frequency abbreviations
    FREQUENCY_MAP: Dict[str, str] = {
        "OD": "once daily",
        "BD": "twice daily",
        "TID": "three times daily",
        "QID": "four times daily",
        "QHS": "at bedtime",
        "PRN": "as needed",
        "STAT": "immediately",
        "Q4H": "every 4 hours",
        "Q6H": "every 6 hours",
        "Q8H": "every 8 hours",
    }

    # Route abbreviations (not required by the handoff, but useful)
    ROUTE_MAP: Dict[str, str] = {
        "PO": "by mouth",
        "IV": "intravenous",
        "IM": "intramuscular",
        "SC": "subcutaneous",
        "TOP": "topical",
        "INH": "inhaled",
        "SL": "sublingual",
        "PR": "rectal",
        "NG": "nasogastric",
    }

    # Form abbreviations (optional)
    FORM_MAP: Dict[str, str] = {
        "TAB": "tablet",
        "CAP": "capsule",
        "SYP": "syrup",
        "INJ": "injection",
        "OINT": "ointment",
        "DROPS": "drops",
        "SPRAY": "spray",
        "PATCH": "patch",
    }

    def expand(self, raw_value: str) -> ExpansionResult:
        """Best-effort expansion for a generic abbreviation."""
        if raw_value is None:
            return ExpansionResult(expanded="", confidence=0.0)

        v = str(raw_value).strip()
        if not v:
            return ExpansionResult(expanded="", confidence=0.0)

        key = v.upper()
        if key in self.FREQUENCY_MAP:
            return ExpansionResult(expanded=self.FREQUENCY_MAP[key], confidence=0.99)
        if key in self.ROUTE_MAP:
            return ExpansionResult(expanded=self.ROUTE_MAP[key], confidence=0.9)
        if key in self.FORM_MAP:
            return ExpansionResult(expanded=self.FORM_MAP[key], confidence=0.85)

        # If it already looks like an expansion (contains typical words), keep it.
        if any(tok in v.lower() for tok in ["daily", "hour", "hours", "mouth", "intravenous", "tablet"]):
            return ExpansionResult(expanded=v, confidence=0.7)

        return ExpansionResult(expanded=v, confidence=0.4)

    def expand_frequency(self, raw_value: str) -> ExpansionResult:
        """Expand frequency abbreviations (e.g., BD -> twice daily)."""
        return self.expand(raw_value)

