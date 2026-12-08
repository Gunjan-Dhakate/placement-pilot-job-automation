import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import ApifyJobItem, IngestBatchRequest, StatusUpdate, get_db, ingest_jobs, list_jobs, update_status


def test_placement_pilot_scoring_and_deduplication():
    db_file = ROOT / "data" / "placement_pilot.db"
    if db_file.exists():
        db_file.unlink()

    jobs_raw = json.loads((ROOT / "data" / "sample_apify_linkedin_jobs.json").read_text(encoding="utf-8"))
    payload = IngestBatchRequest(jobs=[ApifyJobItem(**j) for j in jobs_raw], alert_threshold=65.0)

    db_gen = get_db()
    db = next(db_gen)
    try:
        d1 = ingest_jobs(payload, db=db)
        assert d1["inserted"] == len(jobs_raw)
        assert d1["alerts_triggered"] >= 4

        d2 = ingest_jobs(payload, db=db)
        assert d2["inserted"] == 0
        assert d2["skipped_duplicates"] == len(jobs_raw)

        listed = list_jobs(db=db)
        assert len(listed) == len(jobs_raw)
        assert listed[-1]["company"] == "LegacyBank Corp"
        assert listed[-1]["match_tier"] == "Skip"

        top_id = listed[0]["id"]
        u_body = update_status(top_id, StatusUpdate(status="Applied"), db=db)
        assert u_body["status"] == "Applied"
    finally:
        db_gen.close()
