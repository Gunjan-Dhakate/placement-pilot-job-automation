"""FastAPI webhook & job-tracking server for PlacementPilot."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from db import JobLead, SessionLocal, init_db
from resume_matcher import score_job_against_resume

ALERT_THRESHOLD = float(os.getenv("PLACEMENT_PILOT_ALERT_THRESHOLD", "70.0"))

app = FastAPI(title="PlacementPilot — Automated Job Match & Alert API", version="1.0.0")


class ApifyJobItem(BaseModel):
    title: str
    companyName: str
    location: str = "India"
    jobUrl: str
    experienceLevel: str = ""
    descriptionText: str


class IngestBatchRequest(BaseModel):
    jobs: list[ApifyJobItem]
    alert_threshold: float = Field(default=ALERT_THRESHOLD, ge=0, le=100)


class ScoreJDRequest(BaseModel):
    title: str
    description: str
    experience_level: str = ""


class StatusUpdate(BaseModel):
    status: Literal["New", "Applied", "Interview", "Rejected", "Offer"]


def get_db():
    init_db()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok", "alert_threshold": ALERT_THRESHOLD}


@app.post("/score-jd")
def score_single_jd(payload: ScoreJDRequest):
    return score_job_against_resume(payload.title, payload.description, payload.experience_level)


@app.post("/webhook/ingest-jobs")
def ingest_jobs(payload: IngestBatchRequest, db: Session = Depends(get_db)):
    inserted = 0
    skipped_duplicates = 0
    alerts: list[dict] = []

    for job in payload.jobs:
        existing = db.query(JobLead).filter(JobLead.job_url == job.jobUrl).first()
        if existing:
            skipped_duplicates += 1
            continue

        result = score_job_against_resume(job.title, job.descriptionText, job.experienceLevel)
        should_alert = result["fit_score"] >= payload.alert_threshold

        lead = JobLead(
            title=job.title,
            company_name=job.companyName,
            location=job.location,
            job_url=job.jobUrl,
            experience_level=job.experienceLevel,
            description_text=job.descriptionText,
            fit_score=result["fit_score"],
            match_tier=result["match_tier"],
            matched_skills_json=json.dumps(result["matched_skills"]),
            missing_gaps_json=json.dumps(result["missing_skills_gap"]),
            alert_dispatched=should_alert,
            application_status="New",
        )
        db.add(lead)
        inserted += 1

        if should_alert:
            alerts.append(
                {
                    "title": job.title,
                    "company": job.companyName,
                    "location": job.location,
                    "fit_score": result["fit_score"],
                    "match_tier": result["match_tier"],
                    "matched_skills": result["matched_skills"],
                    "job_url": job.jobUrl,
                }
            )

    db.commit()
    return {
        "inserted": inserted,
        "skipped_duplicates": skipped_duplicates,
        "alerts_triggered": len(alerts),
        "alerts": alerts,
    }


@app.get("/jobs")
def list_jobs(min_score: float = 0.0, status: str | None = None, db: Session = Depends(get_db)):
    q = db.query(JobLead).filter(JobLead.fit_score >= min_score)
    if status:
        q = q.filter(JobLead.application_status == status)
    leads = q.order_by(JobLead.fit_score.desc()).all()
    return [
        {
            "id": l.id,
            "title": l.title,
            "company": l.company_name,
            "location": l.location,
            "fit_score": l.fit_score,
            "match_tier": l.match_tier,
            "matched_skills": json.loads(l.matched_skills_json),
            "missing_gaps": json.loads(l.missing_gaps_json),
            "alert_dispatched": l.alert_dispatched,
            "status": l.application_status,
            "job_url": l.job_url,
        }
        for l in leads
    ]


@app.patch("/jobs/{job_id}/status")
def update_status(job_id: int, payload: StatusUpdate, db: Session = Depends(get_db)):
    lead = db.query(JobLead).filter(JobLead.id == job_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Job lead not found")
    lead.application_status = payload.status
    db.commit()
    return {"id": lead.id, "status": lead.application_status}
