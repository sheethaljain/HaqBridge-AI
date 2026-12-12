"""Investigation orchestration service: extraction review, deterministic validation, and Gemini analysis."""

from datetime import datetime, timezone
import json
import uuid

from app.config import Settings, get_settings
from app.database import db_session
from app.gemini.extraction import extract_documents_with_gemini
from app.gemini.roadmap import generate_recovery_roadmap_with_gemini
from app.gemini.root_cause import analyze_root_causes_with_gemini
from app.errors import AppError
from app.schemas.analysis import (
    InvestigationResult,
    RootCauseAnalysis,
)
from app.schemas.document import DocumentRecord
from app.schemas.extraction import DocumentExtraction, ExtractionConfirmRequest
from app.schemas.finding import Finding
from app.schemas.recovery import RecoveryRoadmap
from app.services.case_service import get_case_detail, get_scheme
from app.services.document_service import save_extraction
from app.validators.contradiction_engine import run_deterministic_validation
from app.validators.readiness import compute_readiness


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_case_extraction(case_id: str, settings: Settings | None = None) -> dict:
    cfg = settings or get_settings()
    case = get_case_detail(case_id, cfg)
    if not case.documents:
        raise AppError(
            error_code="NO_DOCUMENTS",
            message="Upload at least one document before running extraction.",
            status_code=400,
        )

    extractions, meta = extract_documents_with_gemini(
        case_id=case_id,
        documents=case.documents,
        is_demo_case=case.is_demo,
        settings=cfg,
    )

    for doc_id, ext in extractions.items():
        save_extraction(
            document_id=doc_id,
            extraction=ext,
            model_name=cfg.gemini_model,
            settings=cfg,
        )

    with db_session(cfg) as conn:
        conn.execute(
            "UPDATE cases SET status = ?, updated_at = ? WHERE id = ?",
            ("extracted", utc_now_iso(), case_id),
        )

    return {"case": get_case_detail(case_id, cfg), "meta": meta}


def confirm_case_extractions(
    case_id: str,
    payload: ExtractionConfirmRequest,
    settings: Settings | None = None,
) -> None:
    cfg = settings or get_settings()
    case = get_case_detail(case_id, cfg)
    doc_map = {d.id: d for d in case.documents}
    # Also allow editing staged inactive replacement documents
    for d in case.inactive_documents:
        doc_map[d.id] = d

    now = utc_now_iso()
    with db_session(cfg) as conn:
        for item in payload.extractions:
            doc = doc_map.get(item.document_id)
            if not doc:
                raise AppError(
                    error_code="DOCUMENT_NOT_FOUND",
                    message=f"Document '{item.document_id}' does not belong to this case.",
                    status_code=404,
                )
            base_ext = doc.confirmed_extraction or doc.original_extraction
            if not base_ext:
                base_ext = DocumentExtraction(document_id=doc.id, document_type=item.document_type or "unknown")

            updated_fields = base_ext.fields.model_copy(deep=True)
            orig_fields = doc.original_extraction.fields if doc.original_extraction else base_ext.fields

            for fname, new_field in item.fields.items():
                if hasattr(updated_fields, fname):
                    orig_f = getattr(orig_fields, fname, None)
                    edited = new_field.user_edited
                    if orig_f is not None:
                        if str(orig_f.value or "") != str(new_field.value or "") or orig_f.status != new_field.status:
                            edited = True
                    new_field_copy = new_field.model_copy(update={"user_edited": edited})
                    setattr(updated_fields, fname, new_field_copy)

            new_doc_type = item.document_type or base_ext.document_type
            updated_ext = DocumentExtraction(
                document_id=doc.id,
                document_type=new_doc_type,
                fields=updated_fields,
                rejection_reason=(
                    item.rejection_reason
                    if item.rejection_reason is not None
                    else base_ext.rejection_reason
                ),
                relevant_text=base_ext.relevant_text,
                warnings=base_ext.warnings,
            )

            conn.execute(
                "UPDATE documents SET document_type = ? WHERE id = ?",
                (new_doc_type, doc.id),
            )
            conn.execute(
                "UPDATE extractions SET confirmed_extraction_json = ?, updated_at = ? WHERE document_id = ?",
                (updated_ext.model_dump_json(), now, doc.id),
            )

        conn.execute(
            "UPDATE cases SET status = ?, updated_at = ? WHERE id = ?",
            ("confirmed", now, case_id),
        )


def _persist_analysis_snapshot(
    *,
    analysis_id: str,
    case_id: str,
    previous_analysis_id: str | None,
    findings: list[Finding],
    root_cause_obj: RootCauseAnalysis | None,
    root_cause_meta: dict,
    roadmap_obj: RecoveryRoadmap | None,
    roadmap_meta: dict,
    readiness_score: int | None,
    readiness_status: str,
    revalidation_diff_dict: dict | None,
    checklist_state: dict[str, bool],
    settings: Settings,
) -> None:
    now = utc_now_iso()
    findings_json = json.dumps([f.model_dump(mode="json") for f in findings], ensure_ascii=False)
    rc_payload = json.dumps(
        {
            "_stage_meta": root_cause_meta,
            "data": root_cause_obj.model_dump(mode="json") if root_cause_obj else None,
        },
        ensure_ascii=False,
    )
    rm_payload = json.dumps(
        {
            "_stage_meta": roadmap_meta,
            "data": roadmap_obj.model_dump(mode="json") if roadmap_obj else None,
        },
        ensure_ascii=False,
    )
    diff_json = json.dumps(revalidation_diff_dict, ensure_ascii=False) if revalidation_diff_dict else None
    checklist_json = json.dumps(checklist_state, ensure_ascii=False)

    with db_session(settings) as conn:
        existing = conn.execute("SELECT id FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE analyses
                SET findings_json = ?, root_causes_json = ?, roadmap_json = ?,
                    revalidation_diff_json = ?, checklist_state_json = ?,
                    readiness_score = ?, readiness_status = ?
                WHERE id = ?
                """,
                (
                    findings_json,
                    rc_payload,
                    rm_payload,
                    diff_json,
                    checklist_json,
                    readiness_score,
                    readiness_status,
                    analysis_id,
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO analyses (
                    id, case_id, previous_analysis_id, findings_json, root_causes_json,
                    roadmap_json, revalidation_diff_json, translations_json, grievance_letter_text,
                    checklist_state_json, readiness_score, readiness_status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?, ?, ?)
                """,
                (
                    analysis_id,
                    case_id,
                    previous_analysis_id,
                    findings_json,
                    rc_payload,
                    rm_payload,
                    diff_json,
                    checklist_json,
                    readiness_score,
                    readiness_status,
                    now,
                ),
            )
            conn.execute("DELETE FROM findings WHERE analysis_id = ?", (analysis_id,))
            for f in findings:
                conn.execute(
                    """
                    INSERT INTO findings (id, analysis_id, stable_finding_id, rule_id, severity, status, finding_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        analysis_id,
                        f.id,
                        f.rule_id,
                        f.severity,
                        f.status,
                        f.model_dump_json(),
                    ),
                )
        conn.execute(
            "UPDATE cases SET current_analysis_id = ?, status = ?, updated_at = ? WHERE id = ?",
            (analysis_id, "analyzed", now, case_id),
        )


def run_investigation(
    case_id: str,
    *,
    retry_ai_only: bool = False,
    settings: Settings | None = None,
) -> InvestigationResult:
    cfg = settings or get_settings()
    case = get_case_detail(case_id, cfg)
    scheme = get_scheme(case.scheme_id)

    if not case.documents:
        raise AppError(error_code="NO_DOCUMENTS", message="No active documents found in this case.", status_code=400)
    if any(d.confirmed_extraction is None for d in case.documents):
        raise AppError(
            error_code="EXTRACTION_REQUIRED",
            message="All active documents must be extracted and reviewed before running investigation.",
            status_code=400,
        )

    if retry_ai_only and case.current_analysis is not None:
        analysis_id = case.current_analysis.analysis_id
        findings = case.current_analysis.findings
        readiness = case.current_analysis.readiness
        previous_analysis_id = case.previous_analysis.analysis_id if case.previous_analysis else None
        revalidation_diff_dict = (
            case.current_analysis.revalidation_diff.model_dump(mode="json")
            if case.current_analysis.revalidation_diff
            else None
        )
        checklist_state = dict(case.current_analysis.checklist_state)
        rc_obj = case.current_analysis.root_cause_analysis
        rc_meta = (
            {"status": "ok"}
            if rc_obj is not None
            else {"status": "pending"}
        )
        rm_obj = case.current_analysis.recovery_roadmap
        rm_meta = (
            {"status": "ok"}
            if rm_obj is not None
            else {"status": "pending"}
        )
    else:
        analysis_id = str(uuid.uuid4())
        findings = run_deterministic_validation(case.documents, scheme)
        readiness = compute_readiness(case.documents, findings, scheme)
        previous_analysis_id = case.current_analysis.analysis_id if case.current_analysis else None
        revalidation_diff_dict = None
        checklist_state = {}
        rc_obj = None
        rc_meta = {"status": "pending"}
        rm_obj = None
        rm_meta = {"status": "pending"}

        # Persist deterministic findings immediately before AI stages
        _persist_analysis_snapshot(
            analysis_id=analysis_id,
            case_id=case_id,
            previous_analysis_id=previous_analysis_id,
            findings=findings,
            root_cause_obj=None,
            root_cause_meta=rc_meta,
            roadmap_obj=None,
            roadmap_meta=rm_meta,
            readiness_score=readiness.score,
            readiness_status=readiness.category,
            revalidation_diff_dict=revalidation_diff_dict,
            checklist_state=checklist_state,
            settings=cfg,
        )

    # AI Stage 1: Root-Cause Analysis (preserve deterministic findings on failure)
    if rc_obj is None:
        try:
            rc_obj, rc_call_meta = analyze_root_causes_with_gemini(
                case_id=case_id,
                documents=case.documents,
                findings=findings,
                scheme=scheme,
                is_demo_case=case.is_demo,
                settings=cfg,
            )
            rc_meta = {"status": "ok", "cached": rc_call_meta.get("cached", False)}
        except AppError as err:
            rc_obj = None
            rc_meta = {"status": "error", "error": err.message}

    # AI Stage 2: Recovery Roadmap (preserve findings & root-causes on failure)
    if rm_obj is None:
        try:
            rm_obj, rm_call_meta = generate_recovery_roadmap_with_gemini(
                case_id=case_id,
                documents=case.documents,
                findings=findings,
                root_causes=rc_obj,
                scheme=scheme,
                is_demo_case=case.is_demo,
                settings=cfg,
            )
            rm_meta = {"status": "ok", "cached": rm_call_meta.get("cached", False)}
        except AppError as err:
            rm_obj = None
            rm_meta = {"status": "error", "error": err.message}

    _persist_analysis_snapshot(
        analysis_id=analysis_id,
        case_id=case_id,
        previous_analysis_id=previous_analysis_id,
        findings=findings,
        root_cause_obj=rc_obj,
        root_cause_meta=rc_meta,
        roadmap_obj=rm_obj,
        roadmap_meta=rm_meta,
        readiness_score=readiness.score,
        readiness_status=readiness.category,
        revalidation_diff_dict=revalidation_diff_dict,
        checklist_state=checklist_state,
        settings=cfg,
    )

    updated_case = get_case_detail(case_id, cfg)
    assert updated_case.current_analysis is not None
    return updated_case.current_analysis
