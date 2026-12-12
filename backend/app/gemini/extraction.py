"""Gemini Call 1: Multimodal PDF/image document extraction."""

from google.genai import types

from app.config import Settings, get_settings
from app.gemini.client import GeminiClientService
from app.gemini.prompts import EXTRACTION_PROMPT_VERSION, EXTRACTION_SYSTEM_INSTRUCTION
from app.schemas.document import DocumentRecord
from app.schemas.extraction import (
    DocumentExtraction,
    ExtractedField,
    ExtractedFields,
    GeminiBatchExtraction,
    GeminiExtractedField,
    GeminiSingleDocumentExtraction,
)
from app.services.document_service import read_document_bytes

EXTRACTION_SCHEMA_VERSION = "1.0.0"


def _to_extracted_field(g: GeminiExtractedField) -> ExtractedField:
    conf = g.confidence
    if conf is not None:
        conf = max(0.0, min(1.0, float(conf)))
    val = g.value.strip() if isinstance(g.value, str) else g.value
    if val == "":
        val = None
    status = g.status
    if val is None and status == "extracted":
        status = "missing"
    return ExtractedField(
        value=val,
        confidence=conf,
        source_snippet=g.source_snippet,
        page_number=g.page_number,
        status=status,
        user_edited=False,
    )


def _to_document_extraction(g: GeminiSingleDocumentExtraction, verified_doc_id: str) -> DocumentExtraction:
    gf = g.fields
    fields = ExtractedFields(
        applicant_name=_to_extracted_field(gf.applicant_name),
        father_or_guardian_name=_to_extracted_field(gf.father_or_guardian_name),
        date_of_birth=_to_extracted_field(gf.date_of_birth),
        address=_to_extracted_field(gf.address),
        annual_income=_to_extracted_field(gf.annual_income),
        income_currency=_to_extracted_field(gf.income_currency),
        income_period=_to_extracted_field(gf.income_period),
        issue_date=_to_extracted_field(gf.issue_date),
        expiry_date=_to_extracted_field(gf.expiry_date),
        submission_date=_to_extracted_field(gf.submission_date),
        issuing_authority=_to_extracted_field(gf.issuing_authority),
        reference_number=_to_extracted_field(gf.reference_number),
        scheme_name=_to_extracted_field(gf.scheme_name),
        application_status=_to_extracted_field(gf.application_status),
    )
    return DocumentExtraction(
        document_id=verified_doc_id,
        document_type=g.document_type,
        fields=fields,
        rejection_reason=g.rejection_reason,
        relevant_text=g.relevant_text,
        warnings=g.warnings or [],
    )


def _extract_single_document(
    *,
    case_id: str,
    doc: DocumentRecord,
    doc_bytes: bytes,
    is_demo_case: bool,
    client: GeminiClientService,
) -> tuple[DocumentExtraction, dict]:
    prompt = (
        f"Extract structured information from the attached document.\n"
        f"You MUST set document_id to exact value: '{doc.id}'.\n"
        f"Original filename (for reference only, do not trust as authoritative): {doc.original_filename}.\n"
        "Identify document_type from: scholarship_application, identity_document, income_certificate, "
        "enrollment_certificate, rejection_notice, residence_certificate, other, unknown."
    )
    contents = [
        prompt,
        types.Part.from_bytes(data=doc_bytes, mime_type=doc.mime_type),
    ]
    cache_payload = {
        "document_hash": doc.file_hash,
        "mime_type": doc.mime_type,
        "mode": "single",
    }
    parsed, meta = client.generate_structured(
        case_id=case_id,
        call_type="document_extraction_single",
        system_instruction=EXTRACTION_SYSTEM_INSTRUCTION,
        contents=contents,
        response_schema=GeminiSingleDocumentExtraction,
        prompt_version=EXTRACTION_PROMPT_VERSION,
        schema_version=EXTRACTION_SCHEMA_VERSION,
        cache_payload=cache_payload,
        is_demo_case=is_demo_case,
        documents_processed=1,
    )
    return _to_document_extraction(parsed, doc.id), meta


def extract_documents_with_gemini(
    *,
    case_id: str,
    documents: list[DocumentRecord],
    is_demo_case: bool,
    settings: Settings | None = None,
) -> tuple[dict[str, DocumentExtraction], dict]:
    """Extract structured data from one or more documents directly via Gemini multimodal API."""
    cfg = settings or get_settings()
    client = GeminiClientService(cfg)

    doc_bytes_map: dict[str, bytes] = {}
    for doc in documents:
        raw_bytes, _row = read_document_bytes(case_id, doc.id, cfg)
        doc_bytes_map[doc.id] = raw_bytes

    if len(documents) == 1:
        doc = documents[0]
        ext, meta = _extract_single_document(
            case_id=case_id,
            doc=doc,
            doc_bytes=doc_bytes_map[doc.id],
            is_demo_case=is_demo_case,
            client=client,
        )
        return {doc.id: ext}, meta

    # Batch multimodal extraction for 2..5 documents to minimize API calls
    contents: list = [
        "Extract structured fields independently for EACH of the following documents. "
        "Every document is preceded by a marker giving its exact document_id. "
        "Preserve exact document_id in each output item. Never mix values across documents."
    ]
    for idx, doc in enumerate(documents, start=1):
        contents.append(
            f"\n--- DOCUMENT {idx} ---\n"
            f"document_id: {doc.id}\n"
            f"filename_hint: {doc.original_filename}\n"
        )
        contents.append(types.Part.from_bytes(data=doc_bytes_map[doc.id], mime_type=doc.mime_type))

    cache_payload = {
        "mode": "batch",
        "documents": [
            {"slot_id": d.slot_id, "file_hash": d.file_hash, "mime_type": d.mime_type}
            for d in documents
        ],
    }

    parsed_batch, meta = client.generate_structured(
        case_id=case_id,
        call_type="document_extraction_batch",
        system_instruction=EXTRACTION_SYSTEM_INSTRUCTION,
        contents=contents,
        response_schema=GeminiBatchExtraction,
        prompt_version=EXTRACTION_PROMPT_VERSION,
        schema_version=EXTRACTION_SCHEMA_VERSION,
        cache_payload=cache_payload,
        is_demo_case=is_demo_case,
        documents_processed=len(documents),
    )

    doc_by_id = {d.id: d for d in documents}
    results: dict[str, DocumentExtraction] = {}

    for item in parsed_batch.documents:
        if item.document_id in doc_by_id and item.document_id not in results:
            results[item.document_id] = _to_document_extraction(item, item.document_id)

    # Positional fallback if Gemini returned matching count but altered IDs, or individual fallback for missing
    if len(results) < len(documents):
        if len(parsed_batch.documents) == len(documents) and len(results) == 0:
            for doc, item in zip(documents, parsed_batch.documents):
                results[doc.id] = _to_document_extraction(item, doc.id)
        else:
            for doc in documents:
                if doc.id not in results:
                    ext, _ = _extract_single_document(
                        case_id=case_id,
                        doc=doc,
                        doc_bytes=doc_bytes_map[doc.id],
                        is_demo_case=is_demo_case,
                        client=client,
                    )
                    results[doc.id] = ext

    return results, meta
