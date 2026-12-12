"""Gemini Call 4 (Stretch): Multilingual explanation translation (English, Hindi, Kannada)."""

import json

from app.config import Settings, get_settings
from app.gemini.client import GeminiClientService
from app.gemini.prompts import TRANSLATION_PROMPT_VERSION, TRANSLATION_SYSTEM_INSTRUCTION
from app.schemas.analysis import RootCauseAnalysis
from app.schemas.recovery import (
    RecoveryRoadmap,
    SupportedLanguage,
    TranslatedExplanation,
)

TRANSLATION_SCHEMA_VERSION = "1.0.0"

LANGUAGE_LABELS = {
    "en": "English",
    "hi": "Hindi (हिन्दी)",
    "kn": "Kannada (ಕನ್ನಡ)",
}


def translate_investigation_with_gemini(
    *,
    case_id: str,
    target_language: SupportedLanguage,
    root_causes: RootCauseAnalysis | None,
    roadmap: RecoveryRoadmap | None,
    is_demo_case: bool,
    settings: Settings | None = None,
) -> tuple[TranslatedExplanation, dict]:
    cfg = settings or get_settings()
    client = GeminiClientService(cfg)

    source_payload = {
        "target_language": target_language,
        "target_language_label": LANGUAGE_LABELS[target_language],
        "root_cause_summary": root_causes.summary if root_causes else "No root-cause summary available.",
        "root_causes": [
            {
                "id": rc.id,
                "title": rc.title,
                "explanation": rc.explanation,
                "uncertainty": rc.uncertainty,
            }
            for rc in (root_causes.root_causes if root_causes else [])
        ],
        "roadmap_summary": roadmap.summary if roadmap else "No recovery roadmap available.",
        "actions": [
            {
                "id": a.id,
                "title": a.title,
                "description": a.description,
                "verification_instruction": a.verification_instruction,
                "suggested_authority": a.suggested_authority,
            }
            for a in (roadmap.actions if roadmap else [])
        ],
        "disclaimer": (
            roadmap.disclaimer
            if roadmap
            else "HaqBridge helps you prepare and understand your application. It does not determine official eligibility or guarantee approval."
        ),
    }

    prompt = (
        f"Translate the following explanation into {LANGUAGE_LABELS[target_language]} "
        f"(language code '{target_language}') at an eighth-grade reading level. "
        "Preserve all IDs, names, numbers, dates, and currency amounts exactly.\n\n"
        + json.dumps(source_payload, indent=2, ensure_ascii=False)
    )

    parsed, meta = client.generate_structured(
        case_id=case_id,
        call_type=f"translation_{target_language}",
        system_instruction=TRANSLATION_SYSTEM_INSTRUCTION,
        contents=[prompt],
        response_schema=TranslatedExplanation,
        prompt_version=TRANSLATION_PROMPT_VERSION,
        schema_version=TRANSLATION_SCHEMA_VERSION,
        cache_payload=source_payload,
        is_demo_case=is_demo_case,
        documents_processed=0,
    )
    parsed.language = target_language
    parsed.language_label = LANGUAGE_LABELS[target_language]
    if not parsed.ai_translated_notice:
        parsed.ai_translated_notice = f"AI-translated explanation ({LANGUAGE_LABELS[target_language]}). Document facts remain unchanged."
    return parsed, meta
