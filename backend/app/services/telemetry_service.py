"""Telemetry logging for Google Gemini API calls."""

from datetime import datetime, timezone
import uuid

from app.config import Settings, get_settings
from app.database import db_session
from app.schemas.document import GeminiCallLogEntry


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def record_gemini_call(
    *,
    case_id: str | None,
    call_type: str,
    model: str,
    latency_ms: int | None,
    input_tokens: int | None,
    output_tokens: int | None,
    total_tokens: int | None,
    retry_count: int,
    documents_processed: int,
    schema_valid: bool,
    cached: bool,
    fallback_reason: str | None,
    status: str,
    error_message: str | None = None,
    settings: Settings | None = None,
) -> GeminiCallLogEntry:
    log_id = str(uuid.uuid4())
    created_at = utc_now_iso()
    cfg = settings or get_settings()

    with db_session(cfg) as conn:
        conn.execute(
            """
            INSERT INTO gemini_call_logs (
                id, case_id, call_type, model, latency_ms,
                input_tokens, output_tokens, total_tokens,
                retry_count, documents_processed, schema_valid,
                cached, fallback_reason, status, error_message, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                log_id,
                case_id,
                call_type,
                model,
                latency_ms,
                input_tokens,
                output_tokens,
                total_tokens,
                retry_count,
                documents_processed,
                1 if schema_valid else 0,
                1 if cached else 0,
                fallback_reason,
                status,
                error_message,
                created_at,
            ),
        )

    return GeminiCallLogEntry(
        id=log_id,
        case_id=case_id,
        call_type=call_type,
        model=model,
        latency_ms=latency_ms,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        retry_count=retry_count,
        documents_processed=documents_processed,
        schema_valid=schema_valid,
        cached=cached,
        fallback_reason=fallback_reason,
        status=status,
        error_message=error_message,
        created_at=created_at,
    )


def list_case_gemini_logs(
    case_id: str, settings: Settings | None = None
) -> list[GeminiCallLogEntry]:
    cfg = settings or get_settings()
    with db_session(cfg) as conn:
        rows = conn.execute(
            """
            SELECT id, case_id, call_type, model, latency_ms,
                   input_tokens, output_tokens, total_tokens,
                   retry_count, documents_processed, schema_valid,
                   cached, fallback_reason, status, error_message, created_at
            FROM gemini_call_logs
            WHERE case_id = ?
            ORDER BY created_at DESC
            """,
            (case_id,),
        ).fetchall()

    return [
        GeminiCallLogEntry(
            id=row["id"],
            case_id=row["case_id"],
            call_type=row["call_type"],
            model=row["model"],
            latency_ms=row["latency_ms"],
            input_tokens=row["input_tokens"],
            output_tokens=row["output_tokens"],
            total_tokens=row["total_tokens"],
            retry_count=row["retry_count"],
            documents_processed=row["documents_processed"],
            schema_valid=bool(row["schema_valid"]),
            cached=bool(row["cached"]),
            fallback_reason=row["fallback_reason"],
            status=row["status"],
            error_message=row["error_message"],
            created_at=row["created_at"],
        )
        for row in rows
    ]
