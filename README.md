# Job Search & Application Copilot

An automated job discovery, fresher-role scoring, resume bullet tailoring, and form auto-fill system built for new-grad Software Engineering, AI/ML, and Data Analyst job hunting.

## Features

- **Multi-ATS Job Collector (`collector.py`)**: Fetches live openings from public, keyless [Greenhouse](https://docs.greenhouse.io/job-board.html), [Lever](https://github.com/lever/postings-api), and [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) job board APIs.
- **Deduplicated Storage (`database.py`, `models.py`)**: Stores normalized listings in SQLite (`jobs.db`) locally or PostgreSQL in the cloud via `DATABASE_URL`, using a SHA-256 hash of `(company, title, location)` to ignore cross-board reposts.
- **Fresher Filter & Skill Scorer (`scorer.py`)**: Strips HTML from job descriptions, filters out senior and multi-year roles (`> 1` year experience), and scores remaining openings from `0` to `100` against `profile.yaml`.
- **AI Resume Bullet Tailor (`tailor.py`)**: Rewrites and reorders your existing resume bullets for a target job description using the [Google Gen AI SDK](https://googleapis.github.io/python-genai/) (`gemini-2.5-flash`) without inventing unverified experience.
- **Human-in-the-Loop Auto-Fill (`apply_copilot.py`)**: Uses Playwright to open queued job URLs in a visible browser, auto-fill standard contact fields and upload your resume PDF, and pause for manual review before submission.
- **Dashboard & REST API (`app.py`, `main.py`)**: FastAPI backend with Swagger UI (`/docs`) paired with a Streamlit dashboard to trigger collection, filter matches, generate tailored bullets, launch Playwright, and track statuses (`Queued`, `Applied`, `OA`, `Interview`, `Rejected`).
- **24/7 Cloud Alerts & Scheduling (`worker.py`, `.github/workflows/job_alerts.yml`)**: Runs every 4 hours on GitHub Actions (or daily via `run_once.bat` on Windows Task Scheduler) and sends new high-scoring matches to Telegram.

## Project Structure

| File | Purpose |
| :--- | :--- |
| `main.py` | FastAPI backend (`/jobs`, `/collect`, `/score`, `/jobs/{id}/status`, `/jobs/{id}/tailor`) |
| `app.py` | Streamlit dashboard for filtering, tailoring, launching Playwright, and updating statuses |
| `collector.py` | Public ATS API clients for Greenhouse, Lever, and Ashby + batch deduplication |
| `scorer.py` | HTML cleaner, senior-role filter, and 0–100 skill/location scorer |
| `tailor.py` | Gemini API (`gemini-2.5-flash`) resume bullet tailoring module |
| `apply_copilot.py` | Headed Playwright form auto-fill script with terminal review gate |
| `worker.py` | Scheduled collection, scoring, and Telegram alert worker |
| `database.py` | SQLAlchemy engine supporting SQLite locally and PostgreSQL via `DATABASE_URL` |
| `models.py` | `Job` and `AlertLog` ORM models |
| `profile.example.yaml` | Sanitized template for target roles, skills, locations, applicant details, and ATS boards |
| `.github/workflows/job_alerts.yml` | GitHub Actions workflow running `worker.py --once` every 4 hours |
| `run_once.bat` | Windows Task Scheduler wrapper for `python worker.py --once` |

## Local Setup (Windows)

### 1. Create a virtual environment and install dependencies

```powershell
python -m venv venv
(Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned) ; (& .\venv\Scripts\Activate.ps1)
pip install -r requirements.txt
pip install playwright
playwright install
```

### 2. Configure `.env` and `profile.yaml`

Copy `profile.example.yaml` to `profile.yaml` and fill in your skills, applicant details, resume PDF path, resume bullets, and target boards. Then create a `.env` file in the project root:

```env
# Required for resume tailoring in tailor.py
GEMINI_API_KEY=your_gemini_api_key

# Optional: leave unset to use local SQLite (jobs.db)
# DATABASE_URL=postgresql://user:password@host:5432/dbname

# Optional: for Telegram alerts in worker.py
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

## Running the App

Open two terminals with `(venv)` active:

```powershell
# Terminal 1: FastAPI backend (http://127.0.0.1:8000/docs)
uvicorn main:app --reload

# Terminal 2: Streamlit dashboard (http://localhost:8501)
python -m streamlit run app.py
```

To run the Playwright auto-fill copilot directly from the CLI for the top-scoring queued job (or a specific job ID):

```powershell
python apply_copilot.py
python apply_copilot.py 12
```

## Scheduling & 24/7 Cloud Alerts

- **GitHub Actions**: Add `DATABASE_URL`, `TELEGRAM_BOT_TOKEN`, and `TELEGRAM_CHAT_ID` to **Settings -> Secrets and variables -> Actions** so `.github/workflows/job_alerts.yml` runs `worker.py --once` every 4 hours even when your PC is off.
- **Windows Task Scheduler**: Schedule `run_once.bat` daily with `schtasks /Create /SC DAILY /ST 08:00 /TN "JobCopilotCollect" /TR "C:\Automation\run_once.bat" /F`.