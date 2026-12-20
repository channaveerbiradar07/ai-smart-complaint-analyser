# AI Smart Complaint Analyser 2.0

A complete, production-structured AI-powered Complaint Management System built with **Python**, **Streamlit**, **SQLite**, **Scikit-learn (ML)**, **NLP (VADER + domain signals)**, **Pandas**, and **Plotly**.

---

## Features

1. **Professional Home Page** — Modern blue-and-white interface with live SQLite snapshot metrics (never fake statistics), workflow overview, and category-to-department directory.
2. **Complaint Submission Form** — Full input validation, optional **AI Analysis Preview** before submission, permanent SQLite storage, and instant confirmation receipt with a unique tracking ID (`CMP-YYYYMMDD-XXXXXX`).
3. **AI Complaint Classification** — `TF-IDF (1–2 n-grams) + Logistic Regression` pipeline classifying complaints across 8 domains with calibrated probability distributions.
4. **Sentiment Analysis** — `VADER` sentiment lexicon with complaint-domain calibration and an offline lexical fallback.
5. **Urgency Detection** — Multi-signal urgency scoring (`0–100` / `Low`, `Medium`, `High`, `Critical`) flagging safety hazards, security incidents, service outages, legal cues, financial impact, deadlines, and repeated unresolved issues.
6. **Automatic Priority Assignment** — Composite risk-weighted matrix mapping complaints to `P1 - Critical` (4h SLA), `P2 - High` (12h SLA), `P3 - Medium` (48h SLA), or `P4 - Low` (96h SLA) with transparent rationale.
7. **Department Recommendation** — Primary and backup department routing with cross-domain keyword escalation cues.
8. **Complaint Tracking by Unique ID** — Live status stepper, SLA countdown, latest public update, AI diagnostics, and full public status timeline.
9. **Secure Admin Login** — First-time UI setup (no hardcoded default password!), `PBKDF2-HMAC-SHA256` password hashing with random per-user salt, constant-time comparison, brute-force lockout (5 attempts → 15 min lock), and 60-minute session timeout.
10. **Admin Operations Dashboard** — Multi-facet search and filtering, bulk status updates, detailed complaint editor, internal staff-only notes, delete confirmation, and full audit history.
11. **Complaint Status Management** — Workflow transitions (`Submitted`, `Under Review`, `In Progress`, `Escalated`, `Resolved`, `Closed`, `Rejected`) with automatic SLA/resolution timestamps and department/priority overrides.
12. **Analytics & Graphical Reports** — Interactive Plotly charts (category bar, status donut, sentiment bar, priority bar, volume trend line, department workload, sentiment-vs-urgency scatter, SLA compliance) plus an **AI Model Metrics** tab showing real stratified cross-validation accuracy, F1, and confusion matrix.
13. **CSV Report Export** — Download filtered complaints, all complaints, or aggregated analytics summary as UTF-8 BOM CSV with spreadsheet formula-injection protection.

---

## Project Structure

```text
AI_Smart_Complaint_Analyser/
├── app.py                        # Main Streamlit entry point & sidebar navigation
├── requirements.txt              # Python package dependencies
├── README.md                     # Documentation
├── .gitignore
├── .streamlit/
│   └── config.toml               # Blue & white theme configuration
├── data/
│   └── training_data.csv         # 200 labeled examples (8 categories) for ML training
├── models/                       # Trained joblib model & metrics.json (generated)
├── database/
│   ├── __init__.py
│   └── db.py                     # SQLite schema, CRUD, audit trail & live analytics
├── src/
│   ├── __init__.py
│   ├── config.py                 # Constants, categories, departments, SLA & theme colors
│   ├── train_model.py            # ML training & stratified CV evaluation script
│   ├── nlp_engine.py             # Classification, sentiment, urgency, priority & routing
│   ├── auth.py                   # Secure hashing, login lockout & session validation
│   ├── validators.py             # Input validation & sanitization
│   └── utils.py                  # ID generation, formatting, HTML escape & safe CSV export
├── ui/
│   ├── __init__.py
│   ├── styles.py                 # Custom modern blue & white CSS
│   ├── components.py             # Reusable KPI cards, badges, analysis panel & timeline
│   ├── home.py                   # Home page
│   ├── submit_complaint.py       # Complaint submission & AI preview
│   ├── track_complaint.py        # Public complaint tracker
│   ├── admin_login.py            # First-time setup & admin sign-in
│   └── admin_dashboard.py        # Admin operations, Plotly analytics, model metrics & security
└── tests/
    └── test_app.py               # Automated test suite
```

---

## Setup & Running Locally

### 1. Create a virtual environment and install dependencies

Using Python 3.11 / 3.12 (recommended):

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Or using `uv`:

```bash
uv venv --python 3.12
uv pip install -r requirements.txt
```

### 2. (Optional) Pre-train the ML classifier

The app trains the classifier automatically on first analysis if `models/complaint_classifier.joblib` does not exist yet. To train and inspect metrics ahead of time:

```bash
python src/train_model.py
```

### 3. Run the Streamlit application

```bash
streamlit run app.py
```

Open the URL printed in your terminal (typically `http://localhost:8501`).

### 4. First-Time Admin Access

On first visit to **Admin Portal**, you will be prompted to create your initial superadmin account directly in the UI (or you can pre-seed via environment variables before launching):

```powershell
$env:ADMIN_USERNAME = "admin"
$env:ADMIN_PASSWORD = "YourStrong!Password1"
$env:ADMIN_FULL_NAME = "System Administrator"
streamlit run app.py
```

Password policy: minimum 8 characters with uppercase, lowercase, digit, and special character.

---

## Deploy Free on GitHub + Streamlit Community Cloud

Get a permanent, clickable `https://...streamlit.app` link that opens directly on mobile and PC:

1. Create a new repository on [GitHub](https://github.com/new) (e.g., `ai-smart-complaint-analyser`).
2. Upload the project files (`app.py`, `requirements.txt`, `data/`, `database/`, `src/`, `ui/`, `.streamlit/`, `.python-version`, `README.md`, `models/.gitkeep`). **Do not upload `.venv/`, `*.db`, `*.zip`, or `models/*.joblib`** (the ML classifier trains automatically on first run with Cloud's installed scikit-learn version).
3. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
4. Click **Create app → Yup, I have an app**, select your repo, branch `main`, and main file path **`app.py`**.
5. Click **Deploy!** Share the generated `https://...streamlit.app` link on WhatsApp or anywhere.

> **Admin setup on Cloud:** Visit **Admin Portal** to create your superadmin account in the UI, or add `ADMIN_USERNAME`, `ADMIN_PASSWORD`, and `ADMIN_FULL_NAME` under **App Settings → Secrets**.
> **Note on SQLite in the Cloud:** Streamlit Community Cloud's filesystem is ephemeral, so database records may reset after an app reboot/redeploy. Use the built-in **CSV Export** in the Admin Dashboard to back up data anytime.

---

## Running Automated Tests

```bash
pytest -v
```

---

## Important Integrity Notes

- **Zero fake statistics:** The `complaints` SQLite table starts empty. All KPI cards and Plotly charts reflect real database records exclusively.
- **ML evaluation transparency:** Metrics in the **AI Model Metrics** tab reflect stratified k-fold cross-validation on the offline training file `data/training_data.csv`, not live production traffic.
- **Security:** Passwords are salted and hashed with PBKDF2-HMAC-SHA256 (200,000 iterations), SQL queries use parameterization, dynamic HTML values are escaped, and CSV exports neutralize formula-injection prefixes.
