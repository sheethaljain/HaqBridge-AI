"""Secure document upload, validation, storage, preview, and versioning service."""

from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import uuid

from app.config import Settings, ensure_storage_dirs, get_settings
from app.database import db_session
from app.errors import AppError
from app.schemas.document import DocumentRecord
from app.schemas.extraction import DocumentExtraction

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
ALLOWED_MIME_BY_EXT = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sanitize_filename(filename: str | None) -> str:
    if not filename:
        return "document"
    name = Path(filename).name
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip()
    return name[:120] or "document"


def detect_valid_mime(ext: str, content_type: str | None, data: bytes) -> str:
    if not data or len(data) == 0:
        raise AppError(
            error_code="EMPTY_UPLOAD",
            message="Uploaded file is empty.",
            status_code=400,
        )

    ext_lower = ext.lower()
    if ext_lower not in ALLOWED_EXTENSIONS:
        raise AppError(
            error_code="UNSUPPORTED_FILE_TYPE",
            message=f"Unsupported file type '{ext_lower or 'unknown'}'. Allowed formats: PDF, PNG, JPG, JPEG.",
            status_code=400,
        )

    # Verify magic bytes / file signature
    if ext_lower == ".pdf":
        if not data[:10].lstrip().startswith(b"%PDF-"):
            raise AppError(
                error_code="INVALID_FILE_SIGNATURE",
                message="File extension is .pdf, but its binary signature is not a valid PDF document.",
                status_code=400,
            )
    elif ext_lower == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise AppError(
                error_code="INVALID_FILE_SIGNATURE",
                message="File extension is .png, but its binary signature is not a valid PNG image.",
                status_code=400,
            )
    elif ext_lower in {".jpg", ".jpeg"}:
        if not data.startswith(b"\xff\xd8\xff"):
            raise AppError(
                error_code="INVALID_FILE_SIGNATURE",
                message="File extension is JPEG, but its binary signature is not a valid JPEG image.",
                status_code=400,
            )

    expected_mime = ALLOWED_MIME_BY_EXT[ext_lower]
    if content_type:
        ct = content_type.split(";")[0].strip().lower()
        if ct and ct != "application/octet-stream":
            valid_aliases = {
                "application/pdf": {"application/pdf"},
                "image/png": {"image/png"},
                "image/jpeg": {"image/jpeg", "image/jpg"},
            }
            if ct not in valid_aliases[expected_mime]:
                raise AppError(
                    error_code="MIME_MISMATCH",
                    message=f"Content type '{ct}' does not match file extension '{ext_lower}'.",
                    status_code=400,
                )
    return expected_mime


def safe_document_path(case_id: str, stored_filename: str, settings: Settings | None = None) -> Path:
    cfg = settings or get_settings()
    ensure_storage_dirs(cfg)
    case_dir = (cfg.resolved_upload_dir / case_id).resolve()
    if not case_dir.is_relative_to(cfg.resolved_upload_dir):
        raise AppError(error_code="INVALID_PATH", message="Invalid case storage path.", status_code=400)
    target = (case_dir / stored_filename).resolve()
    if not target.is_relative_to(case_dir):
        raise AppError(error_code="INVALID_PATH", message="Invalid file storage path.", status_code=400)
    return target


def store_document_bytes(
    *,
    case_id: str,
    original_filename: str | None,
    content_type: str | None,
    data: bytes,
    slot_id: str | None = None,
    version: int = 1,
    active: bool = True,
    settings: Settings | None = None,
) -> DocumentRecord:
    cfg = settings or get_settings()
    if len(data) > cfg.max_upload_bytes:
        raise AppError(
            error_code="FILE_TOO_LARGE",
            message=f"File exceeds maximum allowed size of {cfg.max_upload_mb} MB.",
            status_code=413,
        )

    clean_name = sanitize_filename(original_filename)
    ext = Path(clean_name).suffix.lower()
    mime_type = detect_valid_mime(ext, content_type, data)

    doc_id = str(uuid.uuid4())
    resolved_slot_id = slot_id or f"slot_{uuid.uuid4().hex[:10]}"
    stored_filename = f"{doc_id}{ext}"
    file_hash = hashlib.sha256(data).hexdigest()
    now = utc_now_iso()

    with db_session(cfg) as conn:
        case_row = conn.execute("SELECT id FROM cases WHERE id = ?", (case_id,)).fetchone()
        if not case_row:
            raise AppError(error_code="CASE_NOT_FOUND", message="Case not found.", status_code=404)

        if active and slot_id is None:
            active_count_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM documents WHERE case_id = ? AND active = 1",
                (case_id,),
            ).fetchone()
            if active_count_row and active_count_row["cnt"] >= cfg.max_documents_per_case:
                raise AppError(
                    error_code="UPLOAD_LIMIT_EXCEEDED",
                    message=f"Maximum {cfg.max_documents_per_case} active documents allowed per case.",
                    status_code=400,
                )

        target_path = safe_document_path(case_id, stored_filename, cfg)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(data)

        conn.execute(
            """
            INSERT INTO documents (
                id, case_id, slot_id, version, original_filename, stored_filename,
                mime_type, file_hash, file_size, document_type, active, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                doc_id,
                case_id,
                resolved_slot_id,
                version,
                clean_name,
                stored_filename,
                mime_type,
                file_hash,
                len(data),
                "unknown",
                1 if active else 0,
                now,
            ),
        )
        conn.execute("UPDATE cases SET updated_at = ? WHERE id = ?", (now, case_id))

    return DocumentRecord(
        id=doc_id,
        case_id=case_id,
        slot_id=resolved_slot_id,
        version=version,
        original_filename=clean_name,
        mime_type=mime_type,
        file_hash=file_hash,
        file_size=len(data),
        document_type="unknown",
        active=active,
        created_at=now,
        preview_url=f"/api/cases/{case_id}/documents/{doc_id}/preview",
        original_extraction=None,
        confirmed_extraction=None,
    )


def get_document_row(case_id: str, document_id: str, settings: Settings | None = None) -> dict:
    cfg = settings or get_settings()
    with db_session(cfg) as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE id = ? AND case_id = ?",
            (document_id, case_id),
        ).fetchone()
    if not row:
        raise AppError(error_code="DOCUMENT_NOT_FOUND", message="Document not found for this case.", status_code=404)
    return dict(row)


def read_document_bytes(case_id: str, document_id: str, settings: Settings | None = None) -> tuple[bytes, dict]:
    row = get_document_row(case_id, document_id, settings)
    path = safe_document_path(case_id, row["stored_filename"], settings)
    if not path.is_file():
        raise AppError(
            error_code="DOCUMENT_FILE_MISSING",
            message="Stored document binary could not be found on disk.",
            status_code=404,
        )
    return path.read_bytes(), row


def delete_document(case_id: str, document_id: str, settings: Settings | None = None) -> None:
    cfg = settings or get_settings()
    row = get_document_row(case_id, document_id, cfg)
    path = safe_document_path(case_id, row["stored_filename"], cfg)
    with db_session(cfg) as conn:
        conn.execute("DELETE FROM documents WHERE id = ? AND case_id = ?", (document_id, case_id))
        conn.execute("UPDATE cases SET updated_at = ? WHERE id = ?", (utc_now_iso(), case_id))
    if path.is_file():
        path.unlink()


def save_extraction(
    *,
    document_id: str,
    extraction: DocumentExtraction,
    model_name: str,
    settings: Settings | None = None,
) -> None:
    cfg = settings or get_settings()
    now = utc_now_iso()
    ext_json = extraction.model_dump_json()

    with db_session(cfg) as conn:
        conn.execute(
            "UPDATE documents SET document_type = ? WHERE id = ?",
            (extraction.document_type, document_id),
        )
        existing = conn.execute(
            "SELECT id FROM extractions WHERE document_id = ?",
            (document_id,),
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE extractions
                SET original_extraction_json = ?, confirmed_extraction_json = ?,
                    model_name = ?, updated_at = ?
                WHERE document_id = ?
                """,
                (ext_json, ext_json, model_name, now, document_id),
            )
        else:
            conn.execute(
                """
                INSERT INTO extractions (
                    id, document_id, original_extraction_json, confirmed_extraction_json,
                    model_name, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (str(uuid.uuid4()), document_id, ext_json, ext_json, model_name, now, now),
            )
