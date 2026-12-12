"""Gemini Call 5 (Stretch): Editable grievance / correction request letter."""

import json

from app.config import Settings, get_settings
from app.gemini.client import GeminiClientService
from app.gemini.prompts import GRIEVANCE_PROMPT_VERSION, GRIEVANCE_SYSTEM_INSTRUCTION
from app.schemas.analysis import RootCauseAnalysis
from app.schemas.document import DocumentRecord
from app.schemas.finding import Finding
from app.schemas.recovery import GrievanceLetterResponse

GRIEVANCE_SCHEMA_VERSION = "1.0.0"


def generate_grievance_letter_with_gemini(
    *,
    case_id: str,
    documents: list[DocumentRecord],
    findings: list[Finding],
    root_causes: RootCauseAnalysis | None,
    scheme: dict,
    is_demo_case: bool,
    settings: Settings | None = None,
) -> tuple[GrievanceLetterResponse, dict]:
    cfg = settings or get_settings()
    client = GeminiClientService(cfg)

    input_payload = {
        "scheme_name": scheme["scheme_name"],
        "scheme_disclaimer": scheme["disclaimer_label"],
        "documents": [
            {
                "filename": d.original_filename,
                "document_type": d.confirmed_extraction.document_type if d.confirmed_extraction else d.document_type,
                "applicant_name": (
                    d.confirmed_extraction.fields.applicant_name.value
                    if d.confirmed_extraction
                    else None
                ),
                "reference_number": (
                    d.confirmed_extraction.fields.reference_number.value
                    if d.confirmed_extraction
                    else None
                ),
            }
            for d in documents
        ],
        "findings": [
            {
                "id": f.id,
                "title": f.title,
                "description": f.description,
                "status": f.status,
                "severity": f.severity,
            }
            for f in findings
        ],
        "root_cause_summary": root_causes.summary if root_causes else None,
    }

    prompt = (
        "Draft a polite, factual correction request or grievance review letter based ONLY on the confirmed "
        "information below. Do not invent missing personal info or make unsupported accusations.\n\n"
        + json.dumps(input_payload, indent=2, ensure_ascii=False)
    )

    parsed, meta = client.generate_structured(
        case_id=case_id,
        call_type="grievance_letter",
        system_instruction=GRIEVANCE_SYSTEM_INSTRUCTION,
        contents=[prompt],
        response_schema=GrievanceLetterResponse,
        prompt_version=GRIEVANCE_PROMPT_VERSION,
        schema_version=GRIEVANCE_SCHEMA_VERSION,
        cache_payload=input_payload,
        is_demo_case=is_demo_case,
        documents_processed=len(documents),
    )
    return parsed, meta
