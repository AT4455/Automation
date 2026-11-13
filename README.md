# Job Search & Application Copilot

An automated job discovery, fresher-role scoring, resume bullet tailoring, and form auto-fill system built for new-grad Software Engineering, AI/ML, and Data Analyst job hunting.

## Features

- **Multi-ATS Job Collector (`collector.py`)**: Fetches live openings from public, keyless [Greenhouse](https://docs.greenhouse.io/job-board.html), [Lever](https://github.com/lever/postings-api), and [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) job board APIs.
- **Deduplicated Storage (`database.py`, `models.py`)**: Stores normalized listings in SQLite (`jobs.db`) locally or PostgreSQL in the cloud via `DATABASE_URL`, using a SHA-256 hash of `(company, title, location)` to ignore cross-board reposts.
- **Fresher Filter & Skill Scorer (`scorer.py`)**: Strips HTML from job descriptions, filters out senior and multi-year roles (`> 1` year experience), and scores remaining openings from `0` to `100` against `profile.yaml`.
- **Offline Resume Bullet Tailor (`tailor.py`)**: Rewrites and reorders your existing resume bullets for a target job description using a local [Ollama](https://ollama.com/) model (`llama3.2`)—keeping personal data offline.
- **Human-in-the-Loop Auto-Fill (`apply_copilot.py`)**: Uses Playwright to open queued job URLs in a visible browser, auto-fill standard contact fields and upload your resume PDF, and pause for manual review before submission.
- **Dashboard & REST API (`app.py`, `main.py`)**: FastAPI backend with Swagger UI (`/docs`) paired with a Streamlit dashboard to trigger collection, filter matches, generate tailored bullets, launch Playwright, and track statuses (`Queued`, `Applied`, `OA`, `Interview`, `Rejected`).
- **Scheduled Runs & Alerts (`worker.py`, `run_once.bat`)**: Supports daily Windows Task Scheduler runs (`--once`) or a 24/7 loop with Telegram alerts tracked via `alert_logs`.

## Project Structure

| File | Purpose |
| :--- | :--- |
| `main.py` | FastAPI backend (`/jobs`, `/collect`, `/score`, `/jobs/{id}/status`, `/jobs/{id}/tailor`) |
| `app.py` | Streamlit dashboard for filtering, tailoring, launching Playwright, and updating statuses |
| `collector.py` | Public ATS API clients for Greenhouse, Lever, and Ashby + batch deduplication |
| `scorer.py` | HTML cleaner, senior-role filter, and 0–100 skill/location scorer |
| `tailor.py` | Local Ollama (`llama3.2`) resume bullet tailoring module |
| `apply_copilot.py` | Headed Playwright form auto-fill script with terminal review gate |
| `worker.py` | Scheduled collection, scoring, and Telegram alert worker |
| `database.py` | SQLAlchemy engine supporting SQLite locally and PostgreSQL via `DATABASE_URL` |
| `models.py` | `Job` and `AlertLog` ORM models |
| `profile.yaml` | Target roles, skills, locations, applicant details, resume bullets, and ATS boards |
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

### 2. Configure `.env`

Create a `.env` file in the project root:

```env
# Optional: leave unset to use local SQLite (jobs.db)
# DATABASE_URL=postgresql://user:password@host:5432/dbname

# Optional: for Telegram alerts in worker.py
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

### 3. Configure `profile.yaml` and Ollama

- Update `profile.yaml` with your `skills`, `preferred_locations`, `applicant` contact details, `resume_path`, `resume_bullets`, and target `boards`.
- Install [Ollama](https://ollama.com/) and pull the model used by `tailor.py`:

```powershell
ollama pull llama3.2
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

## Scheduling & Cloud Notes

- **Windows Task Scheduler**: Schedule `run_once.bat` daily with `schtasks /Create /SC DAILY /ST 08:00 /TN "JobCopilotCollect" /TR "C:\Automation\run_once.bat" /F`.
- **Cloud Hosting**: Set `DATABASE_URL` to a managed PostgreSQL instance and run `app.py`, `worker.py`, and optionally `main.py` as separate services, keeping `apply_copilot.py` on your local machine for browser review.
