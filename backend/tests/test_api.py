"""API integration tests for health, cases, upload validation, demo load, and deletion."""

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import init_db
from app.main import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    settings = get_settings()
    init_db(settings)
    app = create_app()
    with TestClient(app) as tc:
        yield tc
    get_settings.cache_clear()


def test_health_and_schemes(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database_status"] == "ok"
    assert body["gemini_configured"] is False

    schemes = client.get("/api/schemes").json()["schemes"]
    assert len(schemes) == 1
    assert schemes[0]["scheme_id"] == "haqbridge-sample-scholarship-2026"


def test_case_lifecycle_upload_validation_and_deletion(client: TestClient):
    # Create case
    c_res = client.post("/api/cases", json={"title": "Test Case"})
    assert c_res.status_code == 201
    case_id = c_res.json()["id"]

    # Invalid case returns 404 structured error
    nf = client.get("/api/cases/non-existent-id")
    assert nf.status_code == 404
    assert nf.json()["error_code"] == "CASE_NOT_FOUND"

    # Reject empty upload
    empty_res = client.post(
        f"/api/cases/{case_id}/documents",
        files={"files": ("empty.pdf", b"", "application/pdf")},
    )
    assert empty_res.status_code == 400
    assert empty_res.json()["error_code"] == "EMPTY_UPLOAD"

    # Reject spoofed PDF signature
    bad_sig = client.post(
        f"/api/cases/{case_id}/documents",
        files={"files": ("fake.pdf", b"NOTAPDFDATA", "application/pdf")},
    )
    assert bad_sig.status_code == 400
    assert bad_sig.json()["error_code"] == "INVALID_FILE_SIGNATURE"

    # Reject unsupported extension
    bad_ext = client.post(
        f"/api/cases/{case_id}/documents",
        files={"files": ("script.exe", b"MZ123", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400
    assert bad_ext.json()["error_code"] == "UNSUPPORTED_FILE_TYPE"

    # Valid PDF upload succeeds & previews
    valid_pdf = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF"
    up_res = client.post(
        f"/api/cases/{case_id}/documents",
        files={"files": ("valid_app.pdf", valid_pdf, "application/pdf")},
    )
    assert up_res.status_code == 200
    doc_id = up_res.json()[0]["id"]

    prev = client.get(f"/api/cases/{case_id}/documents/{doc_id}/preview")
    assert prev.status_code == 200
    assert prev.headers["content-type"].startswith("application/pdf")

    # Delete case cleans up
    del_res = client.delete(f"/api/cases/{case_id}")
    assert del_res.status_code == 200
    assert client.get(f"/api/cases/{case_id}").status_code == 404


def test_demo_load_loads_three_documents_only(client: TestClient):
    res = client.post("/api/demo/load")
    assert res.status_code == 201
    case = res.json()
    assert case["is_demo"] is True
    assert len(case["documents"]) == 3
    names = [d["original_filename"] for d in case["documents"]]
    assert "doc1_scholarship_application.pdf" in names
    assert "doc2_incorrect_income_certificate.pdf" in names
    assert "doc3_rejection_notice.pdf" in names
    assert "doc4_corrected_income_certificate.pdf" not in names

    corr = client.get("/api/demo/corrected-document")
    assert corr.status_code == 200
    assert corr.content.startswith(b"%PDF-")


def test_root_cause_sanitization_and_partial_ai_failure_preservation(client: TestClient, monkeypatch):
    from app.errors import AppError
    from app.schemas.analysis import RootCause, RootCauseAnalysis
    from app.schemas.extraction import DocumentExtraction, ExtractedField, ExtractedFields
    from app.schemas.recovery import RecoveryAction, RecoveryRoadmap

    # Load demo case
    case_id = client.post("/api/demo/load").json()["id"]
    case = client.get(f"/api/cases/{case_id}").json()
    docs = case["documents"]
    d1, d2, d3 = docs[0]["id"], docs[1]["id"], docs[2]["id"]

    def _f(v):
        return ExtractedField(value=v, confidence=0.95, source_snippet=f"Snippet: {v}", page_number=1, status="extracted")

    mock_exts = {
        d1: DocumentExtraction(
            document_id=d1,
            document_type="scholarship_application",
            fields=ExtractedFields(
                applicant_name=_f("Aarav Dev Rao"),
                date_of_birth=_f("15 June 2005"),
                annual_income=_f("INR 1,20,000"),
                income_currency=_f("INR"),
                income_period=_f("FY 2025-2026"),
                submission_date=_f("10 September 2026"),
            ),
        ),
        d2: DocumentExtraction(
            document_id=d2,
            document_type="income_certificate",
            fields=ExtractedFields(
                applicant_name=_f("Arav Dev Rao"),
                annual_income=_f("INR 1,80,000"),
                income_currency=_f("INR"),
                income_period=_f("FY 2025-2026"),
                issue_date=_f("01 August 2026"),
                expiry_date=_f("31 March 2027"),
            ),
        ),
        d3: DocumentExtraction(
            document_id=d3,
            document_type="rejection_notice",
            fields=ExtractedFields(applicant_name=_f("Aarav Dev Rao")),
            rejection_reason="Inconsistencies in records.",
        ),
    }

    monkeypatch.setattr(
        "app.services.investigation_service.extract_documents_with_gemini",
        lambda **kwargs: (mock_exts, {"cached": False}),
    )

    ext_res = client.post(f"/api/cases/{case_id}/extract")
    assert ext_res.status_code == 200

    # Simulate Gemini root-cause failure after deterministic validation succeeds
    def _fail_rc(**kwargs):
        raise AppError("GEMINI_RATE_LIMIT", "Rate limit exceeded", status_code=429, retryable=True)

    monkeypatch.setattr("app.services.investigation_service.analyze_root_causes_with_gemini", _fail_rc)
    monkeypatch.setattr(
        "app.services.investigation_service.generate_recovery_roadmap_with_gemini",
        lambda **kwargs: (
            RecoveryRoadmap(
                summary="Verify records.",
                actions=[
                    RecoveryAction(
                        id="act_1",
                        order=1,
                        title="Verify income",
                        description="Check income.",
                        finding_ids=["RULE_INCOME_CONSISTENCY::slot_application+slot_income_cert::annual_income", "FAKE_FINDING"],
                        document_ids=[d2, "FAKE_DOC"],
                        verification_instruction="Check official record.",
                    )
                ],
            ),
            {"cached": False},
        ),
    )

    an_res = client.post(f"/api/cases/{case_id}/analyze")
    assert an_res.status_code == 200
    body = an_res.json()
    assert len(body["findings"]) >= 2
    assert body["ai_stage_status"]["root_cause"] == "error"
    assert body["ai_stage_status"]["roadmap"] == "ok"

    # Verify roadmap sanitization strips hallucinated finding_ids and document_ids
    from app.gemini.roadmap import _sanitize_roadmap
    from app.gemini.root_cause import _sanitize_root_cause_analysis
    from app.services.case_service import get_case_detail

    case_obj = get_case_detail(case_id)
    raw_rm = RecoveryRoadmap(
        summary="Verify records.",
        actions=[
            RecoveryAction(
                id="act_1",
                order=1,
                title="Verify income",
                description="Check income.",
                finding_ids=["RULE_INCOME_CONSISTENCY::slot_application+slot_income_cert::annual_income", "FAKE_FINDING"],
                document_ids=[d2, "FAKE_DOC"],
                verification_instruction="Check official record.",
            )
        ],
    )
    san_rm = _sanitize_roadmap(raw_rm, case_obj.documents, case_obj.current_analysis.findings)
    assert "FAKE_FINDING" not in san_rm.actions[0].finding_ids
    assert "FAKE_DOC" not in san_rm.actions[0].document_ids
    raw_rc = RootCauseAnalysis(
        summary="Likely mismatch.",
        root_causes=[
            RootCause(
                id="rc_1",
                title="Income mismatch",
                explanation="Application states 120000 while certificate states 180000.",
                likelihood="high",
                finding_ids=["RULE_INCOME_CONSISTENCY::slot_application+slot_income_cert::annual_income", "NON_EXISTENT"],
                evidence=[
                    {"document_id": d2, "field_name": "annual_income", "observed_value": "999999", "source_snippet": "INVENTED QUOTE", "page_number": 99},
                    {"document_id": "BAD_DOC", "field_name": "annual_income", "observed_value": "123", "source_snippet": "BAD", "page_number": 1},
                ],
            )
        ],
    )
    sanitized = _sanitize_root_cause_analysis(raw_rc, case_obj.documents, case_obj.current_analysis.findings)
    assert sanitized.root_causes[0].finding_ids == ["RULE_INCOME_CONSISTENCY::slot_application+slot_income_cert::annual_income"]
    assert len(sanitized.root_causes[0].evidence) == 1
    assert sanitized.root_causes[0].evidence[0].source_snippet == "Snippet: INR 1,80,000"
    assert sanitized.root_causes[0].evidence[0].observed_value == "INR 1,80,000"

