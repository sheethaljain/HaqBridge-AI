"""Gemini Call 2: Evidence-based root-cause analysis with strict reference & snippet validation."""

import json

from app.config import Settings, get_settings
from app.gemini.client import GeminiClientService
from app.gemini.prompts import ROOT_CAUSE_PROMPT_VERSION, ROOT_CAUSE_SYSTEM_INSTRUCTION
from app.schemas.analysis import RootCause, RootCauseAnalysis
from app.schemas.document import DocumentRecord
from app.schemas.finding import EvidenceReference, Finding

ROOT_CAUSE_SCHEMA_VERSION = "1.0.0"


def _build_evidence_lookup(
    documents: list[DocumentRecord],
) -> tuple[set[str], dict[tuple[str, str], EvidenceReference]]:
    valid_doc_ids = {d.id for d in documents}
    lookup: dict[tuple[str, str], EvidenceReference] = {}

    for doc in documents:
        conf = doc.confirmed_extraction
        orig = doc.original_extraction
        if not conf:
            continue
        for fname in type(conf.fields).model_fields.keys():
            c_field = getattr(conf.fields, fname, None)
            o_field = getattr(orig.fields, fname, None) if orig else None
            snippet = None
            page_num = None
            if c_field and c_field.source_snippet:
                snippet = c_field.source_snippet
                page_num = c_field.page_number
            elif o_field and o_field.source_snippet:
                snippet = o_field.source_snippet
                page_num = o_field.page_number
            obs_val = str(c_field.value) if c_field and c_field.value is not None else None
            lookup[(doc.id, fname)] = EvidenceReference(
                document_id=doc.id,
                field_name=fname,
                observed_value=obs_val,
                source_snippet=snippet,
                page_number=page_num,
            )

        if conf.rejection_reason:
            lookup[(doc.id, "rejection_reason")] = EvidenceReference(
                document_id=doc.id,
                field_name="rejection_reason",
                observed_value=conf.rejection_reason,
                source_snippet=conf.rejection_reason,
                page_number=1,
            )
    return valid_doc_ids, lookup


def _sanitize_root_cause_analysis(
    raw: RootCauseAnalysis,
    documents: list[DocumentRecord],
    findings: list[Finding],
) -> RootCauseAnalysis:
    """Validate every document_id, finding_id, and ground source snippets in stored extraction evidence."""
    valid_doc_ids, evidence_lookup = _build_evidence_lookup(documents)
    valid_finding_ids = {f.id for f in findings}
    finding_by_id = {f.id: f for f in findings}

    sanitized_causes: list[RootCause] = []
    for idx, rc in enumerate(raw.root_causes, start=1):
        filtered_finding_ids = [fid for fid in rc.finding_ids if fid in valid_finding_ids]
        filtered_evidence: list[EvidenceReference] = []
        seen_pairs: set[tuple[str, str]] = set()

        for ev in rc.evidence:
            if ev.document_id not in valid_doc_ids:
                continue
            key = (ev.document_id, ev.field_name)
            if key in seen_pairs:
                continue
            seen_pairs.add(key)
            stored = evidence_lookup.get(key)
            if stored is not None:
                filtered_evidence.append(stored)
            else:
                filtered_evidence.append(
                    EvidenceReference(
                        document_id=ev.document_id,
                        field_name=ev.field_name,
                        observed_value=None,
                        source_snippet=None,
                        page_number=None,
                    )
                )

        # If model cited finding_ids without full evidence, attach verified finding evidence
        if not filtered_evidence and filtered_finding_ids:
            for fid in filtered_finding_ids:
                for fev in finding_by_id[fid].evidence:
                    key = (fev.document_id, fev.field_name)
                    if key not in seen_pairs and fev.document_id in valid_doc_ids:
                        seen_pairs.add(key)
                        filtered_evidence.append(evidence_lookup.get(key, fev))

        sanitized_causes.append(
            RootCause(
                id=rc.id or f"rc_{idx}",
                title=rc.title,
                explanation=rc.explanation,
                likelihood=rc.likelihood,
                finding_ids=filtered_finding_ids,
                evidence=filtered_evidence,
                uncertainty=rc.uncertainty,
                explicitly_stated_in_rejection_notice=rc.explicitly_stated_in_rejection_notice,
            )
        )

    return RootCauseAnalysis(
        summary=raw.summary,
        root_causes=sanitized_causes,
        limitations=raw.limitations or [],
        unresolved_questions=raw.unresolved_questions or [],
    )


def analyze_root_causes_with_gemini(
    *,
    case_id: str,
    documents: list[DocumentRecord],
    findings: list[Finding],
    scheme: dict,
    is_demo_case: bool,
    settings: Settings | None = None,
) -> tuple[RootCauseAnalysis, dict]:
    cfg = settings or get_settings()
    client = GeminiClientService(cfg)

    rejection_notices = [
        {
            "document_id": d.id,
            "filename": d.original_filename,
            "rejection_reason": d.confirmed_extraction.rejection_reason,
            "relevant_text": d.confirmed_extraction.relevant_text,
        }
        for d in documents
        if d.confirmed_extraction and d.confirmed_extraction.document_type == "rejection_notice"
    ]

    confirmed_docs_payload = [
        {
            "document_id": d.id,
            "slot_id": d.slot_id,
            "version": d.version,
            "filename": d.original_filename,
            "document_type": d.confirmed_extraction.document_type if d.confirmed_extraction else d.document_type,
            "confirmed_fields": (
                d.confirmed_extraction.fields.model_dump(mode="json")
                if d.confirmed_extraction
                else None
            ),
            "original_extraction_warnings": (
                d.original_extraction.warnings if d.original_extraction else []
            ),
        }
        for d in documents
    ]

    findings_payload = [f.model_dump(mode="json") for f in findings]

    input_bundle = {
        "scheme": {
            "scheme_id": scheme["scheme_id"],
            "scheme_name": scheme["scheme_name"],
            "disclaimer_label": scheme["disclaimer_label"],
            "rules": scheme["rules"],
        },
        "rejection_notices": rejection_notices,
        "confirmed_documents": confirmed_docs_payload,
        "deterministic_findings": findings_payload,
    }

    prompt = (
        "Analyze the confirmed documents, rejection notice(s), and deterministic findings below. "
        "Rank the most likely root causes of the application failure or risk. "
        "Cite only exact document_id and finding_id values present in the input JSON.\n\n"
        + json.dumps(input_bundle, indent=2, ensure_ascii=False)
    )

    cache_payload = {
        "scheme_id": scheme["scheme_id"],
        "scheme_version": scheme.get("version", "1.0.0"),
        "docs": [
            {
                "slot_id": d.slot_id,
                "file_hash": d.file_hash,
                "confirmed": d.confirmed_extraction.model_dump(mode="json") if d.confirmed_extraction else None,
            }
            for d in documents
        ],
        "findings": findings_payload,
    }

    parsed, meta = client.generate_structured(
        case_id=case_id,
        call_type="root_cause_analysis",
        system_instruction=ROOT_CAUSE_SYSTEM_INSTRUCTION,
        contents=[prompt],
        response_schema=RootCauseAnalysis,
        prompt_version=ROOT_CAUSE_PROMPT_VERSION,
        schema_version=ROOT_CAUSE_SCHEMA_VERSION,
        cache_payload=cache_payload,
        is_demo_case=is_demo_case,
        documents_processed=len(documents),
    )

    sanitized = _sanitize_root_cause_analysis(parsed, documents, findings)
    return sanitized, meta
