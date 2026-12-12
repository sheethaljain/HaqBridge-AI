"""Deterministic normalization utilities for names, dates, and income."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import difflib
import re
import unicodedata


@dataclass(frozen=True)
class NameComparison:
    classification: str  # exact | minor_variation | major_mismatch
    similarity: float
    reason: str


def normalize_name(raw: str | int | float | None) -> str | None:
    if raw is None:
        return None
    text = unicodedata.normalize("NFKC", str(raw))
    text = re.sub(r"[.,\-_/]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text or None


def _tokens_match_with_initials(tokens_a: list[str], tokens_b: list[str]) -> bool:
    if len(tokens_a) != len(tokens_b):
        return False
    matched_any_initial = False
    for ta, tb in zip(tokens_a, tokens_b):
        if ta == tb:
            continue
        if (len(ta) == 1 and tb.startswith(ta)) or (len(tb) == 1 and ta.startswith(tb)):
            matched_any_initial = True
            continue
        return False
    return matched_any_initial


def compare_names(raw_a: str | None, raw_b: str | None) -> NameComparison:
    norm_a = normalize_name(raw_a)
    norm_b = normalize_name(raw_b)
    if not norm_a or not norm_b:
        return NameComparison("major_mismatch", 0.0, "Missing name value.")
    if norm_a == norm_b:
        return NameComparison("exact", 1.0, "Exact normalized match.")

    tokens_a = norm_a.split()
    tokens_b = norm_b.split()
    if _tokens_match_with_initials(tokens_a, tokens_b):
        return NameComparison(
            "minor_variation",
            0.9,
            "Possible initial or abbreviated name variation requiring human verification.",
        )

    ratio = difflib.SequenceMatcher(None, norm_a, norm_b).ratio()
    if ratio >= 0.78:
        return NameComparison(
            "minor_variation",
            round(ratio, 3),
            "Minor spelling variation requiring human verification.",
        )

    # Check subset of tokens (e.g. missing middle name)
    set_a = set(tokens_a)
    set_b = set(tokens_b)
    if set_a and set_b and (set_a.issubset(set_b) or set_b.issubset(set_a)):
        return NameComparison(
            "minor_variation",
            round(ratio, 3),
            "Partial name match (possible omitted middle/last token) requiring human verification.",
        )

    return NameComparison(
        "major_mismatch",
        round(ratio, 3),
        "Significant applicant name discrepancy across documents.",
    )


@dataclass(frozen=True)
class NormalizedDate:
    raw: str | None
    iso_date: date | None
    valid: bool
    ambiguous: bool
    reason: str | None = None


_MONTH_FORMATS = (
    "%Y-%m-%d",
    "%d %B %Y",
    "%d %b %Y",
    "%B %d, %Y",
    "%b %d, %Y",
    "%B %d %Y",
    "%b %d %Y",
    "%d-%b-%Y",
    "%d-%B-%Y",
)


def normalize_date(raw: str | int | float | None) -> NormalizedDate:
    if raw is None:
        return NormalizedDate(raw=None, iso_date=None, valid=False, ambiguous=False, reason="Missing date.")
    text = unicodedata.normalize("NFKC", str(raw)).strip()
    if not text:
        return NormalizedDate(raw=text, iso_date=None, valid=False, ambiguous=False, reason="Empty date.")

    # Strip ordinal suffixes like 15th June 2005
    cleaned = re.sub(r"(\d+)(st|nd|rd|th)\b", r"\1", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    for fmt in _MONTH_FORMATS:
        try:
            dt = datetime.strptime(cleaned, fmt).date()
            return NormalizedDate(raw=text, iso_date=dt, valid=True, ambiguous=False)
        except ValueError:
            continue

    # Numeric DD/MM/YYYY or MM/DD/YYYY or DD-MM-YYYY
    m = re.fullmatch(r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})", cleaned)
    if m:
        p1, p2, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if p1 <= 12 and p2 <= 12 and p1 != p2:
            return NormalizedDate(
                raw=text,
                iso_date=None,
                valid=False,
                ambiguous=True,
                reason=f"Ambiguous numeric date '{text}' (could be DD/MM or MM/DD).",
            )
        # Try DD/MM/YYYY first (standard in India)
        day, month = (p1, p2) if p1 > 12 or p1 == p2 else (p2, p1)
        try:
            dt = date(year, month, day)
            return NormalizedDate(raw=text, iso_date=dt, valid=True, ambiguous=False)
        except ValueError:
            return NormalizedDate(
                raw=text,
                iso_date=None,
                valid=False,
                ambiguous=False,
                reason=f"Invalid calendar date '{text}'.",
            )

    return NormalizedDate(
        raw=text,
        iso_date=None,
        valid=False,
        ambiguous=False,
        reason=f"Unrecognized date format '{text}'.",
    )


@dataclass(frozen=True)
class NormalizedIncome:
    raw: str | None
    amount: Decimal | None
    currency: str
    canonical_period: str
    valid: bool
    reason: str | None = None


def normalize_currency(raw_currency: str | None, raw_amount_text: str | None = None) -> str:
    combined = f"{raw_currency or ''} {raw_amount_text or ''}".strip().lower()
    if not combined:
        return "UNKNOWN"
    if "inr" in combined or "rs" in combined or "rupee" in combined or "₹" in combined:
        return "INR"
    if "usd" in combined or "$" in combined:
        return "USD"
    if "eur" in combined or "€" in combined:
        return "EUR"
    if raw_currency:
        cleaned = re.sub(r"[^A-Za-z]", "", str(raw_currency)).upper()
        if cleaned:
            return cleaned
    return "UNKNOWN"


def normalize_period(raw_period: str | None) -> str:
    if not raw_period:
        return "UNSPECIFIED"
    text = unicodedata.normalize("NFKC", str(raw_period)).strip().lower()
    if not text:
        return "UNSPECIFIED"
    if "month" in text:
        return "MONTHLY"
    m = re.search(r"(20\d{2})\s*[-–/to]+\s*(20\d{2}|\d{2})", text)
    if m:
        start_y = int(m.group(1))
        end_part = m.group(2)
        end_y = int(end_part) if len(end_part) == 4 else (start_y // 100) * 100 + int(end_part)
        return f"FY:{start_y}-{end_y}"
    if "annual" in text or "year" in text or "fy" in text:
        return "ANNUAL_UNSPECIFIED_YEAR"
    return re.sub(r"\s+", "_", text).upper()


def normalize_income(
    raw_amount: str | int | float | None,
    raw_currency: str | None = None,
    raw_period: str | None = None,
) -> NormalizedIncome:
    currency = normalize_currency(raw_currency, str(raw_amount) if raw_amount is not None else None)
    period = normalize_period(raw_period)

    if raw_amount is None:
        return NormalizedIncome(
            raw=None,
            amount=None,
            currency=currency,
            canonical_period=period,
            valid=False,
            reason="Missing income amount.",
        )

    text = unicodedata.normalize("NFKC", str(raw_amount)).strip()
    if not text:
        return NormalizedIncome(
            raw=text,
            amount=None,
            currency=currency,
            canonical_period=period,
            valid=False,
            reason="Empty income amount.",
        )

    # Strip currency symbols/labels and Indian commas (e.g. INR 1,20,000.00 -> 120000.00)
    numeric_candidate = re.sub(r"(?i)\b(inr|rs\.?|rupees?|usd|eur)\b", "", text)
    numeric_candidate = numeric_candidate.replace("₹", "").replace("$", "").replace("€", "")
    numeric_candidate = numeric_candidate.replace(",", "").replace(" ", "").strip()
    # Handle "/-" suffix common in Indian documents
    numeric_candidate = re.sub(r"/-$", "", numeric_candidate)

    if not re.fullmatch(r"-?\d+(\.\d+)?", numeric_candidate):
        return NormalizedIncome(
            raw=text,
            amount=None,
            currency=currency,
            canonical_period=period,
            valid=False,
            reason=f"Could not parse numeric income from '{text}'.",
        )

    try:
        amount = Decimal(numeric_candidate)
    except InvalidOperation:
        return NormalizedIncome(
            raw=text,
            amount=None,
            currency=currency,
            canonical_period=period,
            valid=False,
            reason=f"Invalid decimal income '{text}'.",
        )

    if amount < 0:
        return NormalizedIncome(
            raw=text,
            amount=None,
            currency=currency,
            canonical_period=period,
            valid=False,
            reason="Negative income value is invalid.",
        )

    return NormalizedIncome(
        raw=text,
        amount=amount,
        currency=currency,
        canonical_period=period,
        valid=True,
    )


def periods_compatible(period_a: str, period_b: str) -> bool:
    if period_a == "MONTHLY" or period_b == "MONTHLY":
        return period_a == period_b
    if period_a == "UNSPECIFIED" or period_b == "UNSPECIFIED":
        return False
    if period_a == period_b:
        return True
    if period_a == "ANNUAL_UNSPECIFIED_YEAR" or period_b == "ANNUAL_UNSPECIFIED_YEAR":
        return False
    return False
