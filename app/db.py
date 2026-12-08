"""SQLAlchemy database layer for PlacementPilot job leads and alert logs."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "placement_pilot.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB.as_posix()}")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class JobLead(Base):
    __tablename__ = "job_leads"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    company_name = Column(String(160), nullable=False)
    location = Column(String(160), nullable=False)
    job_url = Column(String(500), nullable=False, unique=True, index=True)
    experience_level = Column(String(80), nullable=True)
    description_text = Column(Text, nullable=False)
    fit_score = Column(Float, nullable=False)
    match_tier = Column(String(40), nullable=False)
    matched_skills_json = Column(Text, nullable=False)
    missing_gaps_json = Column(Text, nullable=False)
    alert_dispatched = Column(Boolean, default=False, nullable=False)
    application_status = Column(String(40), default="New", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


def init_db() -> None:
    DEFAULT_DB.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
