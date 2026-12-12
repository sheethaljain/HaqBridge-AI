"""Recovery checklist, multilingual translation, and grievance letter router."""

import json

from fastapi import APIRouter

from app.config import get_settings
from app.database import db_session
from app.gemini.grievance import generate_grievance_letter_with_gemini
from app.gemini.translation import translate_investigation_with_gemini
from app.errors import AppError
from app.schemas.recovery import (
    ChecklistToggleRequest,
    GrievanceLetterResponse,
    TranslatedExplanation,
    TranslateRequest,
)
from app.services.case_service import get_case_detail, get_scheme

router = APIRouter(tags=["recovery"])


@router.put("/cases/{case_id}/checklist")
def update_checklist(case_id: str, payload: ChecklistToggleRequest) -> dict:
    cfg = get_settings()
    case = get_case_detail(case_id, cfg)
    if case.current_analysis is None:
        raise AppError(error_code="NO_ANALYSIS", message="No investigation analysis found.", status_code=400)

    state = dict(case.current_analysis.checklist_state)
    state[payload.action_id] = payload.completed

    with db_session(cfg) as conn:
        conn.execute(
            "UPDATE analyses SET checklist_state_json = ? WHERE id = ?",
            (json.dumps(state), case.current_analysis.analysis_id),
        )
    return {"checklist_state": state}


@router.post("/cases/{case_id}/translate", response_model=TranslatedExplanation)
def translate_case_explanation(case_id: str, payload: TranslateRequest) -> TranslatedExplanation:
    cfg = get_settings()
    case = get_case_detail(case_id, cfg)
    if case.current_analysis is None:
        raise AppError(
            error_code="NO_ANALYSIS",
            message="Complete the investigation before translating explanations.",
            status_code=400,
        )

    analysis = case.current_analysis
    with db_session(cfg) as conn:
        row = conn.execute(
            "SELECT translations_json FROM analyses WHERE id = ?",
            (analysis.analysis_id,),
        ).fetchone()
        cached_map = json.loads(row["translations_json"]) if row and row["translations_json"] else {}

    if payload.language in cached_map:
        return TranslatedExplanation.model_validate(cached_map[payload.language])

    translated, _meta = translate_investigation_with_gemini(
        case_id=case_id,
        target_language=payload.language,
        root_causes=analysis.root_cause_analysis,
        roadmap=analysis.recovery_roadmap,
        is_demo_case=case.is_demo,
        settings=cfg,
    )

    cached_map[payload.language] = translated.model_dump(mode="json")
    with db_session(cfg) as conn:
        conn.execute(
            "UPDATE analyses SET translations_json = ? WHERE id = ?",
            (json.dumps(cached_map, ensure_ascii=False), analysis.analysis_id),
        )
    return translated


@router.post("/cases/{case_id}/grievance", response_model=GrievanceLetterResponse)
def draft_grievance_letter(case_id: str) -> GrievanceLetterResponse:
    cfg = get_settings()
    case = get_case_detail(case_id, cfg)
    if case.current_analysis is None:
        raise AppError(
            error_code="NO_ANALYSIS",
            message="Complete the investigation before drafting a correction letter.",
            status_code=400,
        )

    scheme = get_scheme(case.scheme_id)
    letter, _meta = generate_grievance_letter_with_gemini(
        case_id=case_id,
        documents=case.documents,
        findings=case.current_analysis.findings,
        root_causes=case.current_analysis.root_cause_analysis,
        scheme=scheme,
        is_demo_case=case.is_demo,
        settings=cfg,
    )
    return letter
