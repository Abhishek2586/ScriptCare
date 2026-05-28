"""
analysis_report.py — Generates a comprehensive prescription analysis report.
Uses a built-in drug knowledge base + LLM (Groq) for intelligent analysis.
"""
from __future__ import annotations
import os, uuid, json, logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

logger = logging.getLogger("scriptcare.report")

# ── Built-in drug knowledge base ───────────────────────────────────────────────
DRUG_KB: Dict[str, Dict] = {
    "amoxicillin": {
        "class": "Antibiotic (Penicillin)",
        "purpose": "Fights bacterial infections including ear, throat, lung, urinary tract, and skin infections.",
        "generic": "Amoxicillin",
        "brands": ["Mox", "Novamox", "Wymox"],
        "precautions": ["Complete the full course", "Inform doctor if penicillin allergy", "Take with or without food"],
        "side_effects": ["Nausea (Common)", "Diarrhoea (Common)", "Skin rash (Rare — stop immediately)", "Allergic reaction (Rare)"],
        "food_avoid": ["Alcohol"],
        "food_take": ["Probiotics / yoghurt to restore gut bacteria"],
        "timing": "after_meal",
        "category": "antibiotic",
    },
    "metformin": {
        "class": "Antidiabetic (Biguanide)",
        "purpose": "Controls blood sugar levels in Type 2 diabetes by reducing glucose production in the liver.",
        "generic": "Metformin",
        "brands": ["Glucophage", "Glycomet", "Obimet"],
        "precautions": ["Take with food to reduce stomach upset", "Monitor kidney function", "Avoid excess alcohol"],
        "side_effects": ["Nausea (Common)", "Diarrhoea (Common)", "Stomach upset (Common)", "Lactic acidosis (Very Rare)"],
        "food_avoid": ["Alcohol", "High-sugar foods"],
        "food_take": ["High-fibre vegetables", "Whole grains"],
        "timing": "with_meal",
        "category": "antidiabetic",
    },
    "atorvastatin": {
        "class": "Statin (Cholesterol-lowering)",
        "purpose": "Lowers bad cholesterol (LDL) and triglycerides, reducing risk of heart attack and stroke.",
        "generic": "Atorvastatin",
        "brands": ["Lipitor", "Atorva", "Tonact"],
        "precautions": ["Avoid grapefruit juice", "Report unexplained muscle pain immediately", "Regular liver function tests"],
        "side_effects": ["Muscle aches (Common)", "Headache (Common)", "Liver enzyme elevation (Rare)"],
        "food_avoid": ["Grapefruit juice", "Excess alcohol"],
        "food_take": ["Heart-healthy diet", "Omega-3 rich fish"],
        "timing": "bedtime",
        "category": "statin",
    },
    "amlodipine": {
        "class": "Calcium Channel Blocker",
        "purpose": "Relaxes blood vessels to lower blood pressure and treat chest pain (angina).",
        "generic": "Amlodipine",
        "brands": ["Norvasc", "Amlo", "Stamlo"],
        "precautions": ["Rise slowly from sitting/lying position", "Monitor blood pressure regularly", "Don't stop suddenly"],
        "side_effects": ["Ankle swelling (Common)", "Flushing (Common)", "Dizziness (Common)", "Palpitations (Rare)"],
        "food_avoid": ["Grapefruit juice", "Excess salt"],
        "food_take": ["Low-sodium diet", "Potassium-rich fruits"],
        "timing": "morning",
        "category": "antihypertensive",
    },
    "pantoprazole": {
        "class": "Proton Pump Inhibitor (PPI)",
        "purpose": "Reduces stomach acid to treat acidity, GERD, ulcers, and heartburn.",
        "generic": "Pantoprazole",
        "brands": ["Pantocid", "Pan 40", "Protonix"],
        "precautions": ["Take 30-60 min before meals", "Long-term use may affect magnesium/B12 levels"],
        "side_effects": ["Headache (Common)", "Diarrhoea (Common)", "Nausea (Common)"],
        "food_avoid": ["Spicy food", "Caffeine", "Alcohol", "Citrus fruits"],
        "food_take": ["Small frequent meals", "Non-acidic foods"],
        "timing": "before_meal",
        "category": "antacid",
    },
    "azithromycin": {
        "class": "Antibiotic (Macrolide)",
        "purpose": "Treats bacterial infections of respiratory tract, skin, and sexually transmitted infections.",
        "generic": "Azithromycin",
        "brands": ["Zithromax", "Azee", "Azithral"],
        "precautions": ["Complete the full course", "Inform doctor about heart conditions", "Avoid antacids within 2 hours"],
        "side_effects": ["Nausea (Common)", "Stomach pain (Common)", "Diarrhoea (Common)"],
        "food_avoid": ["Alcohol"],
        "food_take": ["Take on empty stomach or with food (either works)"],
        "timing": "any",
        "category": "antibiotic",
    },
    "cetirizine": {
        "class": "Antihistamine",
        "purpose": "Relieves allergy symptoms like runny nose, sneezing, itchy eyes, and hives.",
        "generic": "Cetirizine",
        "brands": ["Zyrtec", "Cetzine", "Alerid"],
        "precautions": ["May cause drowsiness — avoid driving", "Avoid alcohol"],
        "side_effects": ["Drowsiness (Common)", "Dry mouth (Common)", "Dizziness (Common)"],
        "food_avoid": ["Alcohol (increases drowsiness)"],
        "food_take": ["Plenty of water"],
        "timing": "bedtime",
        "category": "antihistamine",
    },
    "paracetamol": {
        "class": "Analgesic / Antipyretic",
        "purpose": "Relieves mild to moderate pain and reduces fever.",
        "generic": "Paracetamol (Acetaminophen)",
        "brands": ["Crocin", "Dolo", "Panadol", "Tylenol"],
        "precautions": ["Do not exceed recommended dose", "Avoid alcohol", "Caution in liver disease"],
        "side_effects": ["Generally well tolerated", "Liver damage with overdose (Serious)"],
        "food_avoid": ["Alcohol (liver risk)"],
        "food_take": ["Can be taken with or without food"],
        "timing": "any",
        "category": "analgesic",
    },
    "ibuprofen": {
        "class": "NSAID (Non-Steroidal Anti-Inflammatory Drug)",
        "purpose": "Relieves pain, reduces inflammation and fever. Used for arthritis, headache, dental pain.",
        "generic": "Ibuprofen",
        "brands": ["Brufen", "Advil", "Combiflam"],
        "precautions": ["Always take with food to avoid stomach upset", "Avoid in stomach ulcer history", "Avoid in kidney disease"],
        "side_effects": ["Stomach upset (Common)", "Nausea (Common)", "Stomach ulcer (Rare, long-term)"],
        "food_avoid": ["Alcohol", "Take on empty stomach (causes GI irritation)"],
        "food_take": ["Always take with meals"],
        "timing": "after_meal",
        "category": "nsaid",
    },
    "omeprazole": {
        "class": "Proton Pump Inhibitor (PPI)",
        "purpose": "Reduces stomach acid for treating GERD, gastric ulcers, and heartburn.",
        "generic": "Omeprazole",
        "brands": ["Prilosec", "Omez", "Omepure"],
        "precautions": ["Take 30 min before first meal of day", "Long-term use: monitor B12 and Mg levels"],
        "side_effects": ["Headache (Common)", "Diarrhoea (Common)", "Abdominal pain (Common)"],
        "food_avoid": ["Spicy foods", "Coffee", "Alcohol"],
        "food_take": ["Bland, low-acid diet"],
        "timing": "before_meal",
        "category": "antacid",
    },
}

# Frequency expansion map
FREQ_EXPAND = {
    "od": "once daily", "bd": "twice daily", "tds": "three times daily",
    "qid": "four times daily", "sos": "as needed", "stat": "immediately",
    "hs": "at bedtime", "ac": "before meals", "pc": "after meals",
    "1-0-1": "morning and night", "1-0-0": "morning only",
    "0-0-1": "at night only", "1-1-1": "three times daily",
}

TIMING_LABELS = {
    "before_meal": "30 min before meals",
    "after_meal": "After meals",
    "with_meal": "With meals",
    "bedtime": "At bedtime",
    "morning": "In the morning",
    "any": "With or without food",
}


def _lookup_drug(name: str) -> Optional[Dict]:
    """Case-insensitive lookup in knowledge base."""
    key = name.strip().lower()
    if key in DRUG_KB:
        return DRUG_KB[key]
    # Partial match
    for k, v in DRUG_KB.items():
        if k in key or key in k:
            return v
    return None


def _enrich_with_fastrouter(medications: List[Dict]) -> Dict[str, Any]:
    """Use Gemini (or FastRouter fallback) to get extra details for medications."""
    if not medications:
        return {}
        
    drug_names = [med.get("drug", {}).get("name", "Unknown") for med in medications]
    
    prompt = (
        "You are an expert pharmacist and doctor. I have a list of medications extracted from a prescription: "
        f"{', '.join(drug_names)}.\n\n"
        "Return a JSON object with the following structure exactly:\n"
        "{\n"
        "  \"patient_condition_guess\": \"A 1-2 sentence guess of what the patient is suffering from, based on these medicines.\",\n"
        "  \"medication_details\": {\n"
        "    \"drug_name\": {\n"
        "      \"purpose\": \"1-2 lines on what this medicine does.\",\n"
        "      \"contents\": \"Chemical contents/salts (e.g. Paracetamol 500mg).\",\n"
        "      \"generic_name\": \"The generic name of the drug.\",\n"
        "      \"brand_alternatives\": [\"2-3 popular alternative brands\"],\n"
        "      \"red_flags\": [\"List of 1-3 critical warnings or 'Stop taking if...' rules\"],\n"
        "      \"side_effects\": [\"List of 2-3 common side effects\"],\n"
        "      \"precautions\": [\"List of 1-2 important precautions\"]\n"
        "    }\n"
        "  }\n"
        "}\n"
        "Do not include any markdown, just valid JSON."
    )
    
    # Try Gemini first as it's more reliable and configured
    try:
        import google.generativeai as genai
        import re
        gemini_api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if gemini_api_key:
            genai.configure(api_key=gemini_api_key)
            model = genai.GenerativeModel("gemini-1.5-flash-latest")
            response = model.generate_content(prompt, generation_config=genai.GenerationConfig(temperature=0.1))
            result_json = (response.text or "").strip()
            result_json = re.sub(r"^```(?:json)?\s*|\s*```$", "", result_json, flags=re.I)
            return json.loads(result_json.strip())
    except Exception as e:
        logger.error(f"[enrichment] Gemini failed, falling back to FastRouter: {e}")

    # Fallback to FastRouter
    try:
        from openai import OpenAI
        api_key = os.environ.get("FASTROUTER_API_KEY")
        if not api_key:
            return {}
        client = OpenAI(base_url="https://api.fastrouter.ai/api/v1", api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini", # Use a real model instead of the hallucinated claude-opus-4.7
            messages=[{"role": "user", "content": prompt}],
        )
        result_json = response.choices[0].message.content
        if result_json.startswith("```json"):
            result_json = result_json[7:]
        if result_json.startswith("```"):
            result_json = result_json[3:]
        if result_json.endswith("```"):
            result_json = result_json[:-3]
        return json.loads(result_json.strip())
    except Exception as e:
        logger.error(f"[enrichment] FastRouter failed: {e}")
        return {}



def _expand_frequency(freq_val: str) -> str:
    if not freq_val:
        return ""
    lower = freq_val.strip().lower()
    return FREQ_EXPAND.get(lower, freq_val)


def _build_schedule(medications: List[Dict]) -> Dict[str, List[Dict]]:
    """Build a time-of-day schedule from medications."""
    schedule: Dict[str, List] = {
        "morning_before": [],
        "morning_after": [],
        "afternoon": [],
        "evening": [],
        "bedtime": [],
        "as_needed": [],
    }

    for med in medications:
        name = med.get("drug", {}).get("name", "Unknown")
        dosage = med.get("dosage", {})
        dose_str = f"{dosage.get('amount', '')} {dosage.get('unit', '')}".strip()
        freq = med.get("frequency", {})
        freq_val = freq.get("value", "").lower() if freq else ""
        info = _lookup_drug(name)

        entry = {"name": name, "dose": dose_str}

        # Decide slot based on frequency
        if freq_val in ("sos", "prn", "as needed"):
            schedule["as_needed"].append(entry)
        elif freq_val in ("hs", "bedtime", "at bedtime", "0-0-1"):
            schedule["bedtime"].append(entry)
        elif freq_val in ("od", "once daily", "1-0-0"):
            timing = info.get("timing", "morning") if info else "morning"
            if timing == "bedtime":
                schedule["bedtime"].append(entry)
            elif timing == "before_meal":
                schedule["morning_before"].append(entry)
            else:
                schedule["morning_after"].append(entry)
        elif freq_val in ("bd", "twice daily", "1-0-1"):
            schedule["morning_after"].append(entry)
            schedule["evening"].append(entry)
        elif freq_val in ("tds", "three times daily", "1-1-1"):
            schedule["morning_after"].append(entry)
            schedule["afternoon"].append(entry)
            schedule["evening"].append(entry)
        elif freq_val in ("qid", "four times daily"):
            schedule["morning_before"].append(entry)
            schedule["morning_after"].append(entry)
            schedule["afternoon"].append(entry)
            schedule["bedtime"].append(entry)
        else:
            schedule["morning_after"].append(entry)

    return schedule


def _collect_lifestyle_advice(medications: List[Dict]) -> Dict[str, List[str]]:
    """Aggregate food-to-avoid and food-to-take across all medications."""
    avoid: List[str] = []
    take: List[str] = []
    seen_avoid = set()
    seen_take = set()

    for med in medications:
        name = med.get("drug", {}).get("name", "")
        info = _lookup_drug(name)
        if not info:
            continue
        for f in info.get("food_avoid", []):
            if f.lower() not in seen_avoid:
                avoid.append(f"{f} (due to {name})")
                seen_avoid.add(f.lower())
        for f in info.get("food_take", []):
            if f.lower() not in seen_take:
                take.append(f)
                seen_take.add(f.lower())

    # General advice always included
    general = [
        "Drink 8-10 glasses of water daily",
        "Complete the full course of any prescribed antibiotics",
        "Never skip doses — set phone reminders",
        "Store medicines in a cool, dry place away from sunlight",
        "Keep medicines out of reach of children",
        "Do not share your prescription medicines with others",
    ]

    return {"avoid": avoid, "take": take, "general": general}


def _collect_warnings(medications: List[Dict]) -> List[Dict]:
    """Collect all precautions and side effects."""
    warnings = []
    for med in medications:
        name = med.get("drug", {}).get("name", "")
        info = _lookup_drug(name)
        if not info:
            continue
        warnings.append({
            "drug": name,
            "precautions": info.get("precautions", []),
            "side_effects": info.get("side_effects", []),
        })
    return warnings


def _build_medication_details(medications: List[Dict]) -> List[Dict]:
    """Build per-medication detailed info section."""
    details = []
    for idx, med in enumerate(medications, 1):
        name = med.get("drug", {}).get("name", "Unknown")
        dosage = med.get("dosage", {})
        freq = med.get("frequency", {})
        dur = med.get("duration", {})
        info = _lookup_drug(name)

        freq_val = freq.get("value", "") if freq else ""
        freq_expanded = freq.get("expanded") or _expand_frequency(freq_val) or freq_val
        
        purpose_fallback = info.get("purpose", "") if info else ""
        if not purpose_fallback:
            purpose_fallback = "Please consult your doctor for details."

        details.append({
            "index": idx,
            "drug_name": name,
            "generic_name": med.get("generic_name") or (info.get("generic", name) if info else name),
            "drug_class": info.get("class", "Pharmaceutical") if info else "Pharmaceutical",
            "brand_alternatives": med.get("brand_alternatives") or (info.get("brands", []) if info else []),
            "dosage": f"{dosage.get('amount', '')} {dosage.get('unit', '')}".strip(),
            "frequency": freq_val,
            "frequency_expanded": freq_expanded,
            "duration": f"{dur.get('value', '')} {dur.get('unit', '')}".strip() if dur else "",
            "timing_instruction": TIMING_LABELS.get(info.get("timing", "any"), "With or without food") if info else "As prescribed",
            "purpose": med.get("purpose") or purpose_fallback,
            "precautions": med.get("precautions") or (info.get("precautions", []) if info else []),
            "side_effects": med.get("side_effects") or (info.get("side_effects", []) if info else []),
            "confidence": med.get("drug", {}).get("confidence", 0.0),
            "contents": med.get("contents", ""),
            "red_flags": med.get("red_flags", [])
        })
    return details


def generate_analysis_report(
    medications: List[Dict],
    prescription_id: str,
    processing_time_sec: float = 0.0,
    condition_guess: str = ""
) -> Dict[str, Any]:
    """Generates a structured report from extracted medications."""
    report_id = f"RPT-{prescription_id.upper()}"
    now = datetime.now()

    # Determine treatment duration from medications
    max_days = 0
    for med in medications:
        dur = med.get("duration", {})
        try:
            val = int(dur.get("value", 0))
            unit = (dur.get("unit") or "").lower()
            if "week" in unit:
                val *= 7
            elif "month" in unit:
                val *= 30
            max_days = max(max_days, val)
        except (ValueError, TypeError):
            pass

    # Determine prescription complexity
    n = len(medications)
    complexity = "Low" if n <= 2 else ("Medium" if n <= 4 else "High")

    # Detect possible antibiotic (for prescription type)
    has_antibiotic = any(
        _lookup_drug(m.get("drug", {}).get("name", "")) and
        (_lookup_drug(m.get("drug", {}).get("name", "")) or {}).get("category") == "antibiotic"
        for m in medications
    )
    prescription_type = "Acute" if has_antibiotic else ("Chronic" if max_days > 30 else "Acute")

    schedule = _build_schedule(medications)
    lifestyle = _collect_lifestyle_advice(medications)
    warnings = _collect_warnings(medications)
    med_details = _build_medication_details(medications)

    # Generic alternatives section
    alternatives = []
    for med in medications:
        name = med.get("drug", {}).get("name", "")
        info = _lookup_drug(name)
        if info and info.get("brands"):
            brands = info["brands"]
            alternatives.append({
                "prescribed": name,
                "generic": info.get("generic", name),
                "alternatives": brands,
                "note": "Therapeutically equivalent — consult your doctor before switching.",
            })

    # Validity
    valid_until = (now + timedelta(days=180)).strftime("%d %B %Y")

    return {
        "report_id": report_id,
        "prescription_id": prescription_id,
        "generated_at": now.isoformat(),
        "generated_date": now.strftime("%d %B %Y, %I:%M %p"),
        "processing_time_sec": round(processing_time_sec, 1),
        "overview": {
            "total_medications": n,
            "treatment_duration_days": max_days if max_days > 0 else None,
            "prescription_type": prescription_type,
            "complexity": complexity,
            "condition_guess": condition_guess,
            "summary": (
                f"Your prescription contains {n} medication{'s' if n != 1 else ''}. "
                + (f"Treatment duration is approximately {max_days} days. " if max_days else "")
                + f"This appears to be a {prescription_type.lower()} prescription with {complexity.lower()} complexity. "
                + (f"Probable Diagnosis: {condition_guess}" if condition_guess else "")
            ),
        },
        "medication_details": med_details,
        "treatment_schedule": {
            "morning_before_breakfast": schedule["morning_before"],
            "morning_after_breakfast": schedule["morning_after"],
            "afternoon_after_lunch": schedule["afternoon"],
            "evening_after_dinner": schedule["evening"],
            "bedtime": schedule["bedtime"],
            "as_needed": schedule["as_needed"],
        },
        "alternatives": alternatives,
        "lifestyle": lifestyle,
        "warnings": warnings,
        "prescription_info": {
            "valid_until": valid_until,
            "pharmacy_checklist": [
                "Verify drug names match prescription exactly",
                "Confirm dosage and quantity",
                "Check expiry dates on all medicines",
                "Ask pharmacist about proper storage",
                "Clarify any doubts about dosage timing",
            ],
        },
        "emergency": {
            "contact_doctor_if": [
                "You develop a severe allergic reaction (rash, swelling, difficulty breathing)",
                "You experience unusual or severe side effects",
                "Symptoms do not improve after the expected time",
                "You accidentally take more than the prescribed dose",
            ],
            "emergency_numbers": {
                "ambulance": "108",
                "poison_control": "1800-11-6117",
                "police": "100",
            },
        },
        "disclaimer": (
            "This analysis is generated by ScriptCare AI and is for informational purposes only. "
            "It does NOT replace professional medical advice, diagnosis, or treatment. "
            "Always follow your doctor's instructions and consult a licensed pharmacist."
        ),
    }
