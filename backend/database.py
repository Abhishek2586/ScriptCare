"""
database.py  –  ScriptCare
SQLAlchemy models for SQLite (zero-config, file-based).
Switch to PostgreSQL later by just changing DATABASE_URL.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from sqlalchemy import (
    Column, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
)
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# ── DB file lives next to this file ───────────────────────────────────────────
DB_PATH = Path(
    os.environ.get(
        "SCRIPTCARE_DATABASE_PATH",
        str(Path(__file__).parent / "prescriptions.db"),
    )
)
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False, "timeout": 30},  # needed for FastAPI threading
    echo=False,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


# ── Models ─────────────────────────────────────────────────────────────────────
class User(Base):
    """User account for JWT authentication."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(128), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Prescription(Base):
    """One uploaded prescription (parent record)."""
    __tablename__ = "prescriptions"

    id              = Column(Integer, primary_key=True, index=True)
    report_id       = Column(String(16), unique=True, index=True, nullable=False)
    filename        = Column(String(256))
    upload_time     = Column(DateTime, default=datetime.utcnow)
    pipeline_status = Column(String(32), default="pending")
    num_detections  = Column(Integer, default=0)
    num_medications = Column(Integer, default=0)
    user_id         = Column(Integer, ForeignKey("users.id"), index=True, nullable=True)
    # Full JSON blob for easy retrieval
    result_json     = Column(Text, default="{}")


class Medication(Base):
    """One extracted medication from a prescription."""
    __tablename__ = "medications"

    id              = Column(Integer, primary_key=True, index=True)
    report_id       = Column(String(16), index=True, nullable=False)
    drug_name       = Column(String(128), default="")
    drug_confidence = Column(Float, default=0.0)
    dosage_amount   = Column(String(32), default="")
    dosage_unit     = Column(String(16), default="")
    frequency_value = Column(String(64), default="")
    frequency_expanded = Column(String(128), default="")
    duration_value  = Column(String(32), default="")
    duration_unit   = Column(String(32), default="")
    intake_instruction = Column(Text, default="")
    purpose         = Column(Text, default="")
    alternatives_json  = Column(Text, default="[]")  # JSON array


def init_db():
    """Create all tables if they don't exist."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency — yields a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
