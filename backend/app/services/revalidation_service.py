"""Document replacement and revalidation diff engine."""

from datetime import datetime, timezone
import uuid

from app.config import Settings, get_settings
from app.database import db_session
from app.gemini.extraction import extract_documents_with_gemini
from app.gemini.roadmap import generate_recovery_roadmap_with_gemini
from app.gemini.root_cause import analyze_root_causes_with_gemini
from app.errors import AppError
from app.schemas.analysis import (
    InvestigationResult,
    RevalidationChangeItem,
    RevalidationDiff,
)
from app.schemas.document import DocumentRecord
from app.schemas.extraction import ExtractionConfirmRequest
from app.schemas.finding import EvidenceReference, Finding
from app.services.case_service import get_case_detail, get_scheme
from app.services.document_service import (
    get_document_row,
    save_extraction,
    store_document_bytes,
)
from app.services.investigation_service import (
    _persist_analysis_snapshot,
    confirm_case_extractions,
)
from app.validators.contradiction_engine import run_deterministic_validation
from app.validators.readiness import compute_readiness


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def stage_replacement_document(
    *,
    case_id: str,
    target_document_id: str,
    original_filename: str | None,
    content_type: str | None,
    data: bytes,
    settings: Settings | None = None,
) -> DocumentRecord:
    """Upload and extract a replacement document in inactive/staged state without breaking active case."""
    cfg = settings or get_settings()
    case = get_case_detail(case_id, cfg)
    target_row = get_document_row(case_id, target_document_id, cfg)
    slot_id = target_row["slot_id"]

    with db_session(cfg) as conn:
        max_ver_row = conn.execute(
            "SELECT MAX(version) AS max_v FROM documents WHERE case_id = ? AND slot_id = ?",
            (case_id, slot_id),
        ).fetchone()
        next_version = (max_ver_row["max_v"] or 1) + 1

    staged_doc = store_document_bytes(
        case_id=case_id,
        original_filename=original_filename,
        content_type=content_type,
        data=data,
        slot_id=slot_id,
        version=next_version,
        active=False,
        settings=cfg,
    )

    try:
        extractions, _meta = extract_documents_with_gemini(
            case_id=case_id,
            documents=[staged_doc],
            is_demo_case=case.is_demo,
            settings=cfg,
        )
        ext = extractions[staged_doc.id]
        save_extraction(
            document_id=staged_doc.id,
            extraction=ext,
            model_name=cfg.gemini_model,
            settings=cfg,
        )
    except Exception:
        # Preserve previous active case cleanly if replacement extraction fails
        raise

    refreshed = get_case_detail(case_id, cfg)
    for d in refreshed.inactive_documents:
        if d.id == staged_doc.id:
            return d
    raise AppError(error_code="STAGED_DOC_MISSING", message="Replacement document could not be loaded.", status_code=500)


def _replacement_fields_verified(replacement_doc: DocumentRecord, involved_fields: list[str]) -> bool:
    if not replacement_doc.confirmed_extraction:
        return False
    for fname in involved_fields:
        if fname in {"document_type", "income_currency", "income_period"}:
            continue
        fobj = getattr(replacement_doc.confirmed_extraction.fields, fname, None)
        if fobj is None or fobj.status in {"missing", "uncertain", "unreadable"} or fobj.value is None:
            return False
    return True


def compute_revalidation_diff(
    *,
    previous_analysis: InvestigationResult,
    current_analysis_id: str,
    old_doc: DocumentRecord,
    replacement_doc: DocumentRecord,
    new_findings: list[Finding],
    new_readiness_score: int | None,
    new_readiness_label: str,
) -> tuple[list[Finding], RevalidationDiff]:
    """Compare old and new findings by stable IDs, preventing false resolution if fields disappeared."""
    prev_by_id = {f.id: f for f in previous_analysis.findings if f.status != "resolved"}
    new_by_id = {f.id: f for f in new_findings}

    resolved_items: list[RevalidationChangeItem] = []
    remaining_items: list[RevalidationChangeItem] = []
    new_items: list[RevalidationChangeItem] = []
    needs_review_items: list[RevalidationChangeItem] = []

    adjusted_findings = list(new_findings)

    for fid, old_f in prev_by_id.items():
        if fid in new_by_id:
            cur_f = new_by_id[fid]
            item = RevalidationChangeItem(
                finding_id=fid,
                title=cur_f.title,
                severity=cur_f.severity,
                previous_status=old_f.status,
                current_status=cur_f.status,
                classification="remaining",
                summary=cur_f.description,
            )
            remaining_items.append(item)
            if cur_f.status == "needs_review":
                needs_review_items.append(item)
        else:
            # Verify the replacement did not simply drop/obscure the relevant field!
            if old_doc.id in old_f.involved_document_ids and not _replacement_fields_verified(
                replacement_doc, old_f.involved_fields
            ):
                guard_finding = Finding(
                    id=f"{fid}::needs_review_guard",
                    rule_id=old_f.rule_id,
                    type="unverified_replacement_field",
                    severity="warning",
                    title=f"Cannot confirm resolution: {old_f.title}",
                    description=(
                        f"Replacement document '{replacement_doc.original_filename}' is missing or has unverified "
                        f"fields ({', '.join(old_f.involved_fields)}), so this discrepancy cannot be marked resolved."
                    ),
                    involved_document_ids=[replacement_doc.id],
                    involved_fields=old_f.involved_fields,
                    conflicting_values=[],
                    evidence=[
                        EvidenceReference(
                            document_id=replacement_doc.id,
                            field_name=fname,
                            observed_value=None,
                            source_snippet=None,
                            page_number=None,
                        )
                        for fname in old_f.involved_fields
                    ],
                    rule_reference=old_f.rule_reference,
                    status="needs_review",
                )
                adjusted_findings.append(guard_finding)
                needs_review_items.append(
                    RevalidationChangeItem(
                        finding_id=guard_finding.id,
                        title=guard_finding.title,
                        severity=guard_finding.severity,
                        previous_status=old_f.status,
                        current_status="needs_review",
                        classification="needs_review",
                        summary=guard_finding.description,
                    )
                )
            else:
                # Genuinely resolved! Keep a resolved Finding record for graph/history visibility
                resolved_finding = old_f.model_copy(
                    update={
                        "status": "resolved",
                        "involved_document_ids": list(
                            dict.fromkeys([*old_f.involved_document_ids, replacement_doc.id])
                        ),
                    }
                )
                adjusted_findings.append(resolved_finding)
                resolved_items.append(
                    RevalidationChangeItem(
                        finding_id=fid,
                        title=old_f.title,
                        severity=old_f.severity,
                        previous_status=old_f.status,
                        current_status="resolved",
                        classification="resolved",
                        summary=f"Resolved after replacing {old_doc.original_filename} with {replacement_doc.original_filename}.",
                    )
                )

    for fid, cur_f in new_by_id.items():
        if fid not in prev_by_id:
            item = RevalidationChangeItem(
                finding_id=fid,
                title=cur_f.title,
                severity=cur_f.severity,
                previous_status=None,
                current_status=cur_f.status,
                classification="new",
                summary=cur_f.description,
            )
            new_items.append(item)
            if cur_f.status == "needs_review":
                needs_review_items.append(item)

    # Field-level diff between old_doc and replacement_doc
    field_changes: list[dict] = []
    if old_doc.confirmed_extraction and replacement_doc.confirmed_extraction:
        for fname in type(old_doc.confirmed_extraction.fields).model_fields.keys():
            ov = getattr(old_doc.confirmed_extraction.fields, fname).value
            nv = getattr(replacement_doc.confirmed_extraction.fields, fname).value
            if str(ov or "") != str(nv or ""):
                field_changes.append(
                    {
                        "field_name": fname,
                        "previous_value": str(ov) if ov is not None else None,
                        "new_value": str(nv) if nv is not None else None,
                    }
                )

    prev_open_count = sum(1 for f in previous_analysis.findings if f.status != "resolved")
    curr_open_count = sum(1 for f in adjusted_findings if f.status != "resolved")

    diff = RevalidationDiff(
        previous_analysis_id=previous_analysis.analysis_id,
        current_analysis_id=current_analysis_id,
        replaced_slot_id=old_doc.slot_id,
        previous_document_id=old_doc.id,
        previous_document_name=old_doc.original_filename,
        replacement_document_id=replacement_doc.id,
        replacement_document_name=replacement_doc.original_filename,
        previous_issue_count=prev_open_count,
        current_issue_count=curr_open_count,
        previous_readiness_score=previous_analysis.readiness.score,
        current_readiness_score=new_readiness_score,
        previous_readiness_label=previous_analysis.readiness.label,
        current_readiness_label=new_readiness_label,
        resolved_findings=resolved_items,
        remaining_findings=remaining_items,
        new_findings=new_items,
        needs_review_findings=needs_review_items,
        field_changes=field_changes,
    )
    return adjusted_findings, diff


def execute_revalidation(
    *,
    case_id: str,
    replacement_document_id: str,
    confirmed_updates: ExtractionConfirmRequest | None = None,
    settings: Settings | None = None,
) -> InvestigationResult:
    cfg = settings or get_settings()
    if confirmed_updates and confirmed_updates.extractions:
        confirm_case_extractions(case_id, confirmed_updates, cfg)

    case = get_case_detail(case_id, cfg)
    if case.current_analysis is None:
        raise AppError(
            error_code="NO_PRIOR_ANALYSIS",
            message="Run an initial investigation before revalidating a replacement document.",
            status_code=400,
        )

    replacement_doc = next(
        (d for d in case.inactive_documents if d.id == replacement_document_id),
        None,
    )
    if replacement_doc is None:
        raise AppError(
            error_code="REPLACEMENT_NOT_FOUND",
            message="Staged replacement document not found.",
            status_code=404,
        )
    if replacement_doc.confirmed_extraction is None:
        raise AppError(
            error_code="REPLACEMENT_NOT_EXTRACTED",
            message="Replacement document must be extracted before revalidation.",
            status_code=400,
        )

    old_doc = next(
        (d for d in case.documents if d.slot_id == replacement_doc.slot_id),
        None,
    )
    if old_doc is None:
        raise AppError(
            error_code="ACTIVE_SLOT_DOCUMENT_MISSING",
            message="Could not find the active document for this slot.",
            status_code=404,
        )

    previous_analysis = case.current_analysis
    scheme = get_scheme(case.scheme_id)

    # Swap active document version inside a DB transaction
    now = utc_now_iso()
    with db_session(cfg) as conn:
        conn.execute(
            "UPDATE documents SET active = 0 WHERE case_id = ? AND slot_id = ?",
            (case_id, replacement_doc.slot_id),
        )
        conn.execute(
            "UPDATE documents SET active = 1 WHERE id = ? AND case_id = ?",
            (replacement_doc.id, case_id),
        )
        conn.execute(
            "UPDATE cases SET updated_at = ? WHERE id = ?",
            (now, case_id),
        )

    updated_case = get_case_detail(case_id, cfg)
    new_findings_raw = run_deterministic_validation(updated_case.documents, scheme)
    prelim_readiness = compute_readiness(updated_case.documents, new_findings_raw, scheme)

    new_analysis_id = str(uuid.uuid4())
    adjusted_findings, diff = compute_revalidation_diff(
        previous_analysis=previous_analysis,
        current_analysis_id=new_analysis_id,
        old_doc=old_doc,
        replacement_doc=replacement_doc,
        new_findings=new_findings_raw,
        new_readiness_score=prelim_readiness.score,
        new_readiness_label=prelim_readiness.label,
    )

    # Recompute readiness with adjusted findings (resolved findings are ignored in penalty, guards count)
    final_readiness = compute_readiness(updated_case.documents, adjusted_findings, scheme)
    diff.current_readiness_score = final_readiness.score
    diff.current_readiness_label = final_readiness.label

    # Persist deterministic diff immediately
    checklist_state = dict(previous_analysis.checklist_state)
    _persist_analysis_snapshot(
        analysis_id=new_analysis_id,
        case_id=case_id,
        previous_analysis_id=previous_analysis.analysis_id,
        findings=adjusted_findings,
        root_cause_obj=None,
        root_cause_meta={"status": "pending"},
        roadmap_obj=None,
        roadmap_meta={"status": "pending"},
        readiness_score=final_readiness.score,
        readiness_status=final_readiness.category,
        revalidation_diff_dict=diff.model_dump(mode="json"),
        checklist_state=checklist_state,
        settings=cfg,
    )

    # Regenerate Gemini root causes & roadmap for the updated state
    open_findings = [f for f in adjusted_findings if f.status != "resolved"]
    rc_obj = None
    rc_meta: dict = {"status": "pending"}
    try:
        rc_obj, rc_call_meta = analyze_root_causes_with_gemini(
            case_id=case_id,
            documents=updated_case.documents,
            findings=adjusted_findings,
            scheme=scheme,
            is_demo_case=updated_case.is_demo,
            settings=cfg,
        )
        rc_meta = {"status": "ok", "cached": rc_call_meta.get("cached", False)}
    except AppError as err:
        rc_meta = {"status": "error", "error": err.message}

    rm_obj = None
    rm_meta: dict = {"status": "pending"}
    try:
        rm_obj, rm_call_meta = generate_recovery_roadmap_with_gemini(
            case_id=case_id,
            documents=updated_case.documents,
            findings=open_findings if open_findings else adjusted_findings,
            root_causes=rc_obj,
            scheme=scheme,
            is_demo_case=updated_case.is_demo,
            settings=cfg,
        )
        rm_meta = {"status": "ok", "cached": rm_call_meta.get("cached", False)}
    except AppError as err:
        rm_meta = {"status": "error", "error": err.message}

    _persist_analysis_snapshot(
        analysis_id=new_analysis_id,
        case_id=case_id,
        previous_analysis_id=previous_analysis.analysis_id,
        findings=adjusted_findings,
        root_cause_obj=rc_obj,
        root_cause_meta=rc_meta,
        roadmap_obj=rm_obj,
        roadmap_meta=rm_meta,
        readiness_score=final_readiness.score,
        readiness_status=final_readiness.category,
        revalidation_diff_dict=diff.model_dump(mode="json"),
        checklist_state=checklist_state,
        settings=cfg,
    )

    final_case = get_case_detail(case_id, cfg)
    assert final_case.current_analysis is not None
    return final_case.current_analysis
