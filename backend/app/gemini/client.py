"""Centralized Google Gemini client with structured outputs, retries, telemetry, and demo cache fallback."""

import json
import time
from typing import Any, TypeVar

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.config import Settings, get_settings
from app.errors import AppError
from app.services.cache_service import (
    build_cache_key,
    load_cached_response,
    save_cached_response,
)
from app.services.telemetry_service import record_gemini_call

T = TypeVar("T", bound=BaseModel)


class GeminiClientService:
    """Centralized wrapper around the official google-genai SDK."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def _create_sdk_client(self) -> genai.Client:
        if not self.settings.gemini_configured:
            raise AppError(
                error_code="GEMINI_API_KEY_MISSING",
                message=(
                    "GEMINI_API_KEY is not configured on the backend. "
                    "Set GEMINI_API_KEY in backend/.env to run live Gemini analysis."
                ),
                status_code=503,
                retryable=False,
            )
        timeout_ms = max(5000, int(self.settings.gemini_timeout_seconds * 1000))
        return genai.Client(
            api_key=self.settings.gemini_api_key.strip(),
            http_options=types.HttpOptions(timeout=timeout_ms),
        )

    @staticmethod
    def _extract_tokens(response: Any) -> tuple[int | None, int | None, int | None]:
        meta = getattr(response, "usage_metadata", None)
        if not meta:
            return None, None, None
        inp = getattr(meta, "prompt_token_count", None)
        out = getattr(meta, "candidates_token_count", None)
        tot = getattr(meta, "total_token_count", None)
        return inp, out, tot

    @staticmethod
    def _classify_api_error(exc: Exception) -> AppError:
        msg = str(exc)
        low = msg.lower()
        if isinstance(exc, AppError):
            return exc
        if isinstance(exc, TimeoutError) or "timeout" in low or "timed out" in low:
            return AppError(
                error_code="GEMINI_TIMEOUT",
                message="The Gemini API request timed out. Please retry.",
                status_code=504,
                retryable=True,
            )
        if isinstance(exc, genai_errors.APIError):
            code = getattr(exc, "code", None) or 500
            if code in (401, 403) or "api key" in low or "permission" in low:
                return AppError(
                    error_code="GEMINI_AUTH_ERROR",
                    message="Gemini API key appears invalid or lacks permission for this model.",
                    status_code=401,
                    retryable=False,
                )
            if code == 404 or "not found" in low or "unsupported" in low:
                return AppError(
                    error_code="GEMINI_MODEL_UNAVAILABLE",
                    message="Configured Gemini model is unavailable or unsupported. Check GEMINI_MODEL.",
                    status_code=400,
                    retryable=False,
                )
            if code == 429 or "quota" in low or "rate" in low or "resource_exhausted" in low:
                return AppError(
                    error_code="GEMINI_RATE_LIMIT",
                    message="Gemini API rate limit or quota reached. Please wait briefly and retry.",
                    status_code=429,
                    retryable=True,
                )
            return AppError(
                error_code="GEMINI_API_ERROR",
                message=f"Gemini API returned an error (HTTP {code}). Please retry.",
                status_code=502,
                retryable=code >= 500,
            )
        return AppError(
            error_code="GEMINI_NETWORK_OR_CALL_ERROR",
            message="Unable to reach Gemini API due to a network or client error. Please retry.",
            status_code=502,
            retryable=True,
        )

    def generate_structured(
        self,
        *,
        case_id: str | None,
        call_type: str,
        system_instruction: str,
        contents: list[Any],
        response_schema: type[T],
        prompt_version: str,
        schema_version: str,
        cache_payload: Any,
        is_demo_case: bool,
        documents_processed: int = 0,
        temperature: float = 0.1,
    ) -> tuple[T, dict[str, Any]]:
        """Execute a structured Gemini call with 1 retry on schema error & synthetic demo cache support."""
        model = self.settings.gemini_model
        cache_key = build_cache_key(
            call_type=call_type,
            model=model,
            prompt_version=prompt_version,
            schema_version=schema_version,
            payload=cache_payload,
        )

        # 1. Explicit DEMO_CACHE=true mode for synthetic demo cases only
        if self.settings.demo_cache and is_demo_case:
            cached = load_cached_response(cache_key, is_demo_case=True, settings=self.settings)
            if cached is not None:
                try:
                    parsed = response_schema.model_validate(cached)
                    log_entry = record_gemini_call(
                        case_id=case_id,
                        call_type=call_type,
                        model=model,
                        latency_ms=1,
                        input_tokens=None,
                        output_tokens=None,
                        total_tokens=None,
                        retry_count=0,
                        documents_processed=documents_processed,
                        schema_valid=True,
                        cached=True,
                        fallback_reason="DEMO_CACHE=true matched previously validated synthetic demo response",
                        status="cached",
                        settings=self.settings,
                    )
                    return parsed, {"cached": True, "log_id": log_entry.id, "fallback_reason": log_entry.fallback_reason}
                except ValidationError:
                    pass

        # 2. Live Gemini API execution (with 1 structured-output validation retry)
        retry_count = 0
        last_error: AppError | None = None
        start = time.perf_counter()

        try:
            client = self._create_sdk_client()
            for attempt in range(2):
                attempt_contents = list(contents)
                if attempt == 1:
                    retry_count = 1
                    attempt_contents.append(
                        "\nIMPORTANT: Your previous response failed strict JSON schema validation. "
                        "Return ONLY valid JSON conforming strictly to the required schema fields and types."
                    )

                response = client.models.generate_content(
                    model=model,
                    contents=attempt_contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=temperature,
                        response_mime_type="application/json",
                        response_schema=response_schema,
                    ),
                )

                latency_ms = int((time.perf_counter() - start) * 1000)
                in_tok, out_tok, tot_tok = self._extract_tokens(response)

                raw_text = getattr(response, "text", None)
                parsed_obj: T | None = None
                try:
                    if raw_text:
                        parsed_obj = response_schema.model_validate_json(raw_text)
                    elif getattr(response, "parsed", None) is not None:
                        parsed_obj = response_schema.model_validate(response.parsed)
                    else:
                        raise ValueError("Empty structured response from Gemini")
                except (ValidationError, ValueError, json.JSONDecodeError) as val_err:
                    if attempt == 0:
                        continue
                    record_gemini_call(
                        case_id=case_id,
                        call_type=call_type,
                        model=model,
                        latency_ms=latency_ms,
                        input_tokens=in_tok,
                        output_tokens=out_tok,
                        total_tokens=tot_tok,
                        retry_count=retry_count,
                        documents_processed=documents_processed,
                        schema_valid=False,
                        cached=False,
                        fallback_reason=None,
                        status="error",
                        error_message=f"Schema validation failed after retry: {type(val_err).__name__}",
                        settings=self.settings,
                    )
                    raise AppError(
                        error_code="GEMINI_INVALID_STRUCTURED_OUTPUT",
                        message="Gemini returned an unexpected output format that failed schema validation.",
                        status_code=502,
                        retryable=True,
                    )

                assert parsed_obj is not None
                if is_demo_case:
                    save_cached_response(
                        cache_key,
                        is_demo_case=True,
                        call_type=call_type,
                        model=model,
                        response_dict=parsed_obj.model_dump(mode="json"),
                        settings=self.settings,
                    )

                log_entry = record_gemini_call(
                    case_id=case_id,
                    call_type=call_type,
                    model=model,
                    latency_ms=latency_ms,
                    input_tokens=in_tok,
                    output_tokens=out_tok,
                    total_tokens=tot_tok,
                    retry_count=retry_count,
                    documents_processed=documents_processed,
                    schema_valid=True,
                    cached=False,
                    fallback_reason=None,
                    status="success",
                    settings=self.settings,
                )
                return parsed_obj, {"cached": False, "log_id": log_entry.id, "fallback_reason": None}

        except Exception as exc:
            last_error = self._classify_api_error(exc)
            latency_ms = int((time.perf_counter() - start) * 1000)

            # Fallback to exact matching validated cache entry ONLY for synthetic demo cases
            if is_demo_case:
                cached = load_cached_response(cache_key, is_demo_case=True, settings=self.settings)
                if cached is not None:
                    try:
                        parsed = response_schema.model_validate(cached)
                        reason = f"Live Gemini unavailable ({last_error.error_code}); used validated synthetic demo cache"
                        log_entry = record_gemini_call(
                            case_id=case_id,
                            call_type=call_type,
                            model=model,
                            latency_ms=latency_ms,
                            input_tokens=None,
                            output_tokens=None,
                            total_tokens=None,
                            retry_count=retry_count,
                            documents_processed=documents_processed,
                            schema_valid=True,
                            cached=True,
                            fallback_reason=reason,
                            status="cached_fallback",
                            error_message=last_error.message,
                            settings=self.settings,
                        )
                        return parsed, {"cached": True, "log_id": log_entry.id, "fallback_reason": reason}
                    except ValidationError:
                        pass

            if last_error.error_code != "GEMINI_INVALID_STRUCTURED_OUTPUT":
                record_gemini_call(
                    case_id=case_id,
                    call_type=call_type,
                    model=model,
                    latency_ms=latency_ms,
                    input_tokens=None,
                    output_tokens=None,
                    total_tokens=None,
                    retry_count=retry_count,
                    documents_processed=documents_processed,
                    schema_valid=False,
                    cached=False,
                    fallback_reason=None,
                    status="error",
                    error_message=last_error.error_code,
                    settings=self.settings,
                )
            raise last_error
