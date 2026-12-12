"""Pydantic schemas for documents and Gemini telemetry."""

from pydantic import BaseModel, Field
from app.schemas.extraction import DocumentExtraction, DocumentType


class DocumentRecord(BaseModel):
    id: str
    case_id: str
    slot_id: str
    version: int
    original_filename: str
    mime_type: str
    file_hash: str
    file_size: int
    document_type: DocumentType
    active: bool
    created_at: str
    preview_url: str
    original_extraction: DocumentExtraction | None = None
    confirmed_extraction: DocumentExtraction | None = None


class GeminiCallLogEntry(BaseModel):
    id: str
    case_id: str | None = None
    call_type: str
    model: str
    latency_ms: int | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    retry_count: int = 0
    documents_processed: int = 0
    schema_valid: bool = True
    cached: bool = False
    fallback_reason: str | None = None
    status: str
    error_message: str | None = None
    created_at: str
