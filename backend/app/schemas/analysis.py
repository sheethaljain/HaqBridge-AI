"""Pydantic schemas for Gemini root-cause analysis, readiness, and full investigation output."""

from typing import Literal
from pydantic import BaseModel, Field

from app.schemas.finding import EvidenceReference, Finding
from app.schemas.recovery import RecoveryRoadmap

LikelihoodLevel = Literal["high", "medium", "low"]
ReadinessCategory = Literal[
    "assessment_incomplete",
    "significant_issues",
    "further_review_required",
    "minor_issues",
    "no_issues_detected",
]


class RootCause(BaseModel):
    id: str
    title: str
    explanation: str
    likelihood: LikelihoodLevel
    finding_ids: list[str] = Field(default_factory=list)
    evidence: list[EvidenceReference] = Field(default_factory=list)
    uncertainty: str | None = None
    explicitly_stated_in_rejection_notice: bool = False


class RootCauseAnalysis(BaseModel):
    summary: str
    root_causes: list[RootCause] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    unresolved_questions: list[str] = Field(default_factory=list)


class ReadinessIndicator(BaseModel):
    score: int | None = None
    category: ReadinessCategory
    label: str
    disclaimer: str = "Readiness reflects only the checks performed by HaqBridge."
    documents_analyzed: int = 0
    critical_count: int = 0
    warning_count: int = 0
    informational_count: int = 0
    missing_requirements_count: int = 0
    resolved_count: int = 0
    remaining_count: int = 0


class RevalidationChangeItem(BaseModel):
    finding_id: str
    title: str
    severity: str
    previous_status: str | None = None
    current_status: str
    classification: Literal["resolved", "remaining", "new", "needs_review"]
    summary: str


class RevalidationDiff(BaseModel):
    previous_analysis_id: str
    current_analysis_id: str
    replaced_slot_id: str
    previous_document_id: str
    previous_document_name: str
    replacement_document_id: str
    replacement_document_name: str
    previous_issue_count: int
    current_issue_count: int
    previous_readiness_score: int | None
    current_readiness_score: int | None
    previous_readiness_label: str
    current_readiness_label: str
    resolved_findings: list[RevalidationChangeItem] = Field(default_factory=list)
    remaining_findings: list[RevalidationChangeItem] = Field(default_factory=list)
    new_findings: list[RevalidationChangeItem] = Field(default_factory=list)
    needs_review_findings: list[RevalidationChangeItem] = Field(default_factory=list)
    field_changes: list[dict] = Field(default_factory=list)


class InvestigationResult(BaseModel):
    analysis_id: str
    case_id: str
    scheme_id: str
    scheme_name: str
    scheme_disclaimer: str
    findings: list[Finding] = Field(default_factory=list)
    readiness: ReadinessIndicator
    root_cause_analysis: RootCauseAnalysis | None = None
    recovery_roadmap: RecoveryRoadmap | None = None
    ai_stage_status: dict[str, str] = Field(default_factory=dict)
    ai_stage_errors: dict[str, str] = Field(default_factory=dict)
    revalidation_diff: RevalidationDiff | None = None
    checklist_state: dict[str, bool] = Field(default_factory=dict)
    created_at: str
