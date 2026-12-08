# PlacementPilot — Automated Job Lead Scoring & n8n Alert Pipeline

**Target Roles:** AI Automation Engineer, AI Integration Intern, AI Solutions Engineer  
**Workflow:** Apify LinkedIn Scraper JSON ──▶ FastAPI Webhook ──▶ PostgreSQL/SQLite Tracker ──▶ Resume Fit Scorer ──▶ n8n High-Fit Alerts

## Features
- **Apify LinkedIn Ingestion (`POST /webhook/ingest-jobs`):** Accepts standard Apify job-scraper JSON arrays, deduplicates by URL, and persists leads.
- **Transparent Resume Fit Scorer (`src/resume_matcher.py`):** Evaluates skill overlap, TF-IDF JD similarity, and internship/fresher eligibility against Gunjan Dhakate's resume, outputting a 0–100 score, matched skills, and missing skill gaps.
- **Application Tracker (`GET /jobs`, `PATCH /jobs/{id}/status`):** Tracks applications from `New` -> `Applied` -> `Interview` -> `Offer`.
- **n8n Workflow (`n8n/placement_pilot_workflow.json`):** Import-ready n8n automation triggering Apify, calling FastAPI, and dispatching alerts for `fit_score >= 70`.

## Quickstart
```bash
pip install -r requirements.txt
python src/run_demo.py
uvicorn app.main:app --reload
pytest
```
