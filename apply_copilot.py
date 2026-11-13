import os
import sys
import yaml
from playwright.sync_api import sync_playwright

import models
from database import SessionLocal


def load_applicant(path: str = "profile.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f).get("applicant", {})


def try_fill(page, selectors: list[str], value: str):
    if not value:
        return
    for sel in selectors:
        locator = page.locator(sel).first
        if locator.count() > 0 and locator.is_visible():
            locator.fill(value)
            return


def try_upload_resume(page, resume_path: str):
    if not resume_path or not os.path.exists(resume_path):
        return
    file_input = page.locator('input[type="file"]').first
    if file_input.count() > 0:
        file_input.set_input_files(resume_path)


def get_next_queued_job(db, job_id: int | None = None):
    if job_id is not None:
        return db.query(models.Job).filter(models.Job.id == job_id).first()
    return (
        db.query(models.Job)
        .filter(models.Job.status == "Queued")
        .order_by(models.Job.match_score.desc(), models.Job.id.desc())
        .first()
    )


def run(job_id: int | None = None):
    applicant = load_applicant()
    db = SessionLocal()

    try:
        job = get_next_queued_job(db, job_id)
        if not job:
            print("No queued jobs found in jobs.db.")
            return

        print(f"\nOpening [{job.id}] {job.company} - {job.title} (Score: {job.match_score})")
        print(f"URL: {job.url}\n")

        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(headless=False)
            except Exception:
                browser = p.webkit.launch(headless=False)

            page = browser.new_page()
            page.goto(job.url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(1500)

            full_name = f"{applicant.get('first_name', '')} {applicant.get('last_name', '')}".strip()

            # Fill standard Greenhouse, Lever, and generic form fields
            try_fill(page, ['input[name="name"]', 'input[autocomplete="name"]'], full_name)
            try_fill(page, ['#first_name', 'input[name*="first_name"]', 'input[autocomplete="given-name"]'], applicant.get("first_name", ""))
            try_fill(page, ['#last_name', 'input[name*="last_name"]', 'input[autocomplete="family-name"]'], applicant.get("last_name", ""))
            try_fill(page, ['#email', 'input[type="email"]', 'input[name="email"]'], applicant.get("email", ""))
            try_fill(page, ['#phone', 'input[type="tel"]', 'input[name="phone"]'], applicant.get("phone", ""))
            try_fill(page, ['input[name*="linkedin"]', 'input[placeholder*="LinkedIn"]'], applicant.get("linkedin", ""))
            try_fill(page, ['input[name*="github"]', 'input[placeholder*="GitHub"]'], applicant.get("github", ""))
            try_upload_resume(page, applicant.get("resume_path", ""))

            print("Auto-fill complete. Review the browser window, answer any custom questions, and submit manually.")
            choice = input("Mark this job as [a]pplied, [s]kipped, or [q]uit without changing status? (a/s/q): ").strip().lower()

            if choice == "a":
                job.status = "Applied"
                db.commit()
                print(f"Marked job {job.id} as Applied.")
            elif choice == "s":
                job.status = "Skipped"
                db.commit()
                print(f"Marked job {job.id} as Skipped.")
            else:
                print("Left status as Queued.")

            browser.close()
    finally:
        db.close()


if __name__ == "__main__":
    target_id = int(sys.argv[1]) if len(sys.argv) > 1 else None
    run(target_id)