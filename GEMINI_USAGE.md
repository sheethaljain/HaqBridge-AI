# Google Gemini Integration (`GEMINI_USAGE.md`)

HaqBridge AI uses the **official `google-genai` Python SDK** exclusively on the FastAPI backend. No API keys or direct Gemini SDK calls exist in the frontend.

---

## Central Client & Reliability Layer

- **File:** `backend/app/gemini/client.py`
- **Class / Method:** `GeminiClientService.generate_structured(...)`
- **Configuration:** `GEMINI_API_KEY`, `GEMINI_MODEL` (default `gemini-2.5-flash`), `DEMO_CACHE`, `gemini_timeout_seconds` in `backend/app/config.py`.
- **Capabilities:**
  - Configures `genai.Client(api_key=..., http_options=types.HttpOptions(timeout=...))`
  - Uses native Gemini Structured Outputs (`response_mime_type="application/json"`, `response_schema=<PydanticModel>`)
  - Validates every response server-side with Pydantic (`model_validate_json`)
  - Retries once (`retry_count = 1`) with stricter schema instructions if structured validation fails
  - Measures actual wall-clock latency (`latency_ms`) and records real `usage_metadata` token counts (`prompt_token_count`, `candidates_token_count`, `total_token_count`), displaying `"Not available"` if omitted by the SDK
  - Records every call into SQLite (`gemini_call_logs` via `backend/app/services/telemetry_service.py`)

---

## Implemented Gemini Calls

### 1. Multimodal Document Extraction
- **Source File:** `backend/app/gemini/extraction.py`
- **Function:** `extract_documents_with_gemini(...)`
- **Purpose:** Sends raw PDF/PNG/JPEG document bytes directly to Gemini using `types.Part.from_bytes(data=..., mime_type=...)` — no separate OCR pipeline.
- **Input:** Active `DocumentRecord` binaries and server-assigned `document_id` markers.
- **Output Schema:** `GeminiBatchExtraction` / `GeminiSingleDocumentExtraction` (`backend/app/schemas/extraction.py`), mapped into `DocumentExtraction` with `value`, `confidence`, `source_snippet`, `page_number`, and `status` (`extracted | missing | uncertain | unreadable`).
- **Error Handling:** Batch extraction falls back per-document if an ID mapping is incomplete; invalid structured output retries once; API errors map to structured `AppError` payloads.

### 2. Evidence-Based Root-Cause Analysis
- **Source File:** `backend/app/gemini/root_cause.py`
- **Function:** `analyze_root_causes_with_gemini(...)`
- **Purpose:** Interprets vague rejection notices in context of confirmed document fields, extraction provenance, deterministic findings, and sample scheme rules.
- **Output Schema:** `RootCauseAnalysis` (`backend/app/schemas/analysis.py`).
- **Hallucination Guard (`_sanitize_root_cause_analysis`):** Filters out any `document_id` or `finding_id` not present in the actual case, and replaces `EvidenceReference.source_snippet` and `observed_value` with stored extraction evidence so Gemini cannot invent quotations.
- **Partial Failure Preservation:** Executed inside `investigation_service.run_investigation` *after* deterministic findings are persisted; if Gemini fails, deterministic findings remain intact and the user can retry only the AI stage (`retry_ai_only=true`).

### 3. Personalized Recovery Roadmap
- **Source File:** `backend/app/gemini/roadmap.py`
- **Function:** `generate_recovery_roadmap_with_gemini(...)`
- **Purpose:** Generates ordered, plain-language corrective steps tied to validated findings and documents, instructing authorized verification without fabricating records or guaranteeing approval.
- **Output Schema:** `RecoveryRoadmap` (`backend/app/schemas/recovery.py`), post-validated by `_sanitize_roadmap`.

### 4. Multilingual Plain-Language Translation (Stretch P1)
- **Source File:** `backend/app/gemini/translation.py`
- **Function:** `translate_investigation_with_gemini(...)`
- **Purpose:** Translates validated root-cause explanations and recovery instructions into English (`en`), Hindi (`hi`), or Kannada (`kn`) at an ~8th-grade reading level while preserving exact names, numbers, dates, and IDs.
- **Output Schema:** `TranslatedExplanation` (`backend/app/schemas/recovery.py`). Cached per analysis in SQLite `analyses.translations_json`.

### 5. Editable Correction Request / Grievance Letter (Stretch P1)
- **Source File:** `backend/app/gemini/grievance.py`
- **Function:** `generate_grievance_letter_with_gemini(...)`
- **Purpose:** Drafts a polite, editable review/correction request letter from confirmed case facts and findings without auto-submitting.
- **Output Schema:** `GrievanceLetterResponse` (`backend/app/schemas/recovery.py`).

---

## How Gemini & Deterministic Validation Work Together

1. **Gemini reads documents** -> produces candidate structured fields + provenance snippets.
2. **Human reviews & edits** -> confirmed fields are saved separately from original AI extraction.
3. **Deterministic Python engine (`backend/app/validators/contradiction_engine.py`) validates** -> performs exact Unicode/initial name comparisons, conservative date parsing, and `Decimal` Indian-grouped income math with zero LLM calls and stable finding IDs.
4. **Gemini explains & plans** -> interprets rejection notices and produces recovery steps strictly grounded in the deterministic findings.
5. **Revalidation repeats steps 1–4** on the replacement document and compares stable finding IDs before vs. after.

---

## Live Usage vs. Cached Responses

- **Demonstrating Live Usage:** Set `GEMINI_API_KEY` in `backend/.env` with `DEMO_CACHE=false`. Every extraction, analysis, and revalidation executes live calls against `GEMINI_MODEL` and logs `Live Gemini API` with real `latency_ms` and token counts in the **Gemini Intelligence** drawer.
- **Identifying Cached Responses:** Synthetic demo responses are cached under SHA-256 keys (`backend/app/services/cache_service.py`) keyed by call type, model, prompt version, schema version, document hashes, confirmed fields, and findings. Any response served from cache (either via `DEMO_CACHE=true` or live-error fallback on a demo case) is explicitly labeled **`Cached Gemini response`** in telemetry along with its `fallback_reason`.
