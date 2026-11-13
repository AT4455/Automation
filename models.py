import hashlib
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, Integer, String, Text
from database import Base


def make_dedupe_hash(company: str, title: str, location: str) -> str:
    normalized = f"{company.strip().lower()}|{title.strip().lower()}|{location.strip().lower()}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    dedupe_hash = Column(String(64), unique=True, index=True, nullable=False)
    company = Column(String(200), nullable=False)
    title = Column(String(200), nullable=False)
    location = Column(String(200), default="Remote")
    source = Column(String(100), nullable=False)
    url = Column(String(500), nullable=False)
    description = Column(Text, default="")
    match_score = Column(Float, default=0.0)
    status = Column(String(50), default="Queued")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class AlertLog(Base):
    __tablename__ = "alert_logs"

    job_id = Column(Integer, primary_key=True)
    sent_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))