# 🎯 HR Resume & LinkedIn Shortlisting Agent

AI-powered candidate evaluation system built with Claude + Streamlit for the AI Enablement Internship.

---

## 🚀 Quick Start (5 minutes)

### 1. Install Python dependencies

```bash
cd hr_agent
pip install -r requirements.txt
```

### 2. Set your API key

```bash
cp .env.example .env
```
Open `.env` and replace `your_anthropic_api_key_here` with your real key from https://console.anthropic.com

### 3. Run the app

```bash
streamlit run app.py
```

The app opens in your browser at `http://localhost:8501`

### 4. Try the demo

Click **🧪 Run Demo (sample data)** in the Evaluate tab — no file uploads needed.

---

## 📁 Project Structure

```
hr_agent/
├── app.py                    ← Main Streamlit UI
├── agents/
│   ├── jd_parser.py          ← Parses job descriptions into structured JSON
│   ├── profile_parser.py     ← Parses resumes/LinkedIn into structured JSON
│   └── scoring_agent.py      ← Applies 5-dimension rubric using Claude
├── utils/
│   ├── models.py             ← Pydantic data models
│   ├── resume_parser.py      ← PDF/DOCX text extraction + PII masking
│   ├── audit_logger.py       ← SQLite audit trail
│   └── report_generator.py  ← HTML report via Jinja2
├── sample_data/              ← Sample JD and 3 test resumes
├── output/                   ← Generated reports (auto-created)
├── .env.example
├── .gitignore
└── requirements.txt
```

---

## 🏗️ Agent Architecture

```
HR uploads JD + Resumes
        │
        ▼
┌─────────────────┐
│   JD Parser     │  Claude extracts: skills, experience, education, domain
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Profile Parser  │  Claude normalises each resume into structured JSON
└────────┬────────┘
         │
         ▼
┌─────────────────────────┐
│  Semantic Matching +    │  Claude scores across 5 dimensions per candidate
│   Scoring Agent         │
└────────┬────────────────┘
         │
         ▼
┌─────────────────┐
│  Rank & Report  │  Sorted by weighted total → HTML/JSON report
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  HR Override    │  HR can adjust any score; change is logged
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Audit Logger   │  SQLite: all scores + overrides + timestamps
└─────────────────┘
```

---

## 📊 Scoring Rubric

| Dimension           | Weight | 0 (Poor)           | 5 (Average)        | 10 (Excellent)           |
|---------------------|--------|--------------------|--------------------|--------------------------|
| Skills Match        | 30%    | <30% skill match   | 50–70% match       | >85% match               |
| Experience Relevance| 25%    | Unrelated domain   | Adjacent domain    | Exact domain & seniority |
| Education & Certs   | 15%    | Below minimum      | Meets minimum      | Exceeds + extra certs    |
| Project Portfolio   | 20%    | No evidence        | 1–2 generic        | Strong relevant portfolio|
| Communication       | 10%    | Poor grammar       | Adequate           | Crisp, structured        |

**Hire threshold:** Weighted total ≥ 6.0 / 10

---

## 🔐 Technical Stack & Decision Log

### LLM: Claude claude-sonnet-4-20250514 (Anthropic)
**Why:** Excellent JSON/structured output mode, strong reasoning for nuanced scoring, 200K context window handles long resumes, cost-effective vs GPT-4o for this use case.

### Agent Framework: Direct API calls (no framework overhead)
**Why:** For a 1-week internship project, LangChain adds complexity without significant benefit. Each agent is a single-purpose function — clean, testable, maintainable. Architecture is ReAct-lite: parse → reason → structured output.

### UI: Streamlit
**Why:** Fastest path from Python logic to interactive web UI. No frontend code needed.

### Storage: SQLite (audit) + local files (reports)
**Why:** Zero infrastructure, runs on a laptop, sufficient for a prototype.

---

## 🛡️ Security Mitigations

| Risk | Mitigation |
|------|-----------|
| **Prompt Injection** | `sanitize_input()` strips known injection patterns before any text reaches Claude. All LLM outputs use structured JSON with Pydantic validation — free-form manipulation is rejected. |
| **PII / Data Privacy** | `mask_pii_for_logs()` replaces emails and phone numbers with `[EMAIL]`/`[PHONE]` before writing to SQLite. Raw resume text is never persisted to disk. |
| **API Key Exposure** | Loaded via `python-dotenv` from `.env`. `.env` is in `.gitignore`. `.env.example` with placeholder is committed instead. |
| **Hallucination** | All LLM outputs are validated by Pydantic models. Invalid JSON or out-of-range scores raise exceptions rather than silently passing. Scores capped 0–10 via `Field(ge=0, le=10)`. |
| **Unauthorised Access** | Local-only Streamlit app — no public endpoint. For production: add `streamlit-authenticator` or OAuth. |

---

## 📦 Input Formats Supported

- **Resumes:** PDF, DOCX, TXT
- **Job Description:** Paste text or upload .txt
- **LinkedIn:** Export your LinkedIn profile as PDF and upload it

---

## 🧪 Testing

Test with the 3 included sample resumes:
- `resume_arjun_mehta.txt` — Strong match (Senior Python Dev, 6 years, AWS certs)
- `resume_priya_sharma.txt` — Partial match (Python Dev, 3 years, no cloud)
- `resume_rahul_kapoor.txt` — No match (Digital Marketing, wrong domain)

Expected outcome: Arjun ranked #1 (Hire), Priya ranked #2 (borderline), Rahul ranked #3 (No Hire).

---

## 📽️ Demo Recording Tips

1. Start with the **Demo button** (no file upload needed)
2. Show the ranked table in Results tab
3. Apply an override on Priya — bump her portfolio score, add a reason
4. Download the HTML report and open it in browser
5. Show the Audit Log tab
