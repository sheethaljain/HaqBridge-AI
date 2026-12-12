"""Tests for deterministic normalization of names, dates, and incomes."""

from decimal import Decimal
from app.validators.normalization import (
    compare_names,
    normalize_date,
    normalize_income,
    normalize_name,
    periods_compatible,
)


def test_name_normalization_and_comparison():
    assert normalize_name("  Aarav   Dev.  Rao ") == "aarav dev rao"
    assert compare_names("Aarav Dev Rao", "  aarav  dev   rao ").classification == "exact"
    assert compare_names("Aarav Dev Rao", "A. Dev Rao").classification == "minor_variation"
    assert compare_names("Aarav Dev Rao", "Arav Dev Rao").classification == "minor_variation"
    assert compare_names("Aarav Dev Rao", "Vikram Singhania").classification == "major_mismatch"


def test_date_normalization_and_ambiguity():
    d1 = normalize_date("15 June 2005")
    assert d1.valid and not d1.ambiguous and str(d1.iso_date) == "2005-06-15"

    d2 = normalize_date("2026-09-10")
    assert d2.valid and str(d2.iso_date) == "2026-09-10"

    d3 = normalize_date("25/09/2026")
    assert d3.valid and str(d3.iso_date) == "2026-09-25"

    ambig = normalize_date("05/06/2026")
    assert not ambig.valid and ambig.ambiguous

    invalid = normalize_date("31 February 2026")
    assert not invalid.valid and not invalid.ambiguous


def test_income_normalization_indian_grouping_and_periods():
    i1 = normalize_income("INR 1,20,000", "INR", "Financial Year 2025-2026")
    i2 = normalize_income("₹ 120000/-", None, "FY 2025-26")
    assert i1.valid and i2.valid
    assert i1.amount == Decimal("120000")
    assert i2.amount == Decimal("120000")
    assert i1.currency == "INR" and i2.currency == "INR"
    assert periods_compatible(i1.canonical_period, i2.canonical_period)

    monthly = normalize_income("10,000", "INR", "Monthly")
    assert monthly.canonical_period == "MONTHLY"
    assert not periods_compatible(i1.canonical_period, monthly.canonical_period)

    missing = normalize_income(None, "INR", "FY 2025-26")
    assert not missing.valid
