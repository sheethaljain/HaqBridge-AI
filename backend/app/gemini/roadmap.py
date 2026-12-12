"""Gemini Call 3: Personalized recovery roadmap generation."""

import json

from app.config import Settings, get_settings
from app.gemini.client import GeminiClientService
from app.gemini.prompts import ROADMAP_PROMPT_VERSION, ROADMAP_SYSTEM_INSTRUCTION
from app.schemas.analysis import RootCauseAnalysis
from app.schemas.document import DocumentRecord
from app.schemas.finding import Finding
from app.schemas.recovery import RecoveryAction, RecoveryRoadmap

ROADMAP_SCHEMA_VERSION = "1.0.0"

PERSISTENT_DISCLAIMER = (
    "HaqBridge helps you prepare and understand your application. "
    "It does not determine official eligibility or guarantee approval."
)


def _sanitize_roadmap(
    raw: RecoveryRoadmap,
    documents: list[DocumentRecord],
    findings: list[Finding],
) -> RecoveryRoadmap:
    valid_doc_ids = {d.id for d in documents}
    valid_finding_ids = {f.id for f in findings}

    actions: list[RecoveryAction] = []
    for idx, act in enumerate(sorted(raw.actions, key=lambda a: a.order), start=1):
        actions.append(
            RecoveryAction(
                id=act.id or f"action_{idx}",
                order=idx,
                title=act.title,
                description=act.description,
                finding_ids=[fid for fid in act.finding_ids if fid in valid_finding_ids],
                document_ids=[did for did in act.document_ids if did in valid_doc_ids],
                suggested_authority=act.suggested_authority,
                priority=act.priority,
                effort=act.effort,
                verification_instruction=act.verification_instruction,
                requires_human_confirmation=True,
            )
        )

    return RecoveryRoadmap(
        summary=raw.summary,
        actions=actions,
        disclaimer=PERSISTENT_DISCLAIMER,
    )


def generate_recovery_roadmap_with_gemini(
    *,
    case_id: str,
    documents: list[DocumentRecord],
    findings: list[Finding],
    root_causes: RootCauseAnalysis | None,
    scheme: dict,
    is_demo_case: bool,
    settings: Settings | None = None,
) -> tuple[RecoveryRoadmap, dict]:
    cfg = settings or get_settings()
    client = GeminiClientService(cfg)

    input_bundle = {
        "scheme": {
            "scheme_id": scheme["scheme_id"],
            "scheme_name": scheme["scheme_name"],
            "disclaimer_label": scheme["disclaimer_label"],
        },
        "documents": [
            {
                "document_id": d.id,
                "slot_id": d.slot_id,
                "filename": d.original_filename,
                "document_type": d.confirmed_extraction.document_type if d.confirmed_extraction else d.document_type,
                "fields": d.confirmed_extraction.fields.model_dump(mode="json") if d.confirmed_extraction else None,
            }
            for d in documents
        ],
        "deterministic_findings": [f.model_dump(mode="json") for f in findings],
        "validated_root_causes": root_causes.model_dump(mode="json") if root_causes else None,
    }

    prompt = (
        "Generate an ordered, plain-language recovery roadmap to help the applicant verify "
        "and resolve the confirmed issues below through authorized channels. "
        "Cite only valid finding_ids and document_ids from the input JSON.\n\n"
        + json.dumps(input_bundle, indent=2, ensure_ascii=False)
    )

    cache_payload = {
        "scheme_id": scheme["scheme_id"],
        "findings": [f.model_dump(mode="json") for f in findings],
        "root_causes": root_causes.model_dump(mode="json") if root_causes else None,
    }

    parsed, meta = client.generate_structured(
        case_id=case_id,
        call_type="recovery_roadmap",
        system_instruction=ROADMAP_SYSTEM_INSTRUCTION,
        contents=[prompt],
        response_schema=RecoveryRoadmap,
        prompt_version=ROADMAP_PROMPT_VERSION,
        schema_version=ROADMAP_SCHEMA_VERSION,
        cache_payload=cache_payload,
        is_demo_case=is_demo_case,
        documents_processed=len(documents),
    )

    return _sanitize_roadmap(parsed, documents, findings), meta
