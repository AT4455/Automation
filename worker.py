import os
import sys
import time
import httpx
from dotenv import load_dotenv

import collector
import models
import scorer
from database import Base, SessionLocal, engine
from filters import is_fresher_job, is_india_or_remote_job

load_dotenv()
Base.metadata.create_all(bind=engine)

MIN_ALERT_SCORE = 60.0
INTERVAL_HOURS = 4


def _get_field(item, key: str) -> str:
    if isinstance(item, dict):
        return str(item.get(key) or "")
    return str(getattr(item, key, "") or "")


def send_telegram_message(text: str):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("Telegram credentials missing in .env; skipping alert.")
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    resp = httpx.post(
        url,
        json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
        timeout=15.0,
    )
    resp.raise_for_status()


def run_cycle():
    db = SessionLocal()
    try:
        profile = scorer.load_profile("profile.yaml")
        boards = profile.get("boards", {})

        collected = []
        for token in boards.get("greenhouse", []):
            try:
                collected.extend(collector.fetch_greenhouse_jobs(token))
            except Exception as exc:
                print(f"[Greenhouse:{token}] error: {exc}")

        for slug in boards.get("lever", []):
            try:
                collected.extend(collector.fetch_lever_jobs(slug))
            except Exception as exc:
                print(f"[Lever:{slug}] error: {exc}")

        for board in boards.get("ashby", []):
            try:
                collected.extend(collector.fetch_ashby_jobs(board))
            except Exception as exc:
                print(f"[Ashby:{board}] error: {exc}")

        # Fetch fresher roles from LinkedIn, Indeed, and Google Jobs (Unstop/Naukri)
        try:
            collected.extend(collector.fetch_indian_portal_jobs())
        except Exception as exc:
            print(f"[IndianPortals] error: {exc}")

        # Keep only fresher jobs in India (Bengaluru, Hyderabad, Chennai, etc.) or open Remote
        filtered_jobs = [
            job for job in collected
            if is_fresher_job(_get_field(job, "title"), _get_field(job, "description"))
            and is_india_or_remote_job(_get_field(job, "location"))
        ]
        print(f"Collected {len(collected)} total -> {len(filtered_jobs)} India/Remote fresher jobs.")

        save_stats = collector.save_jobs(db, filtered_jobs)
        score_stats = scorer.score_all_jobs(db)
        print(f"Cycle complete: {save_stats} | {score_stats}")

        already_alerted = {row[0] for row in db.query(models.AlertLog.job_id).all()}
        top_jobs = (
            db.query(models.Job)
            .filter(models.Job.status == "Queued", models.Job.match_score >= MIN_ALERT_SCORE)
            .order_by(models.Job.match_score.desc())
            .all()
        )

        new_matches = [
            j for j in top_jobs
            if j.id not in already_alerted
            and is_fresher_job(j.title, getattr(j, "description", ""))
            and is_india_or_remote_job(j.location)
        ]

        sent = 0
        for job in new_matches[:10]:
            msg = (
                f"New Match ({job.match_score:.0f}%)\n"
                f"{job.title} - {job.company}\n"
                f"Location: {job.location}\n"
                f"Apply: {job.url}"
            )
            send_telegram_message(msg)
            db.add(models.AlertLog(job_id=job.id))
            sent += 1

        db.commit()
        print(f"Sent {sent} Telegram alert(s).")
    finally:
        db.close()


if __name__ == "__main__":
    if "--once" in sys.argv:
        run_cycle()
    else:
        while True:
            run_cycle()
            print(f"Sleeping for {INTERVAL_HOURS} hour(s)...")
            time.sleep(INTERVAL_HOURS * 3600)