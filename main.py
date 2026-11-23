import os
from typing import List, Literal, Optional
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session
from filters import is_fresher_job, is_india_or_remote_job

import collector
import models
import tailor
from database import Base, engine, get_db
from filters import is_fresher_job

load_dotenv()
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Job Search Copilot")


def _get_field(job, key: str) -> str:
    if isinstance(job, dict):
        return str(job.get(key, "") or "")
    return str(getattr(job, key, "") or "")


class JobCreate(BaseModel):
    company: str
    title: str
    location: str = "Remote"
    source: str
    url: str
    description: str = ""
    match_score: float = 0.0


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company: str
    title: str
    location: str
    source: str
    url: str
    match_score: float
    status: str


class CollectRequest(BaseModel):
    greenhouse_boards: List[str] = ["stripe", "gitlab"]
    lever_companies: List[str] = ["paytm"]
    ashby_boards: List[str] = ["linear", "posthog"]


AllowedStatus = Literal[
    "Queued",
    "Filtered",
    "Skipped",
    "Applied",
    "OA",
    "Interview",
    "Rejected",
]


class StatusUpdate(BaseModel):
    status: AllowedStatus


@app.get("/")
def root():
    return {"message": "Hello World"}


@app.post("/jobs")
def create_job(job: JobCreate, db: Session = Depends(get_db)):
    if not is_fresher_job(job.title, job.description):
        return {"action": "skipped", "reason": "experience_required"}

    dedupe_hash = models.make_dedupe_hash(job.company, job.title, job.location)
    existing = db.query(models.Job).filter(models.Job.dedupe_hash == dedupe_hash).first()

    if existing:
        return {"action": "skipped", "reason": "duplicate", "job_id": existing.id}

    new_job = models.Job(
        dedupe_hash=dedupe_hash,
        company=job.company,
        title=job.title,
        location=job.location,
        source=job.source,
        url=job.url,
        description=job.description,
        match_score=job.match_score,
    )
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    return {"action": "created", "job_id": new_job.id}


@app.get("/jobs", response_model=List[JobOut])
def list_jobs(status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(models.Job)
    if status:
        query = query.filter(models.Job.status == status)
    return query.order_by(models.Job.match_score.desc(), models.Job.id.desc()).all()


@app.post("/collect")
def collect_jobs(payload: CollectRequest, db: Session = Depends(get_db)):
    collected = []
    errors = []

    for token in payload.greenhouse_boards:
        try:
            collected.extend(collector.fetch_greenhouse_jobs(token))
        except Exception as exc:
            errors.append({"source": "greenhouse", "board": token, "error": str(exc)})

    for slug in payload.lever_companies:
        try:
            collected.extend(collector.fetch_lever_jobs(slug))
        except Exception as exc:
            errors.append({"source": "lever", "company": slug, "error": str(exc)})

    for board in payload.ashby_boards:
        try:
            collected.extend(collector.fetch_ashby_jobs(board))
        except Exception as exc:
            errors.append({"source": "ashby", "board": board, "error": str(exc)})

    # Filter out experience-only jobs before saving to jobs.db
    fresher_jobs = [
        job for job in collected
        if is_fresher_job(_get_field(job, "title"), _get_field(job, "description"))
    ]

    stats = collector.save_jobs(db, fresher_jobs)
    return {
        **stats,
        "total_fetched": len(collected),
        "fresher_kept": len(fresher_jobs),
        "experience_filtered_out": len(collected) - len(fresher_jobs),
        "errors": errors,
    }
    fresher_jobs = [
        job for job in collected
        if is_fresher_job(_get_field(job, "title"), _get_field(job, "description"))
        and is_india_or_remote_job(_get_field(job, "location"))
    ]

@app.patch("/jobs/{job_id}/status", response_model=JobOut)
def update_job_status(job_id: int, payload: StatusUpdate, db: Session = Depends(get_db)):
    job = db.query(models.Job).filter(models.Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job.status = payload.status
    db.commit()
    db.refresh(job)
    return job


@app.post("/jobs/{job_id}/tailor")
def tailor_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(models.Job).filter(models.Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    try:
        tailored_text = tailor.tailor_resume_for_job(
            company=job.company,
            title=job.title,
            description=job.description,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return {
        "job_id": job.id,
        "company": job.company,
        "title": job.title,
        "tailored_output": tailored_text,
    }