"""Run offline demo of PlacementPilot ingestion, resume fit scoring, and alert generation."""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import ApifyJobItem, IngestBatchRequest, get_db, ingest_jobs, list_jobs


def run_demo() -> None:
    jobs_raw = json.loads((ROOT / "data" / "sample_apify_linkedin_jobs.json").read_text(encoding="utf-8"))
    payload = IngestBatchRequest(jobs=[ApifyJobItem(**j) for j in jobs_raw], alert_threshold=70.0)
    db_gen = get_db()
    db = next(db_gen)
    try:
        resp = ingest_jobs(payload, db=db)
        print("Ingest response:", json.dumps(resp, indent=2))
        ranked = list_jobs(db=db)
        print("Ranked jobs:", json.dumps(ranked, indent=2))
    finally:
        db_gen.close()


if __name__ == "__main__":
    run_demo()
