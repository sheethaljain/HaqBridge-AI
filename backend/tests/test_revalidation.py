"""Tests for document revalidation diff and false-resolution prevention."""

from datetime import date
from app.schemas.analysis import InvestigationResult, ReadinessIndicator
from app.services.case_service import load_schemes
from app.services.revalidation_service import compute_revalidation_diff
from app.validators.contradiction_engine import run_deterministic_validation
from app.validators.readiness import compute_readiness
from tests.test_validator import _field, _make_doc


def test_revalidation_resolves_discrepancies_and_detects_new_note():
    scheme = load_schemes()[0]
    doc1 = _make_doc(
        "d1",
        "slot_app",
        "doc1.pdf",
        "scholarship_application",
        applicant_name="Aarav Dev Rao",
        annual_income="INR 1,20,000",
        income_currency="INR",
        income_period="FY 2025-2026",
        submission_date="10 September 2026",
    )
    doc2_old = _make_doc(
        "d2",
        "slot_inc",
        "doc2_old.pdf",
        "income_certificate",
        applicant_name="Arav Dev Rao",
        annual_income="INR 1,80,000",
        income_currency="INR",
        income_period="FY 2025-2026",
        issue_date="01 August 2026",
        expiry_date="31 March 2027",
    )
    old_findings = run_deterministic_validation([doc1, doc2_old], scheme, evaluation_today=date(2026, 12, 11))
    old_readiness = compute_readiness([doc1, doc2_old], old_findings, scheme)

    prev_analysis = InvestigationResult(
        analysis_id="a1",
        case_id="case-1",
        scheme_id=scheme["scheme_id"],
        scheme_name=scheme["scheme_name"],
        scheme_disclaimer=scheme["disclaimer_label"],
        findings=old_findings,
        readiness=old_readiness,
        created_at="2026-12-11T00:00:00Z",
    )

    doc4_corrected = _make_doc(
        "d4",
        "slot_inc",
        "doc4_corrected.pdf",
        "income_certificate",
        applicant_name="Aarav Dev Rao",
        annual_income="INR 1,20,000",
        income_currency="INR",
        income_period="FY 2025-2026",
        issue_date="05 October 2026",
        expiry_date="31 March 2027",
    )
    new_findings = run_deterministic_validation([doc1, doc4_corrected], scheme, evaluation_today=date(2026, 12, 11))
    new_readiness = compute_readiness([doc1, doc4_corrected], new_findings, scheme)

    adjusted, diff = compute_revalidation_diff(
        previous_analysis=prev_analysis,
        current_analysis_id="a2",
        old_doc=doc2_old,
        replacement_doc=doc4_corrected,
        new_findings=new_findings,
        new_readiness_score=new_readiness.score,
        new_readiness_label=new_readiness.label,
    )

    resolved_ids = {r.finding_id for r in diff.resolved_findings}
    assert "RULE_NAME_CONSISTENCY::slot_app+slot_inc::applicant_name" in resolved_ids
    assert "RULE_INCOME_CONSISTENCY::slot_app+slot_inc::annual_income" in resolved_ids
    assert any(n.finding_id == "RULE_ISSUE_BEFORE_SUBMISSION::slot_inc::issue_date" for n in diff.new_findings)
    assert new_readiness.score > old_readiness.score
    assert any(f.status == "resolved" for f in adjusted)


def test_missing_replacement_field_cannot_falsely_resolve():
    scheme = load_schemes()[0]
    doc1 = _make_doc(
        "d1",
        "slot_app",
        "doc1.pdf",
        "scholarship_application",
        applicant_name="Aarav Dev Rao",
        annual_income="120000",
        income_currency="INR",
        income_period="FY 2025-2026",
        submission_date="10 September 2026",
    )
    doc2_old = _make_doc(
        "d2",
        "slot_inc",
        "doc2_old.pdf",
        "income_certificate",
        applicant_name="Aarav Dev Rao",
        annual_income="180000",
        income_currency="INR",
        income_period="FY 2025-2026",
        issue_date="01 August 2026",
        expiry_date="31 March 2027",
    )
    old_findings = run_deterministic_validation([doc1, doc2_old], scheme, evaluation_today=date(2026, 12, 11))
    prev_analysis = InvestigationResult(
        analysis_id="a1",
        case_id="case-1",
        scheme_id=scheme["scheme_id"],
        scheme_name=scheme["scheme_name"],
        scheme_disclaimer=scheme["disclaimer_label"],
        findings=old_findings,
        readiness=ReadinessIndicator(score=75, category="further_review_required", label="Further review required"),
        created_at="2026-12-11T00:00:00Z",
    )

    # Replacement missing annual_income!
    doc_blank = _make_doc(
        "d_blank",
        "slot_inc",
        "blank_cert.pdf",
        "income_certificate",
        applicant_name="Aarav Dev Rao",
        annual_income=_field(None, status="missing"),
        issue_date="01 August 2026",
        expiry_date="31 March 2027",
    )
    new_findings = run_deterministic_validation([doc1, doc_blank], scheme, evaluation_today=date(2026, 12, 11))
    adjusted, diff = compute_revalidation_diff(
        previous_analysis=prev_analysis,
        current_analysis_id="a2",
        old_doc=doc2_old,
        replacement_doc=doc_blank,
        new_findings=new_findings,
        new_readiness_score=80,
        new_readiness_label="Minor issues",
    )
    assert len(diff.resolved_findings) == 0
    assert len(diff.needs_review_findings) >= 1
    assert any(f.status == "needs_review" for f in adjusted)
