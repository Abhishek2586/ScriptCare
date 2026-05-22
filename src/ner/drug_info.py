"""
Drug info + therapeutic-class alternatives (Person 4).

Data sources available in this repo:
- data/raw/openfda/drugs_raw.json (contains generic_name/brand_name and pharm_class info)

This module provides:
- purpose/uses: best-effort from pharmacologic classes (EPC/MOA)
- alternatives: suggest other generics sharing EPC class

Note: This is not a clinical substitution engine. It only suggests candidates
from the same pharmacologic class and must be verified by a doctor/pharmacist.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple


@dataclass(frozen=True)
class DrugInfo:
    generic_name: str
    brand_name: str
    pharm_class: Tuple[str, ...]
    pharm_class_epc: Tuple[str, ...]
    pharm_class_moa: Tuple[str, ...]


class DrugInfoService:
    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        self.data_path = self.project_root / "data" / "raw" / "openfda" / "drugs_raw.json"

        self._by_generic: Dict[str, DrugInfo] = {}
        self._epc_index: Dict[str, Set[str]] = {}

        self._loaded = False

    def load(self) -> None:
        if self._loaded:
            return
        if not self.data_path.exists():
            self._loaded = True
            return

        data = json.loads(self.data_path.read_text(encoding="utf-8"))
        # drugs_raw.json structure: has keys "generic_names", "brand_names", and "ndc_records"
        records = data.get("ndc_records", []) or data.get("records", [])
        if not isinstance(records, list):
            records = []

        for r in records:
            if not isinstance(r, dict):
                continue
            generic = (r.get("generic_name") or "").strip()
            brand = (r.get("brand_name") or "").strip()
            if not generic:
                continue

            pharm_class = tuple(sorted({str(x) for x in (r.get("pharm_class") or []) if x}))
            oc = r.get("openfda") or {}
            epc = tuple(sorted({str(x) for x in (oc.get("pharm_class_epc") or []) if x}))
            moa = tuple(sorted({str(x) for x in (oc.get("pharm_class_moa") or []) if x}))

            info = DrugInfo(
                generic_name=generic,
                brand_name=brand,
                pharm_class=pharm_class,
                pharm_class_epc=epc,
                pharm_class_moa=moa,
            )

            gkey = generic.lower()
            # Keep first occurrence if duplicates.
            if gkey not in self._by_generic:
                self._by_generic[gkey] = info

            for cls in epc:
                ckey = cls.lower()
                self._epc_index.setdefault(ckey, set()).add(gkey)

        self._loaded = True

    def get_info(self, drug_generic_name: str) -> Optional[DrugInfo]:
        self.load()
        if not drug_generic_name:
            return None
        return self._by_generic.get(drug_generic_name.strip().lower())

    def purpose_text(self, drug_generic_name: str) -> str:
        """
        Best-effort purpose/uses: derived from pharmacologic class labels.
        (OpenFDA raw dataset does not reliably contain indications text here.)
        """
        info = self.get_info(drug_generic_name)
        if not info:
            return ""

        parts: List[str] = []
        if info.pharm_class_epc:
            parts.append("Drug class (EPC): " + ", ".join(info.pharm_class_epc[:3]))
        if info.pharm_class_moa:
            parts.append("Mechanism (MOA): " + ", ".join(info.pharm_class_moa[:3]))
        if not parts and info.pharm_class:
            parts.append("Drug class: " + ", ".join(info.pharm_class[:3]))

        return " | ".join(parts)

    def alternatives_by_epc(self, drug_generic_name: str, limit: int = 5) -> List[Tuple[str, float]]:
        """
        Suggest alternatives from same EPC class (very coarse).
        Returns list of (generic_name, score).
        """
        info = self.get_info(drug_generic_name)
        if not info or not info.pharm_class_epc:
            return []

        # Candidates: union of EPC sets
        candidates: Set[str] = set()
        for cls in info.pharm_class_epc:
            candidates |= self._epc_index.get(cls.lower(), set())

        key = drug_generic_name.strip().lower()
        if key in candidates:
            candidates.remove(key)

        # Score by overlap count
        scored: List[Tuple[str, float]] = []
        info_epc = {c.lower() for c in info.pharm_class_epc}
        for cand in candidates:
            cand_info = self._by_generic.get(cand)
            if not cand_info:
                continue
            overlap = len(info_epc & {c.lower() for c in cand_info.pharm_class_epc})
            score = min(1.0, 0.6 + 0.1 * overlap)
            scored.append((cand_info.generic_name, score))

        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:limit]

