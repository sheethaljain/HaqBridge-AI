"""Pydantic schemas for Gemini multimodal document extraction and confirmed fields."""

from typing import Literal
from pydantic import BaseModel, Field

DocumentType = Literal[
    "scholarship_application",
    "identity_document",
    "income_certificate",
    "enrollment_certificate",
    "rejection_notice",
    "residence_certificate",
    "other",
    "unknown",
]

ExtractionStatus = Literal["extracted", "missing", "uncertain", "unreadable"]


class ExtractedField(BaseModel):
    value: str | int | float | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    source_snippet: str | None = None
    page_number: int | None = None
    status: ExtractionStatus = "missing"
    user_edited: bool = False


class GeminiExtractedField(BaseModel):
    """Schema sent to Gemini structured output (uses string/null value for broad schema compatibility)."""

    value: str | None = Field(
        default=None,
        description="Exact value observed in the document, or null if absent/unreadable.",
    )
    confidence: float | None = Field(
        default=None,
        description="Model-estimated confidence between 0.0 and 1.0, or null.",
    )
    source_snippet: str | None = Field(
        default=None,
        description="Verbatim short text snippet from the document supporting this value.",
    )
    page_number: int | None = Field(
        default=None,
        description="1-based page number where this information appears, if identifiable.",
    )
    status: ExtractionStatus = Field(
        default="missing",
        description="One of: extracted, missing, uncertain, unreadable.",
    )


def default_missing_field() -> ExtractedField:
    return ExtractedField(value=None, confidence=None, source_snippet=None, page_number=None, status="missing")


class ExtractedFields(BaseModel):
    applicant_name: ExtractedField = Field(default_factory=default_missing_field)
    father_or_guardian_name: ExtractedField = Field(default_factory=default_missing_field)
    date_of_birth: ExtractedField = Field(default_factory=default_missing_field)
    address: ExtractedField = Field(default_factory=default_missing_field)
    annual_income: ExtractedField = Field(default_factory=default_missing_field)
    income_currency: ExtractedField = Field(default_factory=default_missing_field)
    income_period: ExtractedField = Field(default_factory=default_missing_field)
    issue_date: ExtractedField = Field(default_factory=default_missing_field)
    expiry_date: ExtractedField = Field(default_factory=default_missing_field)
    submission_date: ExtractedField = Field(default_factory=default_missing_field)
    issuing_authority: ExtractedField = Field(default_factory=default_missing_field)
    reference_number: ExtractedField = Field(default_factory=default_missing_field)
    scheme_name: ExtractedField = Field(default_factory=default_missing_field)
    application_status: ExtractedField = Field(default_factory=default_missing_field)


class GeminiExtractedFields(BaseModel):
    applicant_name: GeminiExtractedField
    father_or_guardian_name: GeminiExtractedField
    date_of_birth: GeminiExtractedField
    address: GeminiExtractedField
    annual_income: GeminiExtractedField
    income_currency: GeminiExtractedField
    income_period: GeminiExtractedField
    issue_date: GeminiExtractedField
    expiry_date: GeminiExtractedField
    submission_date: GeminiExtractedField
    issuing_authority: GeminiExtractedField
    reference_number: GeminiExtractedField
    scheme_name: GeminiExtractedField
    application_status: GeminiExtractedField


class DocumentExtraction(BaseModel):
    document_id: str
    document_type: DocumentType = "unknown"
    fields: ExtractedFields = Field(default_factory=ExtractedFields)
    rejection_reason: str | None = None
    relevant_text: str | None = None
    warnings: list[str] = Field(default_factory=list)


class GeminiSingleDocumentExtraction(BaseModel):
    document_id: str = Field(description="Exact document_id provided in the prompt for this file.")
    document_type: DocumentType
    fields: GeminiExtractedFields
    rejection_reason: str | None = None
    relevant_text: str | None = None
    warnings: list[str] = Field(default_factory=list)


class GeminiBatchExtraction(BaseModel):
    documents: list[GeminiSingleDocumentExtraction]


class ExtractionUpdateItem(BaseModel):
    document_id: str
    document_type: DocumentType | None = None
    fields: dict[str, ExtractedField]
    rejection_reason: str | None = None


class ExtractionConfirmRequest(BaseModel):
    extractions: list[ExtractionUpdateItem]
