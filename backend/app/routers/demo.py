"""Synthetic demonstration case router."""

from fastapi import APIRouter, Response

from app.config import get_settings
from app.errors import AppError
from app.schemas.case import CaseDetail
from app.services.case_service import load_demo_case

router = APIRouter(tags=["demo"])


@router.post("/demo/load", response_model=CaseDetail, status_code=201)
def load_synthetic_demo() -> CaseDetail:
    return load_demo_case()


@router.get("/demo/corrected-document")
def download_sample_corrected_document() -> Response:
    cfg = get_settings()
    path = cfg.demo_data_dir / "doc4_corrected_income_certificate.pdf"
    if not path.is_file():
        raise AppError(
            error_code="DEMO_DOCUMENTS_MISSING",
            message="Corrected synthetic document not found.",
            status_code=404,
        )
    return Response(
        content=path.read_bytes(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="doc4_corrected_income_certificate.pdf"',
            "X-Content-Type-Options": "nosniff",
        },
    )
