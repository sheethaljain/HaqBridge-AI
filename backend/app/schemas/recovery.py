"""Pydantic schemas for recovery roadmap, translation, and grievance letter."""

from typing import Literal
from pydantic import BaseModel, Field

PriorityLevel = Literal["high", "medium", "low"]
EffortLevel = Literal["low", "medium", "high"]
SupportedLanguage = Literal["en", "hi", "kn"]


class RecoveryAction(BaseModel):
    id: str
    order: int
    title: str
    description: str
    finding_ids: list[str] = Field(default_factory=list)
    document_ids: list[str] = Field(default_factory=list)
    suggested_authority: str | None = None
    priority: PriorityLevel = "medium"
    effort: EffortLevel = "medium"
    verification_instruction: str
    requires_human_confirmation: bool = True


class RecoveryRoadmap(BaseModel):
    summary: str
    actions: list[RecoveryAction] = Field(default_factory=list)
    disclaimer: str = (
        "HaqBridge helps you prepare and understand your application. "
        "It does not determine official eligibility or guarantee approval."
    )


class ChecklistToggleRequest(BaseModel):
    action_id: str
    completed: bool


class TranslatedRootCauseItem(BaseModel):
    id: str
    title: str
    explanation: str
    uncertainty: str | None = None


class TranslatedRecoveryActionItem(BaseModel):
    id: str
    title: str
    description: str
    verification_instruction: str
    suggested_authority: str | None = None


class TranslatedExplanation(BaseModel):
    language: SupportedLanguage
    language_label: str
    ai_translated_notice: str
    root_cause_summary: str
    root_causes: list[TranslatedRootCauseItem] = Field(default_factory=list)
    roadmap_summary: str
    actions: list[TranslatedRecoveryActionItem] = Field(default_factory=list)
    disclaimer: str


class TranslateRequest(BaseModel):
    language: SupportedLanguage


class GrievanceLetterResponse(BaseModel):
    recipient_designation: str
    subject: str
    body: str
    supporting_documents: list[str] = Field(default_factory=list)
    notice: str = (
        "Draft prepared for applicant review and manual editing. "
        "HaqBridge does not submit letters automatically."
    )
