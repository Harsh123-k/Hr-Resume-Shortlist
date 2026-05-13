import streamlit as st
from groq import Groq
import os
import json
import tempfile
from pathlib import Path
from dotenv import load_dotenv

from utils.resume_parser import extract_resume_text, sanitize_input
from utils.models import CandidateScore
from utils.audit_logger import log_score, get_all_logs
from utils.report_generator import generate_html_report
from agents.jd_parser import parse_jd
from agents.profile_parser import parse_profile
from agents.scoring_agent import score_candidate

load_dotenv()

# ── Page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="HR Shortlisting Agent",
    page_icon="🎯",
    layout="wide"
)

st.title("🎯 HR Resume Shortlisting Agent")
st.caption("AI-powered candidate evaluation | Built with Groq + Streamlit")

# ── API Key check ─────────────────────────────────────────────
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    st.error("⚠️ GROQ_API_KEY not found. Add your key in the `.env` file.")
    st.stop()

client = Groq(api_key=api_key)

# ── Session state ─────────────────────────────────────────────
if "jd_parsed" not in st.session_state:
    st.session_state.jd_parsed = None

if "scores" not in st.session_state:
    st.session_state.scores = []

if "report_path" not in st.session_state:
    st.session_state.report_path = None

# ── Sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.header("📋 How to use")

    st.markdown("""
1. Paste the **Job Description** in Step 1  
2. Upload **resumes** (PDF, DOCX, or TXT) in Step 2  
3. Click **Run Evaluation**  
4. Review scores and apply **overrides** if needed  
5. Download the **HTML report**
""")

    st.divider()

    st.caption("Model: llama3-70b-8192")
    st.caption("Powered by Groq")
    st.caption("All data processed locally. PII masked in logs.")

# ── Tab layout ────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs([
    "📝 Evaluate",
    "📊 Results & Override",
    "🗃️ Audit Log"
])

# ════════════════════════════════════════════════════════════
# TAB 1: EVALUATE
# ════════════════════════════════════════════════════════════
with tab1:

    col1, col2 = st.columns([1, 1], gap="large")

    # ── Job Description ───────────────────────────────────
    with col1:

        st.subheader("Step 1 — Job Description")

        jd_input_method = st.radio(
            "Input method",
            ["Paste text", "Upload .txt file"],
            horizontal=True
        )

        jd_text = ""

        if jd_input_method == "Paste text":

            jd_text = st.text_area(
                "Paste the full job description here",
                height=320,
                placeholder="Job Title: Senior Python Developer..."
            )

        else:

            jd_file = st.file_uploader(
                "Upload JD as .txt",
                type=["txt"]
            )

            if jd_file:
                jd_text = jd_file.read().decode("utf-8")
                st.success(f"Loaded: {jd_file.name}")

        # Sample JD
        if st.button("📂 Load sample JD"):

            sample_path = Path("sample_data/sample_jd.txt")

            if sample_path.exists():
                jd_text = sample_path.read_text()
                st.session_state["sample_jd_loaded"] = jd_text
                st.rerun()

        if "sample_jd_loaded" in st.session_state:
            jd_text = st.session_state["sample_jd_loaded"]

    # ── Resume Upload ─────────────────────────────────────
    with col2:

        st.subheader("Step 2 — Resumes")

        uploaded_files = st.file_uploader(
            "Upload resumes (PDF, DOCX, or TXT)",
            type=["pdf", "docx", "txt"],
            accept_multiple_files=True
        )

        if uploaded_files:
            st.success(f"✅ {len(uploaded_files)} resume(s) uploaded")

            for f in uploaded_files:
                st.markdown(f"- {f.name}")

    st.divider()

    # ── Buttons ───────────────────────────────────────────
    run_col, demo_col = st.columns([1, 1])

    with run_col:

        run_btn = st.button(
            "🚀 Run Evaluation",
            type="primary",
            use_container_width=True,
            disabled=(not jd_text or not uploaded_files)
        )

    with demo_col:

        demo_btn = st.button(
            "🧪 Run Demo (sample data)",
            use_container_width=True
        )

    # ── Demo Mode ─────────────────────────────────────────
    if demo_btn:

        sample_dir = Path("sample_data")

        sample_jd_path = sample_dir / "sample_jd.txt"

        sample_resumes = [
            sample_dir / "resume_arjun_mehta.txt",
            sample_dir / "resume_priya_sharma.txt",
            sample_dir / "resume_rahul_kapoor.txt",
        ]

        if not sample_jd_path.exists():

            st.error("Sample data not found.")

        else:

            with st.spinner("Parsing JD..."):

                jd_raw = sample_jd_path.read_text()

                jd_parsed = parse_jd(jd_raw, client)

                st.session_state.jd_parsed = jd_parsed

            scores = []

            progress = st.progress(
                0,
                text="Evaluating candidates..."
            )

            for i, resume_path in enumerate(sample_resumes):

                if resume_path.exists():

                    with st.spinner(f"Evaluating {resume_path.stem}..."):

                        resume_text = resume_path.read_text()

                        profile = parse_profile(
                            resume_text,
                            resume_path.stem,
                            client
                        )

                        score = score_candidate(
                            jd_parsed,
                            profile,
                            client
                        )

                        scores.append(score)

                        log_score(score.model_dump())

                progress.progress((i + 1) / len(sample_resumes))

            scores.sort(
                key=lambda x: x.weighted_total,
                reverse=True
            )

            st.session_state.scores = scores

            report_path = generate_html_report(
                jd_parsed,
                scores
            )

            st.session_state.report_path = report_path

            st.success(
                "✅ Demo evaluation complete!"
            )

    # ── Real Evaluation ───────────────────────────────────
    if run_btn and jd_text and uploaded_files:

        with st.spinner("Parsing Job Description..."):

            try:

                jd_parsed = parse_jd(jd_text, client)

                st.session_state.jd_parsed = jd_parsed

                st.success(
                    f"JD parsed: {jd_parsed.title}"
                )

            except Exception as e:

                st.error(f"JD parsing failed: {e}")
                st.stop()

        scores = []

        progress = st.progress(
            0,
            text="Evaluating candidates..."
        )

        for i, uploaded_file in enumerate(uploaded_files):

            with st.spinner(f"Evaluating {uploaded_file.name}..."):

                try:

                    suffix = Path(uploaded_file.name).suffix

                    with tempfile.NamedTemporaryFile(
                        delete=False,
                        suffix=suffix
                    ) as tmp:

                        tmp.write(uploaded_file.read())

                        tmp_path = tmp.name

                    if suffix == ".txt":

                        resume_text = Path(tmp_path).read_text()

                    else:

                        resume_text = extract_resume_text(tmp_path)

                    os.unlink(tmp_path)

                    candidate_name = Path(
                        uploaded_file.name
                    ).stem

                    profile = parse_profile(
                        resume_text,
                        candidate_name,
                        client
                    )

                    score = score_candidate(
                        st.session_state.jd_parsed,
                        profile,
                        client
                    )

                    scores.append(score)

                    log_score(score.model_dump())

                except Exception as e:

                    st.warning(
                        f"Could not process {uploaded_file.name}: {e}"
                    )

            progress.progress(
                (i + 1) / len(uploaded_files)
            )

        scores.sort(
            key=lambda x: x.weighted_total,
            reverse=True
        )

        st.session_state.scores = scores

        report_path = generate_html_report(
            st.session_state.jd_parsed,
            scores
        )

        st.session_state.report_path = report_path

        st.success(
            f"✅ Evaluated {len(scores)} candidate(s)"
        )

# ════════════════════════════════════════════════════════════
# TAB 2: RESULTS
# ════════════════════════════════════════════════════════════
with tab2:

    if not st.session_state.scores:

        st.info(
            "No results yet. Run evaluation first."
        )

    else:

        jd = st.session_state.jd_parsed
        scores = st.session_state.scores

        st.subheader(f"Results for: {jd.title}")

        import pandas as pd

        table_data = []

        for i, s in enumerate(scores, 1):

            table_data.append({
                "Rank": i,
                "Candidate": s.candidate_name,
                "Total": f"{s.weighted_total}/10",
                "Decision": s.recommendation
            })

        df = pd.DataFrame(table_data)

        st.dataframe(
            df,
            hide_index=True,
            use_container_width=True
        )

        # Download report
        if (
            st.session_state.report_path
            and Path(st.session_state.report_path).exists()
        ):

            with open(
                st.session_state.report_path,
                "r"
            ) as f:

                html_content = f.read()

            st.download_button(
                "⬇️ Download HTML Report",
                data=html_content,
                file_name="shortlist_report.html",
                mime="text/html",
                type="primary"
            )

# ════════════════════════════════════════════════════════════
# TAB 3: AUDIT LOG
# ════════════════════════════════════════════════════════════
with tab3:

    st.subheader("🗃️ Audit Log")

    logs = get_all_logs()

    if not logs:

        st.info("No audit entries yet.")

    else:

        import pandas as pd

        log_df = pd.DataFrame(
            logs,
            columns=[
                "ID",
                "Timestamp",
                "Candidate",
                "Total",
                "Decision",
                "Scores JSON",
                "Override",
                "Override Reason"
            ]
        )

        log_df = log_df.drop(columns=["Scores JSON"])

        st.dataframe(
            log_df,
            hide_index=True,
            use_container_width=True
        )