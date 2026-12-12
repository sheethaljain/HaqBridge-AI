# HaqBridge AI

**Your Benefits. Your Rights. Your Way Forward.**

*HaqBridge AI – Multimodal Government Benefit Application Debugger*

> **Important Disclaimer:** HaqBridge helps you prepare and understand your application. It does not determine official eligibility or guarantee approval. All built-in schemes and sample documents are fictional prototypes for demonstration purposes.

---

## Problem Statement

Citizens applying for government scholarships, pensions, subsidies, and welfare benefits frequently face application delays or rejections caused by:

- Inconsistent applicant names or spelling variations across documents
- Conflicting household income declarations vs. supporting certificates
- Date of birth mismatches or expired certificates
- Missing or misclassified supporting documents
- Vague rejection notices that do not explain what failed or how to fix it
- Language and literacy barriers

Existing scheme portals focus on benefit discovery. **HaqBridge AI** focuses on investigating *why* an application failed and guiding citizens through evidence-based recovery and verification.

---

## Proposed Solution & Core Workflow

HaqBridge AI pairs **Google Gemini multimodal document understanding and reasoning** with a **standalone deterministic cross-document validation engine**:

```
UPLOAD → EXTRACT → REVIEW → COMPARE → INVESTIGATE → VISUALIZE → CORRECT → REVALIDATE
```

1. **Upload:** Upload 3–5 PDF/PNG/JPG documents or click **Load Demo Case** to load a fictional rejected scholarship case.
2. **Extract:** Gemini directly reads PDFs and images (no separate OCR engine) and extracts structured fields with verbatim source snippets and page references.
3. **Review:** Human-in-the-loop review lets the user verify or edit extracted values while preserving original AI extractions separately (`User verified/edited`).
4. **Compare & Investigate:** A deterministic Python validation engine compares normalized names, dates, incomes, expiry dates, and required document rules. Gemini then interprets the vague rejection notice and generates ranked, evidence-cited root causes and a personalized recovery roadmap.
5. **Visualize:** An interactive React Flow Evidence Graph maps documents, extracted fields, contradictions, resolved findings, and scheme rules with a clickable Evidence Inspector side panel.
6. **Correct & Revalidate:** Replace an erroneous document with a corrected document, re-extract with Gemini, rerun deterministic checks, and view a Before-and-After comparison showing resolved, remaining, and newly flagged findings alongside an updated Application Readiness Indicator.

---

## Key Features

### Implemented Core (P0)
- Multi-file drag-and-drop PDF/PNG/JPG upload with magic-byte signature verification and size/count limits
- Direct Gemini multimodal extraction (`google-genai` SDK) with structured Pydantic outputs
- Human-in-the-loop extraction review preserving AI provenance separately from user edits
- Standalone deterministic validation engine (Unicode/initial name checks, conservative date parsing, Indian digit-grouping `Decimal` income parsing, certificate expiry & submission-date rules, missing/unknown document checks)
- Gemini evidence-based root-cause analysis with server-side ID & source-snippet grounding
- Personalized ordered recovery roadmap with separate manual progress checklist vs. verified resolution status
- Interactive React Flow Evidence Graph (`@xyflow/react`) with clickable nodes/edges and side panel
- Document replacement and revalidation workflow with before-and-after diff and false-resolution prevention
- Deterministic Application Readiness Indicator (`0–100` heuristic or `Assessment incomplete`)
- Synthetic demonstration PDF generator (`backend/scripts/generate_demo_documents.py`) with prominent fictional watermarks
- Transparent **Gemini Intelligence** developer drawer showing call type, model, latency, token counts, retries, schema status, and live vs. cached indicators
- Partial AI failure recovery (preserves deterministic findings and allows retrying only failed AI stages)

### Implemented Stretch Features (P1)
- English, Hindi, and Kannada plain-language explanations via Gemini structured translation (`POST /api/cases/{case_id}/translate`)
- Browser Speech Synthesis voice guidance with graceful fallback when Hindi/Kannada voices are absent
- Downloadable PDF Application Recovery Report (`jsPDF`)
- Editable correction request / grievance letter generator (`POST /api/cases/{case_id}/grievance`)

---

## Technology Stack

- **Frontend:** React 19, Vite, TypeScript, Tailwind CSS v4, `@xyflow/react`, `lucide-react`, `jspdf`
- **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic, `google-genai`, `python-multipart`, `python-dotenv`, SQLite, `reportlab`, `pytest`
- **AI:** Google Gemini API (`GEMINI_MODEL`, default `gemini-2.5-flash`) via official `google-genai` SDK

---

## System Architecture

```mermaid
flowchart LR
    UI["React + TypeScript Frontend<br/>(Wizard, React Flow Graph, Telemetry Drawer)"] -->|REST JSON / Multipart| API["FastAPI Backend"]
    API --> Store["Local Document Storage & SQLite"]
    API --> Extract["Gemini Call 1: Multimodal PDF/Image Extraction"]
    Extract --> Review["Human-in-the-Loop Confirmed Fields"]
    Review --> Det["Deterministic Python Validation Engine<br/>(Normalization + 8 Scheme Rules + Readiness)"]
    Det --> RC["Gemini Call 2: Root-Cause Analysis<br/>(Validated IDs & Grounded Snippets)"]
    RC --> Road["Gemini Call 3: Recovery Roadmap"]
    Road --> Reval["Document Replacement & Revalidation Diff"]
```

For full details, see [docs/architecture.md](docs/architecture.md) and [GEMINI_USAGE.md](GEMINI_USAGE.md).

---

## Folder Structure

```
HaqBridge-AI/
├── backend/
│   ├── app/
│   │   ├── data/sample_scholarship.json
│   │   ├── gemini/          # client.py, prompts.py, extraction.py, root_cause.py, roadmap.py, translation.py, grievance.py
│   │   ├── routers/         # health.py, cases.py, documents.py, analysis.py, recovery.py, demo.py
│   │   ├── schemas/         # Pydantic contracts & Gemini structured output schemas
│   │   ├── services/        # case_service.py, document_service.py, investigation_service.py, revalidation_service.py, cache_service.py, telemetry_service.py
│   │   ├── validators/      # normalization.py, contradiction_engine.py, readiness.py
│   │   ├── config.py, database.py, errors.py, main.py
│   ├── scripts/generate_demo_documents.py
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── public/              # logo.svg, favicon.svg
│   ├── src/
│   │   ├── components/      # common, layout, documents, investigation, recovery, developer
│   │   ├── pages/           # LandingPage.tsx, InvestigationPage.tsx, CaseHistoryPage.tsx
│   │   ├── services/api.ts
│   │   ├── types/index.ts
│   │   └── utils/           # formatters.ts, generateReport.ts
│   ├── .env.example
│   └── package.json
├── demo_data/               # Synthetic watermarked demo PDFs
├── docs/architecture.md
├── GEMINI_USAGE.md
├── README.md
└── LICENSE
```

---

## Prerequisites & Setup

### Prerequisites
- Python 3.11+
- Node.js 20+ and npm
- A Google Gemini API key (`GEMINI_API_KEY`) for live AI extraction and reasoning

### 1. Environment Configuration

Copy the example environment files and set `GEMINI_API_KEY`:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Edit `backend/.env`:
```env
GEMINI_API_KEY=your_google_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
DEMO_CACHE=false
```

### 2. Install Dependencies & Generate Demo PDFs

**Backend:**
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_demo_documents.py
```

**Frontend:**
```bash
cd frontend
npm install
```

### 3. Startup Commands

Run Backend (from `backend/` with venv active):
```bash
python -m uvicorn app.main:app --reload --port 8000
```

Run Frontend (from `frontend/`):
```bash
npm run dev
```

Open `http://localhost:5173`.

### 4. Test Commands

**Backend unit & API tests:**
```bash
cd backend
pytest -v
```

**Frontend TypeScript & production build check:**
```bash
cd frontend
npm run build
```

---

## Synthetic Demo Documents & Demo Cache Behavior

Running `backend/scripts/generate_demo_documents.py` generates four primary fictional PDFs in `demo_data/` (all prominently watermarked `SAMPLE — FICTIONAL — NOT AN OFFICIAL DOCUMENT`):

1. `doc1_scholarship_application.pdf` — Applicant `Aarav Dev Rao`, DOB `15 June 2005`, declared income `INR 1,20,000` (`FY 2025-2026`), submitted `10 September 2026`.
2. `doc2_incorrect_income_certificate.pdf` — Deliberately plants spelling discrepancy (`Arav Dev Rao`) and income mismatch (`INR 1,80,000`, `INR 60,000` higher).
3. `doc3_rejection_notice.pdf` — Generic rejection notice stating inconsistencies require clarification without naming the exact discrepancies.
4. `doc4_corrected_income_certificate.pdf` — Authorized fictional correction (`Aarav Dev Rao`, verified `INR 1,20,000`), available separately in Step 5 for revalidation.

**Demo Cache (`DEMO_CACHE`):**
- By default (`DEMO_CACHE=false`), HaqBridge always attempts live Gemini API calls first and records real latency and token usage.
- Successful responses for synthetic demo cases are saved under SHA-256 canonical request keys in `backend/data/cache/`.
- Real user uploads are never cached. If a live API call fails on a demo case and an exact matching validated cache entry exists, HaqBridge falls back transparently and labels the call `Cached Gemini response` in the Gemini Intelligence drawer.

---

## Four-Minute Live Demonstration Script

1. **00:00–00:25 Problem:** Explain how benefit applications fail due to small cross-document inconsistencies and vague rejection notices.
2. **00:25–00:55 Upload:** Click **Try Demo Case** on the landing page to load the 3 fictional documents (Application, Incorrect Income Certificate, Rejection Notice).
3. **00:55–01:25 Real Gemini Extraction:** Click **Extract Information**, show extracted fields and source snippets, and open the **Gemini Intelligence** drawer to display the live model, latency, and token metrics.
4. **01:25–02:00 Investigation:** Click **Confirm and Investigate**. Highlight the deterministic Name discrepancy (`Arav` vs `Aarav`), `INR 60,000` Income discrepancy, and Gemini's ranked root-cause explanation linking them to the vague rejection notice.
5. **02:00–02:30 Evidence Graph:** Open the **Interactive Evidence Graph** tab, click the income discrepancy node, and inspect the conflicting values, source snippets, rule reference, and Gemini explanation in the side panel.
6. **02:30–02:55 Recovery Roadmap:** Click **View Recovery Plan** to show ordered corrective steps (and optionally toggle Hindi/Kannada or read-aloud guidance).
7. **02:55–03:35 Fix & Revalidate:** Click **Fix and Revalidate**, download/upload `doc4_corrected_income_certificate.pdf`, review Gemini's extraction of the replacement document, and click **Confirm Replacement & Revalidate**. Show the Before & After diff with both discrepancies marked **Resolved** and the improved Readiness score.
8. **03:35–04:00 Summary & Close:** Click **View Final Summary**, export the PDF Recovery Report, and reiterate the tagline: *"HaqBridge AI — Your Benefits. Your Rights. Your Way Forward."*

---

## Privacy, Security & Known Limitations

- **Prototype Scope:** Built without authentication for local/synthetic demonstration. Never upload real Aadhaar cards or sensitive personal records to a public unauthenticated instance.
- **Security Controls Implemented:** Backend-only API key storage, CORS origin allowlist, upload extension + magic-byte signature validation, size/count caps, sanitized filenames with UUID storage, parameterized SQLite queries, and server-side stripping of hallucinated Gemini references.
- **Production Requirements:** Real-world deployment would require user authentication, authorization, encryption at rest/in transit, retention policies, and verified official scheme integrations.
- **Limitations:** Sample scholarship rules are fictional; browser speech synthesis relies on OS/browser-installed Hindi/Kannada voices; live Gemini calls require valid `GEMINI_API_KEY` quota.
