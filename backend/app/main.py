"""FastAPI entry point for HaqBridge AI."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import ensure_storage_dirs, get_settings
from app.database import init_db
from app.errors import AppError
from app.routers import analysis, cases, demo, documents, health, recovery

logger = logging.getLogger("haqbridge")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    ensure_storage_dirs(settings)
    init_db(settings)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="HaqBridge AI",
        description="Multimodal Government Benefit Application Debugger",
        version="0.1.0",
        lifespan=lifespan,
    )

    origins = [origin.strip() for origin in settings.frontend_origin.split(",") if origin.strip()]
    if "http://127.0.0.1:5173" not in origins and "http://localhost:5173" in origins:
        origins.append("http://127.0.0.1:5173")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error_code": exc.error_code,
                "message": exc.message,
                "retryable": exc.retryable,
                "details": exc.details,
            },
        )

    @app.exception_handler(HTTPException)
    async def handle_http_error(_request: Request, exc: HTTPException) -> JSONResponse:
        detail = exc.detail
        if isinstance(detail, dict) and "error_code" in detail:
            return JSONResponse(status_code=exc.status_code, content=detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error_code": "HTTP_ERROR",
                "message": str(detail),
                "retryable": exc.status_code >= 500,
                "details": None,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error_code": "VALIDATION_ERROR",
                "message": "Invalid request payload.",
                "retryable": False,
                "details": {"errors": exc.errors()},
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled backend exception: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected server error occurred. Please retry.",
                "retryable": True,
                "details": None,
            },
        )

    app.include_router(health.router, prefix="/api")
    app.include_router(cases.router, prefix="/api")
    app.include_router(documents.router, prefix="/api")
    app.include_router(analysis.router, prefix="/api")
    app.include_router(recovery.router, prefix="/api")
    app.include_router(demo.router, prefix="/api")
    return app


app = create_app()
