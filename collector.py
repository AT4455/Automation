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


def save_jobs(db: Session, jobs: list[dict]) -> dict:
    existing_hashes = {row[0] for row in db.query(models.Job)}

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