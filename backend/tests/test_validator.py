"""Tests for deterministic cross-document & scheme validator."""

from datetime import date
from app.schemas.document import DocumentRecord
from app.schemas.extraction import DocumentExtraction, ExtractedField, ExtractedFields
from app.services.case_service import load_schemes
from app.validators.contradiction_engine import run_deterministic_validation
from app.validators.readiness import compute_readiness


def _field(val, status="extracted"):
    return ExtractedField(
        value=val,
        confidence=0.95 if status == "extracted" else None,
        source_snippet=str(val) if val is not None else None,
        page_number=1 if val is not None else None,
        status=status,
    )


def _make_doc(doc_id: str, slot_id: str, filename: str, doc_type: str, **field_vals) -> DocumentRecord:
    fields = ExtractedFields()
    for k, v in field_vals.items():
        if isinstance(v, ExtractedField):
            setattr(fields, k, v)
        else:
            setattr(fields, k, _field(v))
    ext = DocumentExtraction(document_id=doc_id, document_type=doc_type, fields=fields)
    return DocumentRecord(
        id=doc_id,
        case_id="case-1",
        slot_id=slot_id,
        version=1,
        original_filename=filename,
        mime_type="application/pdf",
        file_hash=f"hash-{doc_id}",
        file_size=1024,
        document_type=doc_type,
        active=True,
        created_at="2026-10-01T00:00:00Z",
        preview_url=f"/api/cases/case-1/documents/{doc_id}/preview",
        original_extraction=ext,
        confirmed_extraction=ext,
    )


def test_demo_discrepancies_detected():
    scheme = load_schemes()[0]
    doc1 = _make_doc(
        "d1",
        "slot_app",
        "doc1_scholarship_application.pdf",
        "scholarship_application",
        applicant_name="Aarav Dev Rao",
        date_of_birth="15 June 2005",
        annual_income="INR 1,20,000",
        income_currency="INR",
        income_period="FY 2025-2026",
        submission_date="10 September 2026",
    )
    doc2 = _make_doc(
        "d2",
        "slot_inc",
        "doc2_incorrect_income_certificate.pdf",
        "income_certificate",
        applicant_name="Arav Dev Rao",
        annual_income="INR 1,80,000",
        income_currency="INR",
        income_period="FY 2025-2026",
        issue_date="01 August 2026",
        expiry_date="31 March 2027",
    )
    doc3 = _make_doc(
        "d3",
        "slot_rej",
        "doc3_rejection_notice.pdf",
        "rejection_notice",
        applicant_name="Aarav Dev Rao",
    )

    findings = run_deterministic_validation([doc1, doc2, doc3], scheme, evaluation_today=date(2026, 12, 11))
    rule_ids = {f.rule_id for f in findings}
    assert "RULE_NAME_CONSISTENCY" in rule_ids
    assert "RULE_INCOME_CONSISTENCY" in rule_ids
    inc_finding = next(f for f in findings if f.rule_id == "RULE_INCOME_CONSISTENCY")
    assert inc_finding.severity == "critical"
    assert inc_finding.metadata["difference_amount"] == 60000.0

    readiness = compute_readiness([doc1, doc2, doc3], findings, scheme)
    assert readiness.score is not None and readiness.score < 80


def test_certificate_expired_at_submission_vs_later():
    scheme = load_schemes()[0]
    app_doc = _make_doc(
        "d1",
        "slot_app",
        "app.pdf",
        "scholarship_application",
        applicant_name="Aarav Dev Rao",
        annual_income="120000",
        income_currency="INR",
        income_period="FY 2025-2026",
        submission_date="10 September 2026",
    )
    # Expired on 2026-10-01 -> valid at submission 2026-09-10, expired by 2026-12-11
    cert_valid_at_sub = _make_doc(
        "d2",
        "slot_inc",
        "cert.pdf",
        "income_certificate",
        applicant_name="Aarav Dev Rao",
        annual_income="120000",
        income_currency="INR",
        income_period="FY 2025-2026",
        issue_date="01 August 2026",
        expiry_date="01 October 2026",
    )
    findings = run_deterministic_validation(
        [app_doc, cert_valid_at_sub], scheme, evaluation_today=date(2026, 12, 11)
    )
    exp = next(f for f in findings if f.rule_id == "RULE_CERTIFICATE_EXPIRY")
    assert exp.type == "certificate_expired_for_current_readiness"
    assert exp.severity == "warning"

    # Expired before submission
    cert_expired_before_sub = _make_doc(
        "d2b",
        "slot_inc",
        "cert_old.pdf",
        "income_certificate",
        applicant_name="Aarav Dev Rao",
        annual_income="120000",
        income_currency="INR",
        income_period="FY 2025-2026",
        issue_date="01 April 2025",
        expiry_date="31 March 2026",
    )
    findings2 = run_deterministic_validation(
        [app_doc, cert_expired_before_sub], scheme, evaluation_today=date(2026, 12, 11)
    )
    exp2 = next(f for f in findings2 if f.rule_id == "RULE_CERTIFICATE_EXPIRY")
    assert exp2.type == "certificate_expired_at_submission"
    assert exp2.severity == "critical"


def test_missing_required_unknown_and_uncertain_fields():
    scheme = load_schemes()[0]
    unknown_doc = _make_doc(
        "d1",
        "slot_1",
        "mystery.pdf",
        "unknown",
        applicant_name=_field(None, status="uncertain"),
    )
    findings = run_deterministic_validation([unknown_doc], scheme, evaluation_today=date(2026, 12, 11))
    types = {f.type for f in findings}
    assert "missing_required_document" in types
    assert "unexpected_or_unknown_document_type" in types
    assert "uncertain_or_unreadable_field" in types
