import html
import re
import yaml
from sqlalchemy.orm import Session
import models


def load_profile(path: str = "profile.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def clean_text(raw: str) -> str:
    unescaped = html.unescape(raw or "")
    return re.sub(r"<[^>]+>", " ", unescaped).lower()


def is_senior_or_ineligible(title: str, description: str, profile: dict) -> bool:
    title_lower = title.lower()
    for kw in profile.get("excluded_title_keywords", []):
        if re.search(rf"\b{re.escape(kw.lower())}\b", title_lower):
            return True

    max_years = profile.get("max_experience_years", 1)
    desc_clean = clean_text(description)
    for match in re.finditer(r"(\d+)\s*\+?\s*(?:to\s*\d+\s*)?years?\s+(?:of\s+)?experience", desc_clean):
        if int(match.group(1)) > max_years:
            return True

    return False


def score_job(title: str, location: str, description: str, profile: dict) -> float:
    title_lower = title.lower()
    loc_lower = (location or "").lower()
    full_text = f"{title_lower} {clean_text(description)}"

    role_score = 30.0 if any(r.lower() in title_lower for r in profile.get("target_roles", [])) else 0.0

    skills = profile.get("skills", [])
    matched_skills = sum(1 for s in skills if s.lower() in full_text)
    skill_score = (matched_skills / len(skills) * 50.0) if skills else 0.0

    loc_score = 20.0 if any(loc.lower() in loc_lower for loc in profile.get("preferred_locations", [])) else 0.0

    return round(role_score + skill_score + loc_score, 1)


def score_all_jobs(db: Session, profile_path: str = "profile.yaml") -> dict:
    profile = load_profile(profile_path)
    jobs = db.query(models.Job).filter(models.Job.status.in_(["Queued", "Filtered"])).all()

    scored = 0
    filtered_out = 0
    high_matches = 0

    for job in jobs:
        if is_senior_or_ineligible(job.title, job.description, profile):
            job.match_score = 0.0
            job.status = "Filtered"
            filtered_out += 1
        else:
            job.match_score = score_job(job.title, job.location, job.description, profile)
            job.status = "Queued"
            scored += 1
            if job.match_score >= 60.0:
                high_matches += 1

    db.commit()
    return {"scored": scored, "filtered_out": filtered_out, "high_matches": high_matches}