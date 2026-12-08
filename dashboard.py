"""Interactive Streamlit Job Match & Application Tracker Dashboard for PlacementPilot."""

import json
from pathlib import Path
import sys
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from app.db import JobLead, SessionLocal, init_db
from resume_matcher import score_job_against_resume

st.set_page_config(page_title="PlacementPilot — Job Tracker", layout="wide")
st.title("PlacementPilot — Automated Job Match & Application Tracker")

init_db()
with SessionLocal() as db:
    leads = db.query(JobLead).order_by(JobLead.fit_score.desc()).all()

if leads:
    df = pd.DataFrame([
        {
            "ID": l.id, "Title": l.title, "Company": l.company_name, "Location": l.location,
            "Fit Score": l.fit_score, "Tier": l.match_tier,
            "Matched Skills": ", ".join(json.loads(l.matched_skills_json)),
            "Alert Sent": l.alert_dispatched, "Status": l.application_status, "URL": l.job_url,
        }
        for l in leads
    ])
    c1, c2, c3 = st.columns(3)
    c1.metric("Tracked Leads", len(df))
    c2.metric("Strong Apply / Good Fit", int((df["Fit Score"] >= 58).sum()))
    c3.metric("Top Fit Score", float(df["Fit Score"].max()))
    st.dataframe(df, use_container_width=True)
else:
    st.warning("No job leads ingested yet. Run `python src/run_demo.py` to populate sample Apify leads.")

st.subheader("Score Any New Job Description Live")
title_in = st.text_input("Job Title", "Data Analyst Intern")
exp_in = st.text_input("Experience Level", "Internship")
jd_in = st.text_area("Paste Job Description", "Looking for a Data Analyst Intern with Python, SQL, Pandas, Power BI, and Statistics experience.")
if st.button("Score Job Fit", type="primary"):
    res = score_job_against_resume(title_in, jd_in, exp_in)
    st.metric("Resume Fit Score", f"{res['fit_score']} / 100", delta=res["match_tier"])
    st.write("**Matched Skills:**", ", ".join(res["matched_skills"]) or "None")
    st.write("**Missing Skill Gaps:**", ", ".join(res["missing_skills_gap"]) or "None")
