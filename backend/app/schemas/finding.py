"""Pydantic schemas for deterministic validation findings and evidence references."""

from typing import Any, Literal
from pydantic import BaseModel, Field

SeverityLevel = Literal["critical", "warning", "informational"]
FindingStatus = Literal["open", "resolved", "needs_review"]


class EvidenceReference(BaseModel):
    document_id: str
    field_name: str
    observed_value: str | None = None
    source_snippet: str | None = None
    page_number: int | None = None


class ConflictingValue(BaseModel):
    document_id: str
    document_name: str
    document_type: str
    field_name: str
    raw_value: str | None = None
    normalized_value: str | None = None
    source_snippet: str | None = None
    page_number: int | None = None


class Finding(BaseModel):
    id: str
    rule_id: str
    type: str
    severity: SeverityLevel
    title: str
    description: str
    involved_document_ids: list[str] = Field(default_factory=list)
    involved_fields: list[str] = Field(default_factory=list)
    conflicting_values: list[ConflictingValue] = Field(default_factory=list)
    evidence: list[EvidenceReference] = Field(default_factory=list)
    rule_reference: str | None = None
    status: FindingStatus = "open"
    metadata: dict[str, Any] = Field(default_factory=dict)
