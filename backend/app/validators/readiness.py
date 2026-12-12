"""Deterministic application readiness calculator."""

from app.schemas.analysis import ReadinessCategory, ReadinessIndicator
from app.schemas.document import DocumentRecord
from app.schemas.finding import Finding


def compute_readiness(
    documents: list[DocumentRecord],
    findings: list[Finding],
    scheme: dict,
) -> ReadinessIndicator:
    if not documents:
        return ReadinessIndicator(
            score=None,
            category="assessment_incomplete",
            label="Assessment incomplete",
            documents_analyzed=0,
        )

    unextracted = [d for d in documents if d.confirmed_extraction is None]
    if unextracted:
        return ReadinessIndicator(
            score=None,
            category="assessment_incomplete",
            label="Assessment incomplete",
            documents_analyzed=len(documents),
        )

    # Check if required documents are missing or extraction has unreadable required fields
    required_types = set(scheme.get("required_document_types", []))
    present_types = {
        d.confirmed_extraction.document_type
        for d in documents
        if d.confirmed_extraction is not None
    }
    missing_required = required_types - present_types

    critical_count = sum(1 for f in findings if f.severity == "critical" and f.status != "resolved")
    warning_count = sum(1 for f in findings if f.severity == "warning" and f.status != "resolved")
    info_count = sum(1 for f in findings if f.severity == "informational" and f.status != "resolved")
    missing_req_count = sum(
        1 for f in findings if f.rule_id == "RULE_REQUIRED_DOCUMENTS" and f.status != "resolved"
    )
    resolved_count = sum(1 for f in findings if f.status == "resolved")
    remaining_count = sum(1 for f in findings if f.status != "resolved")

    if missing_required and critical_count == 0 and warning_count == 0:
        return ReadinessIndicator(
            score=None,
            category="assessment_incomplete",
            label="Assessment incomplete",
            documents_analyzed=len(documents),
            missing_requirements_count=len(missing_required),
        )

    score = max(0, min(100, 100 - critical_count * 25 - warning_count * 10 - info_count * 2))

    if score <= 49:
        category: ReadinessCategory = "significant_issues"
        label = "Significant issues detected"
    elif score <= 79:
        category = "further_review_required"
        label = "Further review required"
    elif score <= 99:
        category = "minor_issues"
        label = "Minor issues or review remaining"
    else:
        category = "no_issues_detected"
        label = "No issues detected by configured checks"

    return ReadinessIndicator(
        score=score,
        category=category,
        label=label,
        documents_analyzed=len(documents),
        critical_count=critical_count,
        warning_count=warning_count,
        informational_count=info_count,
        missing_requirements_count=missing_req_count,
        resolved_count=resolved_count,
        remaining_count=remaining_count,
    )
