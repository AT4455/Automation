MATCHING_PROMPT = """
You are a strict fresher-only job filter for a final-year B.Tech CS student (0 years full-time experience).

Candidate Tracks & Core Skills:
- AI/ML: Python, Machine Learning, Deep Learning, LLMs, RAG, Gemini API, AI Agents, scikit-learn, Data Quality.
- Data Analysis: SQL, PostgreSQL, Pandas, NumPy, EDA, Outlier Detection, Dashboards.
- Software Engineering: Python, Java, DSA, OOP, SQLAlchemy, MongoDB, REST APIs, GitHub Actions, DBMS.

Job Title: {job_title}
Job Description: {job_description}

Return ONLY valid JSON:
{{
  "accept_job": <true or false>,
  "match_score": <integer 0-100>,
  "best_track": "<AI/ML | Data Analysis | Software Engineering | Rejected>",
  "experience_required": "<e.g., Fresher / 0-1 yrs / 2+ yrs>",
  "reason": "<1 short sentence>"
}}

STRICT RULES:
1. Set "accept_job": false and "match_score": 0 if the job requires ANY mandatory prior full-time work experience (even 1+ years, 2+ years, or "proven industry experience").
2. ONLY set "accept_job": true for: Freshers, 0 years, 0-1 years, 0-2 years (where 0 is explicitly included), Graduate Engineer Trainee (GET), Trainee, Intern, or 2026/2027 batch roles.
3. Set "accept_job": false for hardware, embedded, IoT, sales, or non-tech roles.
"""