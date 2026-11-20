import html
import re
import subprocess
import sys
import streamlit as st

import collector
import models
import scorer
import tailor
from database import SessionLocal
from database import Base, SessionLocal, engine

STATUS_OPTIONS = [
    "Queued",
    "Applied",
    "OA",
    "Interview",
    "Rejected",
    "Skipped",
    "Filtered",
]

st.set_page_config(page_title="Job Search Copilot", layout="wide")
st.title("Job Search Copilot")
Base.metadata.create_all(bind=engine)
st.session_state.setdefault("tailored_cache", {})


def strip_html(raw: str) -> str:
    text = html.unescape(raw or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


db = SessionLocal()
try:
    all_jobs = db.query(models.Job).all()

    # Top summary metrics
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Jobs", len(all_jobs))
    c2.metric("Queued", sum(1 for j in all_jobs if j.status == "Queued"))
    c3.metric("Applied", sum(1 for j in all_jobs if j.status == "Applied"))
    c4.metric("OA / Interview", sum(1 for j in all_jobs if j.status in {"OA", "Interview"}))

    # Sidebar filters and actions
    with st.sidebar:
        st.header("Filters")
        selected_statuses = st.multiselect(
            "Status",
            options=STATUS_OPTIONS,
            default=["Queued", "Applied", "OA", "Interview"],
        )
        min_score = st.slider("Minimum Match Score", min_value=0, max_value=100, value=0, step=5)
        search_query = st.text_input("Search company, title, or location").strip().lower()

        st.divider()
        if st.button("Collect & Score Now", use_container_width=True):
            with st.spinner("Collecting and scoring jobs..."):
                profile = scorer.load_profile("profile.yaml")
                boards = profile.get("boards", {})
                collected = []
                errors = []

                for token in boards.get("greenhouse", []):
                    try:
                        collected.extend(collector.fetch_greenhouse_jobs(token))
                    except Exception as exc:
                        errors.append(f"Greenhouse ({token}): {exc}")

                for slug in boards.get("lever", []):
                    try:
                        collected.extend(collector.fetch_lever_jobs(slug))
                    except Exception as exc:
                        errors.append(f"Lever ({slug}): {exc}")

                for board in boards.get("ashby", []):
                    try:
                        collected.extend(collector.fetch_ashby_jobs(board))
                    except Exception as exc:
                        errors.append(f"Ashby ({board}): {exc}")

                save_stats = collector.save_jobs(db, collected)
                score_stats = scorer.score_all_jobs(db)
                st.toast(
                    f"Added {save_stats['inserted']} new jobs · {score_stats['high_matches']} high matches."
                )
                if errors:
                    st.warning("Some boards failed:\n" + "\n".join(errors))
                else:
                    st.rerun()

        if st.button("Re-score Queued Jobs", use_container_width=True):
            stats = scorer.score_all_jobs(db)
            st.success(f"Scored {stats['scored']} jobs ({stats['high_matches']} high matches).")
            st.rerun()

    # Filter and sort jobs
    filtered = [
        j
        for j in all_jobs
        if j.status in selected_statuses
        and j.match_score >= min_score
        and (
            not search_query
            or search_query in j.company.lower()
            or search_query in j.title.lower()
            or search_query in (j.location or "").lower()
        )
    ]
    filtered.sort(key=lambda j: (j.match_score, j.id), reverse=True)

    st.subheader(f"Showing {len(filtered)} jobs")

    for job in filtered:
        with st.container(border=True):
            left, mid, right = st.columns([4, 2, 2])

            with left:
                st.markdown(f"**{job.title}** — {job.company}")
                st.caption(f"{job.location} · Source: `{job.source}` · ID: `{job.id}`")

            with mid:
                st.metric("Match", f"{job.match_score:.0f}%")

            with right:
                st.link_button("Open Application", job.url, use_container_width=True)
                if st.button("Tailor Resume", key=f"tailor_{job.id}", use_container_width=True):
                    with st.spinner("Tailoring bullets..."):
                        try:
                            st.session_state["tailored_cache"][job.id] = tailor.tailor_resume_for_job(
                                company=job.company,
                                title=job.title,
                                description=job.description,
                            )
                        except Exception as exc:
                            st.error(f"Tailor failed: {exc}")

                if st.button("Auto-Fill (Playwright)", key=f"autofill_{job.id}", use_container_width=True):
                    subprocess.Popen(
                        [sys.executable, "apply_copilot.py", str(job.id)],
                        creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
                    )
                    st.toast(f"Launched Playwright copilot for job {job.id}.")

                new_status = st.selectbox(
                    "Status",
                    options=STATUS_OPTIONS,
                    index=STATUS_OPTIONS.index(job.status) if job.status in STATUS_OPTIONS else 0,
                    key=f"status_{job.id}",
                    label_visibility="collapsed",
                )
                if new_status != job.status:
                    job.status = new_status
                    db.commit()
                    st.rerun()

            if job.id in st.session_state["tailored_cache"]:
                with st.expander("Tailored Resume Bullets (click copy icon on top-right)", expanded=True):
                    st.code(st.session_state["tailored_cache"][job.id], language="markdown")

            if job.description:
                with st.expander("View job description"):
                    st.write(strip_html(job.description)[:2000])
finally:
    db.close()