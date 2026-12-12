# HaqBridge AI Architecture

## Overview

HaqBridge AI separates **multimodal perception & explanation (Google Gemini)** from **authoritative rule evaluation (deterministic Python validators)** so that every contradiction, readiness score, and revalidation delta is reproducible and testable.

## Backend Layers (`backend/app/`)

1. **API Layer (`routers/`):**
   - `health.py`: Backend, SQLite, and Gemini configuration status (never exposes secrets).
   - `cases.py`: Scheme list, case creation, case detail, case history, case deletion, Gemini call logs.
   - `documents.py`: Multipart upload validation, safe inline preview, deletion, replacement staging.
   - `analysis.py`: Gemini extraction trigger, human-confirmed field updates, investigation orchestration, revalidation diff.
   - `recovery.py`: Checklist toggle persistence, multilingual translation, grievance letter draft.
   - `demo.py`: Loads the 3 initial synthetic demo PDFs and provides separate download access to `doc4_corrected_income_certificate.pdf`.

2. **AI Integration Layer (`gemini/`):**
   - Centralized `GeminiClientService` wraps `google-genai`, enforces Pydantic structured outputs with 1 retry, tracks latency/tokens, and manages synthetic-demo-only SHA-256 caching.

3. **Deterministic Validation Engine (`validators/`):**
   - `normalization.py`: NFKC Unicode + initial/spelling name comparator, conservative ISO/Indian/ambiguous date parser, `Decimal` Indian comma-grouped income + period/currency normalizer.
   - `contradiction_engine.py`: 8 deterministic rules generating stable IDs (`RULE_ID::sorted_slots::field`).
   - `readiness.py`: Deterministic heuristic scoring (`0–100` or `Assessment incomplete`).

4. **Persistence Layer (`database.py`, `services/`):**
   - SQLite database with foreign keys (`ON DELETE CASCADE`) storing `cases`, `documents` (with `slot_id` + `version` + `active`), `extractions` (original vs. confirmed JSON), `analyses` (snapshots + revalidation diffs + checklist state), `findings`, and `gemini_call_logs`.

## Frontend Layers (`frontend/src/`)

- Single-workspace controlled 6-step wizard (`InvestigationPage.tsx`) backed by `api.ts` and strict TypeScript types (`types/index.ts`).
- Dynamic React Flow Evidence Graph (`EvidenceGraph.tsx` + `EvidencePanel.tsx`) generated directly from active documents, findings, scheme rules, and root-cause citations in a deterministic 4-column layout.
- Collapsible **Gemini Intelligence** telemetry drawer (`GeminiCallLog.tsx`) surfacing backend telemetry without exposing prompts or secrets.
