"""Resume-to-JD fit scoring engine tailored to Gunjan Dhakate's skills & target roles."""

from __future__ import annotations

import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

GUNJAN_SKILLS: dict[str, list[str]] = {
    "python": ["python"],
    "sql": ["sql", "postgresql", "postgres", "sqlite", "cte", "window functions"],
    "pandas": ["pandas", "numpy", "eda", "data preprocessing"],
    "machine learning": ["machine learning", "scikit-learn", "sklearn", "random forest", "xgboost", "adaboost", "roc-auc", "f1"],
    "deep learning / cv": ["deep learning", "tensorflow", "keras", "opencv", "cnn", "densenet201", "resnet50", "computer vision", "transfer learning"],
    "fastapi": ["fastapi", "rest api", "rest apis", "pydantic", "uvicorn"],
    "power bi / analytics": ["power bi", "dax", "star schema", "excel", "hypothesis testing", "statistics", "data storytelling"],
    "genai / rag": ["genai", "generative ai", "rag", "langchain", "llm", "llms", "llama", "groq", "chromadb", "embeddings", "vector", "prompt engineering"],
    "ai automation / n8n": ["n8n", "webhook", "webhooks", "apify", "automation", "workflow", "workflows"],
    "docker / aws / git": ["docker", "aws", "ec2", "s3", "git", "github", "ibm cloud", "watsonx"],
}

GUNJAN_RESUME_SUMMARY = (
    "B.Tech Electronics and Telecommunication Engineering student (2023-2027, CGPA 8.02) with AI/ML and IBM Cloud internships. "
    "Skills: Python, SQL, PostgreSQL, Pandas, Scikit-learn, XGBoost, TensorFlow, Keras, OpenCV, DenseNet201, FastAPI, Power BI, DAX, "
    "Statistics, GenAI, RAG, LangChain, Groq API, LLaMA 3.1, Embeddings, Vector DB, n8n, Apify, Webhooks, Docker, AWS EC2 S3, Git. "
    "Projects: Civic Pulse analytics dashboard, DropoutGuard ML FastAPI service, StudyMate RAG assistant, PlacementPilot n8n job automation, "
    "Sugarcane Leaf Disease Detection DenseNet201 API, SecureLend loan default ML, ShopMind AI recommender."
)

TARGET_TRACK_KEYWORDS = (
    "intern", "internship", "entry", "junior", "fresher", "analyst", "ml", "ai", "data", "genai", "rag", "automation", "python", "vision"
)
SENIOR_PENALTY_PATTERNS = (
    r"\b[4-9]\+\s*years\b",
    r"\b1[0-9]\+\s*years\b",
    r"\bsenior\b",
    r"\bstaff\b",
    r"\bprincipal\b",
    r"\bdirector\b",
    r"\barchitect\b",
)


def _extract_jd_skills(text_lower: str) -> list[str]:
    matched = []
    for canonical, aliases in GUNJAN_SKILLS.items():
        if any(re.search(rf"\b{re.escape(alias)}\b", text_lower) for alias in aliases):
            matched.append(canonical)
    return matched


def score_job_against_resume(title: str, description: str, experience_level: str = "") -> dict:
    """Compute a 0-100 fit score, matched skills, missing skill gaps, and action tier."""
    combined_jd = f"{title}. {experience_level}. {description}".lower()

    matched_skills = _extract_jd_skills(combined_jd)
    # Skill score: hitting 4+ canonical skill clusters from Gunjan's stack = strong coverage
    skill_score = min(1.0, len(matched_skills) / 4.5) * 55.0

    # TF-IDF similarity between Gunjan's profile and JD
    vec = TfidfVectorizer(stop_words="english")
    mat = vec.fit_transform([GUNJAN_RESUME_SUMMARY.lower(), combined_jd])
    sim = float(cosine_similarity(mat[0:1], mat[1:2])[0, 0])
    tfidf_score = min(1.0, sim / 0.35) * 25.0

    # Role & level alignment (0-20 pts)
    level_score = 12.0
    if any(k in combined_jd for k in ("intern", "internship", "entry level", "fresher", "0-1 years", "0-2 years", "junior")):
        level_score += 8.0
    if any(re.search(pat, combined_jd) for pat in SENIOR_PENALTY_PATTERNS):
        level_score -= 18.0
    level_score = max(0.0, min(20.0, level_score))

    total_score = round(min(100.0, max(0.0, skill_score + tfidf_score + level_score)), 1)

    if total_score >= 75:
        tier = "Strong Apply"
    elif total_score >= 58:
        tier = "Good Fit"
    elif total_score >= 40:
        tier = "Stretch"
    else:
        tier = "Skip"

    # Identify common tech keywords present in JD that are outside Gunjan's core stack
    gap_candidates = ["kubernetes", "kafka", "spark", "java", "spring boot", "oracle", "terraform", "c++", "scala", "tableau"]
    missing_gaps = [kw for kw in gap_candidates if re.search(rf"\b{re.escape(kw)}\b", combined_jd)]

    return {
        "fit_score": total_score,
        "match_tier": tier,
        "matched_skills": matched_skills,
        "missing_skills_gap": missing_gaps,
    }
