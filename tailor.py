import os
import yaml
from dotenv import load_dotenv
from google import genai

import scorer

load_dotenv()


def load_resume_bullets(path: str = "profile.yaml") -> list[str]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f).get("resume_bullets", [])


def tailor_resume_for_job(
    company: str,
    title: str,
    description: str,
    profile_path: str = "profile.yaml",
) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing in .env")

    bullets = load_resume_bullets(profile_path)
    if not bullets:
        raise RuntimeError("No resume_bullets found in profile.yaml")

    clean_desc = scorer.clean_text(description)[:4000]
    bullets_text = "\n".join(f"- {b}" for b in bullets)

    prompt = f"""You are helping a final-year BTech student tailor their resume for a job application.

Target Role: {title} at {company}
Job Description:
{clean_desc}

Candidate's Existing Resume Bullets:
{bullets_text}

Instructions:
1. Rewrite and reorder the existing bullets to highlight skills and keywords relevant to this job description.
2. Do NOT invent new experience, tools, or metrics the candidate did not list.
3. Keep each bullet concise (1-2 lines, strong action verb).
4. Add a 2-sentence "Why I'm a good fit" note at the end for application forms."""

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text or ""