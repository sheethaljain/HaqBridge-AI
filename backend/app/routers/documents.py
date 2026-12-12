"""Document upload, preview, deletion, and replacement staging router."""

from fastapi import APIRouter, File, Response, UploadFile

from app.errors import AppError
from app.schemas.document import DocumentRecord
from app.services.case_service import get_case_detail
from app.services.document_service import (
    delete_document,
    read_document_bytes,
    store_document_bytes,
)
from app.services.revalidation_service import stage_replacement_document

router = APIRouter(tags=["documents"])


@router.post("/cases/{case_id}/documents", response_model=list[DocumentRecord])
async def upload_documents(
    case_id: str,
    files: list[UploadFile] = File(...),
) -> list[DocumentRecord]:
    if not files:
        raise AppError(error_code="NO_FILES", message="Select at least one file to upload.", status_code=400)

    get_case_detail(case_id)
    uploaded: list[DocumentRecord] = []
    for f in files:
        data = await f.read()
        rec = store_document_bytes(
            case_id=case_id,
            original_filename=f.filename,
            content_type=f.content_type,
            data=data,
        )
        uploaded.append(rec)
    return uploaded


@router.delete("/cases/{case_id}/documents/{document_id}")
def remove_document(case_id: str, document_id: str) -> dict:
    delete_document(case_id, document_id)
    return {"deleted": True, "document_id": document_id}


@router.get("/cases/{case_id}/documents/{document_id}/preview")
def preview_document(case_id: str, document_id: str) -> Response:
    data, row = read_document_bytes(case_id, document_id)
    safe_name = row["original_filename"].replace('"', "")
    return Response(
        content=data,
        media_type=row["mime_type"],
        headers={
            "Content-Disposition": f'inline; filename="{safe_name}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=60",
        },
    )


@router.post("/cases/{case_id}/documents/{document_id}/replace", response_model=DocumentRecord)
async def replace_document(
    case_id: str,
    document_id: str,
    file: UploadFile = File(...),
) -> DocumentRecord:
    data = await file.read()
    return stage_replacement_document(
        case_id=case_id,
        target_document_id=document_id,
        original_filename=file.filename,
        content_type=file.content_type,
        data=data,
    )
