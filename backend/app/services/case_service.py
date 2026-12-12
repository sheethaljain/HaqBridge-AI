"""Case, scheme, demo loading, and persistence service."""

from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import uuid

from app.config import Settings, get_settings
from app.database import db_session
from app.errors import AppError
from app.schemas.analysis import (
    InvestigationResult,
    ReadinessIndicator,
    RevalidationDiff,
    RootCauseAnalysis,
)
from app.schemas.case import CaseDetail, CaseSummary
from app.schemas.document import DocumentRecord
from app.schemas.extraction import DocumentExtraction
from app.schemas.finding import Finding
from app.schemas.recovery import RecoveryRoadmap
from app.services.document_service import store_document_bytes
from app.services.telemetry_service import list_case_gemini_logs

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_schemes() -> list[dict]:
    path = DATA_DIR / "sample_scholarship.json"
    scheme = json.loads(path.read_text(encoding="utf-8"))
    return [scheme]


def get_scheme(scheme_id: str) -> dict:
    for scheme in load_schemes():
        if scheme["scheme_id"] == scheme_id:
            return scheme
    raise AppError(
        error_code="SCHEME_NOT_FOUND",
        message=f"Scheme configuration '{scheme_id}' was not found.",
        status_code=404,
    )


def create_case(
    *,
    scheme_id: str = "haqbridge-sample-scholarship-2026",
    title: str | None = None,
    is_demo: bool = False,
    settings: Settings | None = None,
) -> CaseDetail:
    scheme = get_scheme(scheme_id)
    case_id = str(uuid.uuid4())
    now = utc_now_iso()
    resolved_title = (title or "").strip() or (
        "Demo Case: Aarav Dev Rao Scholarship Review"
        if is_demo
        else f"Investigation — {scheme['scheme_name']}"
    )

    cfg = settings or get_settings()
    with db_session(cfg) as conn:
        conn.execute(
            """
            INSERT INTO cases (id, scheme_id, title, status, is_demo, created_at, updated_at, current_analysis_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, NULL)
            """,
            (case_id, scheme_id, resolved_title, "uploaded" if is_demo else "created", 1 if is_demo else 0, now, now),
        )

    return get_case_detail(case_id, cfg)


def _row_to_document_record(row: dict, extraction_row: dict | None) -> DocumentRecord:
    orig_ext = None
    conf_ext = None
    if extraction_row:
        orig_ext = DocumentExtraction.model_validate_json(extraction_row["original_extraction_json"])
        conf_ext = DocumentExtraction.model_validate_json(extraction_row["confirmed_extraction_json"])

    return DocumentRecord(
        id=row["id"],
        case_id=row["case_id"],
        slot_id=row["slot_id"],
        version=row["version"],
        original_filename=row["original_filename"],
        mime_type=row["mime_type"],
        file_hash=row["file_hash"],
        file_size=row["file_size"],
        document_type=row["document_type"],
        active=bool(row["active"]),
        created_at=row["created_at"],
        preview_url=f"/api/cases/{row['case_id']}/documents/{row['id']}/preview",
        original_extraction=orig_ext,
        confirmed_extraction=conf_ext,
    )


def _analysis_row_to_result(row: dict, scheme: dict) -> InvestigationResult:
    findings = [Finding.model_validate(item) for item in json.loads(row["findings_json"])]
    root_cause_data = json.loads(row["root_causes_json"]) if row["root_causes_json"] else None
    roadmap_data = json.loads(row["roadmap_json"]) if row["roadmap_json"] else None
    diff_data = json.loads(row["revalidation_diff_json"]) if row["revalidation_diff_json"] else None
    checklist_data = json.loads(row["checklist_state_json"]) if row["checklist_state_json"] else {}

    # Compute readiness breakdown from findings + stored score/status
    critical_count = sum(1 for f in findings if f.severity == "critical" and f.status != "resolved")
    warning_count = sum(1 for f in findings if f.severity == "warning" and f.status != "resolved")
    info_count = sum(1 for f in findings if f.severity == "informational" and f.status != "resolved")
    missing_req_count = sum(
        1 for f in findings if f.rule_id == "RULE_REQUIRED_DOCUMENTS" and f.status != "resolved"
    )
    resolved_count = sum(1 for f in findings if f.status == "resolved")
    remaining_count = sum(1 for f in findings if f.status != "resolved")

    status_key = row["readiness_status"]
    label_map = {
        "assessment_incomplete": "Assessment incomplete",
        "significant_issues": "Significant issues detected",
        "further_review_required": "Further review required",
        "minor_issues": "Minor issues or review remaining",
        "no_issues_detected": "No issues detected by configured checks",
    }

    ai_status = {}
    ai_errors = {}
    if root_cause_data and "_stage_meta" in root_cause_data:
        ai_status["root_cause"] = root_cause_data["_stage_meta"].get("status", "ok")
        if root_cause_data["_stage_meta"].get("error"):
            ai_errors["root_cause"] = root_cause_data["_stage_meta"]["error"]
        root_cause_obj = (
            RootCauseAnalysis.model_validate(root_cause_data["data"])
            if root_cause_data.get("data")
            else None
        )
    else:
        root_cause_obj = RootCauseAnalysis.model_validate(root_cause_data) if root_cause_data else None
        ai_status["root_cause"] = "ok" if root_cause_obj else "unavailable"

    if roadmap_data and "_stage_meta" in roadmap_data:
        ai_status["roadmap"] = roadmap_data["_stage_meta"].get("status", "ok")
        if roadmap_data["_stage_meta"].get("error"):
            ai_errors["roadmap"] = roadmap_data["_stage_meta"]["error"]
        roadmap_obj = (
            RecoveryRoadmap.model_validate(roadmap_data["data"])
            if roadmap_data.get("data")
            else None
        )
    else:
        roadmap_obj = RecoveryRoadmap.model_validate(roadmap_data) if roadmap_data else None
        ai_status["roadmap"] = "ok" if roadmap_obj else "unavailable"

    return InvestigationResult(
        analysis_id=row["id"],
        case_id=row["case_id"],
        scheme_id=scheme["scheme_id"],
        scheme_name=scheme["scheme_name"],
        scheme_disclaimer=scheme["disclaimer_label"],
        findings=findings,
        readiness=ReadinessIndicator(
            score=row["readiness_score"],
            category=status_key,
            label=label_map.get(status_key, status_key),
            documents_analyzed=diff_data.get("documents_analyzed", 0) if isinstance(diff_data, dict) else 0,
            critical_count=critical_count,
            warning_count=warning_count,
            informational_count=info_count,
            missing_requirements_count=missing_req_count,
            resolved_count=resolved_count,
            remaining_count=remaining_count,
        ),
        root_cause_analysis=root_cause_obj,
        recovery_roadmap=roadmap_obj,
        ai_stage_status=ai_status,
        ai_stage_errors=ai_errors,
        revalidation_diff=(
            RevalidationDiff.model_validate(diff_data)
            if diff_data and "previous_analysis_id" in diff_data
            else None
        ),
        checklist_state=checklist_data,
        created_at=row["created_at"],
    )


def get_case_detail(case_id: str, settings: Settings | None = None) -> CaseDetail:
    cfg = settings or get_settings()
    with db_session(cfg) as conn:
        case_row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
        if not case_row:
            raise AppError(error_code="CASE_NOT_FOUND", message="Investigation case not found.", status_code=404)

        doc_rows = conn.execute(
            "SELECT * FROM documents WHERE case_id = ? ORDER BY created_at ASC, version ASC",
            (case_id,),
        ).fetchall()

        ext_rows = conn.execute(
            """
            SELECT e.* FROM extractions e
            JOIN documents d ON d.id = e.document_id
            WHERE d.case_id = ?
            """,
            (case_id,),
        ).fetchall()
        ext_by_doc = {r["document_id"]: dict(r) for r in ext_rows}

        current_analysis_row = None
        previous_analysis_row = None
        if case_row["current_analysis_id"]:
            current_analysis_row = conn.execute(
                "SELECT * FROM analyses WHERE id = ?",
                (case_row["current_analysis_id"],),
            ).fetchone()
            if current_analysis_row and current_analysis_row["previous_analysis_id"]:
                previous_analysis_row = conn.execute(
                    "SELECT * FROM analyses WHERE id = ?",
                    (current_analysis_row["previous_analysis_id"],),
                ).fetchone()

    scheme = get_scheme(case_row["scheme_id"])
    active_docs: list[DocumentRecord] = []
    inactive_docs: list[DocumentRecord] = []
    for d in doc_rows:
        rec = _row_to_document_record(dict(d), ext_by_doc.get(d["id"]))
        if rec.active:
            active_docs.append(rec)
        else:
            inactive_docs.append(rec)

    current_analysis = (
        _analysis_row_to_result(dict(current_analysis_row), scheme) if current_analysis_row else None
    )
    if current_analysis:
        current_analysis.readiness.documents_analyzed = len(active_docs)

    previous_analysis = (
        _analysis_row_to_result(dict(previous_analysis_row), scheme) if previous_analysis_row else None
    )

    return CaseDetail(
        id=case_row["id"],
        scheme_id=case_row["scheme_id"],
        scheme_name=scheme["scheme_name"],
        scheme_disclaimer=scheme["disclaimer_label"],
        title=case_row["title"],
        status=case_row["status"],
        is_demo=bool(case_row["is_demo"]),
        created_at=case_row["created_at"],
        updated_at=case_row["updated_at"],
        documents=active_docs,
        inactive_documents=inactive_docs,
        current_analysis=current_analysis,
        previous_analysis=previous_analysis,
        gemini_logs=list_case_gemini_logs(case_id, cfg),
    )


def list_cases(settings: Settings | None = None) -> list[CaseSummary]:
    cfg = settings or get_settings()
    with db_session(cfg) as conn:
        rows = conn.execute(
            """
            SELECT c.*,
                   (SELECT COUNT(*) FROM documents d WHERE d.case_id = c.id AND d.active = 1) AS doc_count,
                   a.readiness_score AS readiness_score,
                   a.readiness_status AS readiness_status
            FROM cases c
            LEFT JOIN analyses a ON a.id = c.current_analysis_id
            ORDER BY c.updated_at DESC
            """
        ).fetchall()

    return [
        CaseSummary(
            id=r["id"],
            scheme_id=r["scheme_id"],
            title=r["title"],
            status=r["status"],
            is_demo=bool(r["is_demo"]),
            document_count=r["doc_count"] or 0,
            readiness_score=r["readiness_score"],
            readiness_status=r["readiness_status"],
            created_at=r["created_at"],
            updated_at=r["updated_at"],
        )
        for r in rows
    ]


def delete_case(case_id: str, settings: Settings | None = None) -> None:
    cfg = settings or get_settings()
    with db_session(cfg) as conn:
        existing = conn.execute("SELECT id FROM cases WHERE id = ?", (case_id,)).fetchone()
        if not existing:
            raise AppError(error_code="CASE_NOT_FOUND", message="Case not found.", status_code=404)
        conn.execute("DELETE FROM cases WHERE id = ?", (case_id,))

    case_dir = (cfg.resolved_upload_dir / case_id).resolve()
    if case_dir.is_relative_to(cfg.resolved_upload_dir) and case_dir.exists():
        shutil.rmtree(case_dir, ignore_errors=True)


def load_demo_case(settings: Settings | None = None) -> CaseDetail:
    cfg = settings or get_settings()
    demo_dir = cfg.demo_data_dir
    demo_files = [
        ("slot_application", demo_dir / "doc1_scholarship_application.pdf"),
        ("slot_income_cert", demo_dir / "doc2_incorrect_income_certificate.pdf"),
        ("slot_rejection", demo_dir / "doc3_rejection_notice.pdf"),
    ]
    for _slot, path in demo_files:
        if not path.is_file():
            raise AppError(
                error_code="DEMO_DOCUMENTS_MISSING",
                message="Synthetic demo documents have not been generated yet.",
                status_code=500,
            )

    case = create_case(
        scheme_id="haqbridge-sample-scholarship-2026",
        title="Demo Case: Aarav Dev Rao (Fictional Scholarship Application)",
        is_demo=True,
        settings=cfg,
    )

    for slot_id, path in demo_files:
        store_document_bytes(
            case_id=case.id,
            original_filename=path.name,
            content_type="application/pdf",
            data=path.read_bytes(),
            slot_id=slot_id,
            version=1,
            active=True,
            settings=cfg,
        )

    return get_case_detail(case.id, cfg)
