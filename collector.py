import httpx
from sqlalchemy.orm import Session
import models


def fetch_greenhouse_jobs(board_token: str) -> list[dict]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true"
    resp = httpx.get(url, timeout=15.0)
    resp.raise_for_status()
    data = resp.json()

    results = []
    for item in data.get("jobs", []):
        loc = (item.get("location") or {}).get("name") or "Remote"
        results.append(
            {
                "company": board_token,
                "title": item.get("title", "").strip(),
                "location": loc.strip(),
                "source": "greenhouse",
                "url": item.get("absolute_url", ""),
                "description": item.get("content", ""),
            }
        )
    return results


def fetch_lever_jobs(company_slug: str) -> list[dict]:
    url = f"https://api.lever.co/v0/postings/{company_slug}?mode=json"
    resp = httpx.get(url, timeout=15.0)
    resp.raise_for_status()
    data = resp.json()

    results = []
    for item in data:
        cats = item.get("categories") or {}
        loc = cats.get("location") or "Remote"
        results.append(
            {
                "company": company_slug,
                "title": item.get("text", "").strip(),
                "location": loc.strip(),
                "source": "lever",
                "url": item.get("hostedUrl", ""),
                "description": item.get("descriptionPlain") or item.get("description", ""),
            }
        )
    return results


def fetch_ashby_jobs(board_name: str) -> list[dict]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{board_name}"
    resp = httpx.get(url, timeout=15.0)
    resp.raise_for_status()
    data = resp.json()

    results = []
    for item in data.get("jobs", []):
        if item.get("isListed") is False:
            continue
        loc = item.get("location") or "Remote"
        results.append(
            {
                "company": board_name,
                "title": item.get("title", "").strip(),
                "location": loc.strip(),
                "source": "ashby",
                "url": item.get("jobUrl") or item.get("applyUrl", ""),
                "description": item.get("descriptionPlain") or item.get("descriptionHtml", ""),
            }
        )
    return results


def save_jobs(db: Session, jobs: list[dict]) -> dict:
    existing_hashes = {row[0] for row in db.query(models.Job.dedupe_hash).all()}
    inserted = 0
    skipped = 0

    for job in jobs:
        if not job["title"] or not job["url"]:
            continue

        dedupe_hash = models.make_dedupe_hash(job["company"], job["title"], job["location"])
        if dedupe_hash in existing_hashes:
            skipped += 1
            continue

        existing_hashes.add(dedupe_hash)
        db.add(
            models.Job(
                dedupe_hash=dedupe_hash,
                company=job["company"],
                title=job["title"],
                location=job["location"],
                source=job["source"],
                url=job["url"],
                description=job["description"],
            )
        )
        inserted += 1

    db.commit()
    return {"inserted": inserted, "skipped": skipped}