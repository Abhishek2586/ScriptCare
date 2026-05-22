"""
crud.py  –  ScriptCare
Database read/write operations (Create, Read, Update, Delete).
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from .database import Medication, Prescription, User


# ── Write ──────────────────────────────────────────────────────────────────────
def save_prescription(
    db: Session,
    report_id: str,
    filename: str,
    pipeline_status: str,
    result: Dict[str, Any],
    user_id: Optional[int] = None,
) -> Prescription:
    """Save a prescription analysis result to the database."""
    detections  = result.get("detections", [])
    medications = result.get("medications", [])

    # Upsert: if report_id already exists, update it
    existing = db.query(Prescription).filter(Prescription.report_id == report_id).first()
    if existing:
        record = existing
    else:
        record = Prescription(report_id=report_id)
        db.add(record)

    record.filename        = filename
    record.upload_time     = datetime.utcnow()
    record.pipeline_status = pipeline_status
    record.num_detections  = len(detections)
    record.num_medications = len(medications)
    record.user_id         = user_id
    record.result_json     = json.dumps(result)

    db.flush()

    # Delete old medication rows for this report (to avoid duplicates on re-analyze)
    db.query(Medication).filter(Medication.report_id == report_id).delete()

    # Insert medication rows
    for med in medications:
        drug  = med.get("drug", {})
        dose  = med.get("dosage", {})
        freq  = med.get("frequency", {})
        dur   = med.get("duration", {})
        db.add(Medication(
            report_id          = report_id,
            drug_name          = drug.get("name", ""),
            drug_confidence    = float(drug.get("confidence", 0.0)),
            dosage_amount      = dose.get("amount", ""),
            dosage_unit        = dose.get("unit", ""),
            frequency_value    = freq.get("value", ""),
            frequency_expanded = freq.get("expanded", ""),
            duration_value     = dur.get("value", ""),
            duration_unit      = dur.get("unit", ""),
            intake_instruction = med.get("intake_instruction", ""),
            purpose            = med.get("purpose", ""),
            alternatives_json  = json.dumps(med.get("alternatives", [])),
        ))

    db.commit()
    db.refresh(record)
    return record


# ── Read ───────────────────────────────────────────────────────────────────────
def get_all_prescriptions(
    db: Session, user_id: int, skip: int = 0, limit: int = 50
) -> List[Dict[str, Any]]:
    """Return list of prescription summaries (newest first)."""
    rows = (
        db.query(Prescription)
        .filter(Prescription.user_id == user_id)
        .order_by(Prescription.upload_time.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [_prescription_to_dict(r) for r in rows]


def get_prescription_by_id(db: Session, report_id: str, user_id: int) -> Optional[Dict[str, Any]]:
    """Return full prescription result by report_id."""
    row = db.query(Prescription).filter(Prescription.report_id == report_id, Prescription.user_id == user_id).first()
    if not row:
        return None
    result = _prescription_to_dict(row)
    # Include full JSON result
    try:
        result["full_result"] = json.loads(row.result_json)
    except Exception:
        result["full_result"] = {}
    return result


def delete_prescription(db: Session, report_id: str, user_id: int) -> bool:
    """Delete a prescription and its medications. Returns True if found."""
    row = db.query(Prescription).filter(Prescription.report_id == report_id, Prescription.user_id == user_id).first()
    if not row:
        return False
    db.query(Medication).filter(Medication.report_id == report_id).delete()
    db.delete(row)
    db.commit()
    return True


# ── Helpers ────────────────────────────────────────────────────────────────────
def _prescription_to_dict(row: Prescription) -> Dict[str, Any]:
    condition_guess = ""
    try:
        if row.result_json:
            res = json.loads(row.result_json)
            condition_guess = res.get("condition_guess", "")
    except Exception:
        pass

    return {
        "id":              row.id,
        "report_id":       row.report_id,
        "filename":        row.filename,
        "upload_time":     row.upload_time.isoformat() + "Z" if row.upload_time else None,
        "pipeline_status": row.pipeline_status,
        "num_detections":  row.num_detections,
        "num_medications": row.num_medications,
        "condition_guess": condition_guess,
    }


# ── Users ──────────────────────────────────────────────────────────────────────
def get_user_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()


def create_user(db: Session, username: str, hashed_password: str) -> User:
    db_user = User(username=username, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user
