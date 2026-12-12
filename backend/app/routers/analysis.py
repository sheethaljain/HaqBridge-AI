"""Extraction, confirmation, investigation, and revalidation router."""

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.schemas.analysis import InvestigationResult
from app.schemas.case import CaseDetail
from app.schemas.extraction import ExtractionConfirmRequest
from app.services.case_service import get_case_detail
from app.services.investigation_service import (
    confirm_case_extractions,
    run_case_extraction,
    run_investigation,
)
from app.services.revalidation_service import execute_revalidation

router = APIRouter(tags=["analysis"])


class RevalidateRequest(BaseModel):
    replacement_document_id: str
    confirmed_updates: ExtractionConfirmRequest | None = None


@router.post("/cases/{case_id}/extract", response_model=CaseDetail)
def extract_case_documents(case_id: str) -> CaseDetail:
    result = run_case_extraction(case_id)
    return result["case"]


@router.put("/cases/{case_id}/extractions", response_model=CaseDetail)
def update_confirmed_extractions(
    case_id: str,
    payload: ExtractionConfirmRequest,
) -> CaseDetail:
    confirm_case_extractions(case_id, payload)
    return get_case_detail(case_id)


@router.post("/cases/{case_id}/analyze", response_model=InvestigationResult)
def analyze_case(
    case_id: str,
    retry_ai_only: bool = Query(default=False),
) -> InvestigationResult:
    return run_investigation(case_id, retry_ai_only=retry_ai_only)


@router.post("/cases/{case_id}/revalidate", response_model=InvestigationResult)
def revalidate_case(
    case_id: str,
    payload: RevalidateRequest,
) -> InvestigationResult:
    return execute_revalidation(
        case_id=case_id,
        replacement_document_id=payload.replacement_document_id,
        confirmed_updates=payload.confirmed_updates,
    )
