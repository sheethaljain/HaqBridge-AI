"""Health and configuration status router."""

from fastapi import APIRouter

from app.config import get_settings
from app.database import get_connection

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict:
    settings = get_settings()
    db_status = "ok"
    try:
        conn = get_connection(settings)
        conn.execute("SELECT 1").fetchone()
        conn.close()
    except Exception:
        db_status = "error"

    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "database_status": db_status,
        "gemini_configured": settings.gemini_configured,
        "gemini_model": settings.gemini_model,
        "demo_cache_enabled": settings.demo_cache,
        "max_upload_mb": settings.max_upload_mb,
        "max_documents_per_case": settings.max_documents_per_case,
    }
