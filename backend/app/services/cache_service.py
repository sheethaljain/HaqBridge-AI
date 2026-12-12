"""Deterministic SHA-256 response cache for synthetic demonstration cases only."""

import hashlib
import json
from pathlib import Path
from typing import Any

from app.config import Settings, ensure_storage_dirs, get_settings

CACHE_VERSION = "1.0.0"


def build_cache_key(
    *,
    call_type: str,
    model: str,
    prompt_version: str,
    schema_version: str,
    payload: Any,
) -> str:
    canonical = json.dumps(
        {
            "cache_version": CACHE_VERSION,
            "call_type": call_type,
            "model": model,
            "prompt_version": prompt_version,
            "schema_version": schema_version,
            "payload": payload,
        },
        sort_keys=True,
        ensure_ascii=True,
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _cache_file_path(cache_key: str, settings: Settings | None = None) -> Path:
    cfg = settings or get_settings()
    ensure_storage_dirs(cfg)
    safe_key = "".join(ch for ch in cache_key if ch in "0123456789abcdef")
    if len(safe_key) != 64:
        raise ValueError("Invalid cache key")
    target = (cfg.resolved_cache_dir / f"{safe_key}.json").resolve()
    if not target.is_relative_to(cfg.resolved_cache_dir):
        raise ValueError("Cache path traversal rejected")
    return target


def load_cached_response(
    cache_key: str, *, is_demo_case: bool, settings: Settings | None = None
) -> dict[str, Any] | None:
    if not is_demo_case:
        return None
    path = _cache_file_path(cache_key, settings)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("cache_key") == cache_key and "response" in data:
            return data["response"]
    except Exception:
        return None
    return None


def save_cached_response(
    cache_key: str,
    *,
    is_demo_case: bool,
    call_type: str,
    model: str,
    response_dict: dict[str, Any],
    settings: Settings | None = None,
) -> None:
    if not is_demo_case:
        return
    path = _cache_file_path(cache_key, settings)
    envelope = {
        "cache_key": cache_key,
        "call_type": call_type,
        "model": model,
        "response": response_dict,
    }
    path.write_text(json.dumps(envelope, indent=2, ensure_ascii=False), encoding="utf-8")
