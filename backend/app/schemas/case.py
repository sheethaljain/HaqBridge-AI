"""Pydantic schemas for cases and schemes."""

from pydantic import BaseModel, Field

from app.schemas.analysis import InvestigationResult
from app.schemas.document import DocumentRecord, GeminiCallLogEntry


class CaseCreateRequest(BaseModel):
    scheme_id: str = "haqbridge-sample-scholarship-2026"
    title: str | None = None


class CaseSummary(BaseModel):
    id: str
    scheme_id: str
    title: str
    status: str
    is_demo: bool
    document_count: int = 0
    readiness_score: int | None = None
    readiness_status: str | None = None
    created_at: str
    updated_at: str


class CaseDetail(BaseModel):
    id: str
    scheme_id: str
    scheme_name: str
    scheme_disclaimer: str
    title: str
    status: str
    is_demo: bool
    created_at: str
    updated_at: str
    documents: list[DocumentRecord] = Field(default_factory=list)
    inactive_documents: list[DocumentRecord] = Field(default_factory=list)
    current_analysis: InvestigationResult | None = None
    previous_analysis: InvestigationResult | None = None
    gemini_logs: list[GeminiCallLogEntry] = Field(default_factory=list)
