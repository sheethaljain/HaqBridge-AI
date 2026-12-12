"""Cases, schemes, and Gemini telemetry logs router."""

from fastapi import APIRouter

from app.schemas.case import CaseCreateRequest, CaseDetail, CaseSummary
from app.schemas.document import GeminiCallLogEntry
from app.services.case_service import (
    create_case,
    delete_case,
    get_case_detail,
    list_cases,
    load_schemes,
)
from app.services.telemetry_service import list_case_gemini_logs

router = APIRouter(tags=["cases"])


@router.get("/schemes")
def get_schemes() -> dict:
    return {"schemes": load_schemes()}


@router.post("/cases", response_model=CaseDetail, status_code=201)
def create_investigation_case(payload: CaseCreateRequest) -> CaseDetail:
    return create_case(scheme_id=payload.scheme_id, title=payload.title)


@router.get("/cases", response_model=list[CaseSummary])
def get_case_history() -> list[CaseSummary]:
    return list_cases()


@router.get("/cases/{case_id}", response_model=CaseDetail)
def get_case(case_id: str) -> CaseDetail:
    return get_case_detail(case_id)


@router.delete("/cases/{case_id}")
def remove_case(case_id: str) -> dict:
    delete_case(case_id)
    return {"deleted": True, "case_id": case_id}


@router.get("/cases/{case_id}/gemini-logs", response_model=list[GeminiCallLogEntry])
def get_gemini_logs(case_id: str) -> list[GeminiCallLogEntry]:
    get_case_detail(case_id)
    return list_case_gemini_logs(case_id)
