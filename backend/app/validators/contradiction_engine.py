"""Standalone deterministic cross-document & scheme validation engine.

This module MUST NOT import or depend on Gemini. It operates solely on
confirmed structured document extractions and deterministic scheme rules.
"""

from datetime import date
from decimal import Decimal
from itertools import combinations

from app.schemas.document import DocumentRecord
from app.schemas.extraction import ExtractedField
from app.schemas.finding import ConflictingValue, EvidenceReference, Finding
from app.validators.normalization import (
    compare_names,
    normalize_date,
    normalize_income,
    normalize_name,
    periods_compatible,
)


def _stable_id(rule_id: str, slot_ids: list[str], field_name: str, extra: str = "") -> str:
    slots = "+".join(sorted(slot_ids))
    suffix = f"::{extra}" if extra else ""
    return f"{rule_id}::{slots}::{field_name}{suffix}"


def _field_obj(doc: DocumentRecord, field_name: str) -> ExtractedField | None:
    if not doc.confirmed_extraction:
        return None
    return getattr(doc.confirmed_extraction.fields, field_name, None)


def _evidence_for(doc: DocumentRecord, field_name: str, field: ExtractedField | None) -> EvidenceReference:
    return EvidenceReference(
        document_id=doc.id,
        field_name=field_name,
        observed_value=str(field.value) if field and field.value is not None else None,
        source_snippet=field.source_snippet if field else None,
        page_number=field.page_number if field else None,
    )


def _conflicting_val(
    doc: DocumentRecord,
    field_name: str,
    field: ExtractedField | None,
    normalized: str | None = None,
) -> ConflictingValue:
    doc_type = doc.confirmed_extraction.document_type if doc.confirmed_extraction else doc.document_type
    return ConflictingValue(
        document_id=doc.id,
        document_name=doc.original_filename,
        document_type=doc_type,
        field_name=field_name,
        raw_value=str(field.value) if field and field.value is not None else None,
        normalized_value=normalized,
        source_snippet=field.source_snippet if field else None,
        page_number=field.page_number if field else None,
    )


def _rule_map(scheme: dict) -> dict[str, dict]:
    return {r["rule_id"]: r for r in scheme.get("rules", [])}


def _find_submission_date(documents: list[DocumentRecord]) -> tuple[date | None, DocumentRecord | None]:
    for doc in documents:
        if not doc.confirmed_extraction:
            continue
        if doc.confirmed_extraction.document_type == "scholarship_application":
            sub_field = _field_obj(doc, "submission_date")
            if sub_field and sub_field.status == "extracted" and sub_field.value is not None:
                nd = normalize_date(sub_field.value)
                if nd.valid and nd.iso_date:
                    return nd.iso_date, doc
    return None, None


def run_deterministic_validation(
    documents: list[DocumentRecord],
    scheme: dict,
    *,
    evaluation_today: date | None = None,
) -> list[Finding]:
    """Run all deterministic validation rules and return stable-ID findings."""
    today = evaluation_today or date.today()
    rules = _rule_map(scheme)
    findings: list[Finding] = []

    extracted_docs = [d for d in documents if d.confirmed_extraction is not None]

    # ------------------------------------------------------------
    # RULE 6: Missing Required Documents
    # ------------------------------------------------------------
    req_rule = rules.get("RULE_REQUIRED_DOCUMENTS", {})
    required_types = req_rule.get("parameters", {}).get(
        "required_types", scheme.get("required_document_types", [])
    )
    present_types = {d.confirmed_extraction.document_type for d in extracted_docs}
    for req_type in required_types:
        if req_type not in present_types:
            findings.append(
                Finding(
                    id=_stable_id("RULE_REQUIRED_DOCUMENTS", [f"missing_{req_type}"], "document_type"),
                    rule_id="RULE_REQUIRED_DOCUMENTS",
                    type="missing_required_document",
                    severity="critical",
                    title=f"Missing required document: {req_type.replace('_', ' ').title()}",
                    description=(
                        f"The sample scheme '{scheme['scheme_name']}' requires a confirmed "
                        f"'{req_type.replace('_', ' ')}' document, which is not present among active uploads."
                    ),
                    involved_document_ids=[],
                    involved_fields=["document_type"],
                    conflicting_values=[],
                    evidence=[],
                    rule_reference=req_rule.get("title", "Required Supporting Documents Present"),
                    status="open",
                    metadata={"missing_document_type": req_type},
                )
            )

    # ------------------------------------------------------------
    # RULE 7: Wrong, Unknown, or Uncertain Document Types / Unreadable Fields
    # ------------------------------------------------------------
    doc_type_rule = rules.get("RULE_DOCUMENT_TYPE_VALIDITY", {})
    for doc in extracted_docs:
        ext = doc.confirmed_extraction
        assert ext is not None
        if ext.document_type in {"unknown", "other"}:
            findings.append(
                Finding(
                    id=_stable_id("RULE_DOCUMENT_TYPE_VALIDITY", [doc.slot_id], "document_type"),
                    rule_id="RULE_DOCUMENT_TYPE_VALIDITY",
                    type="unexpected_or_unknown_document_type",
                    severity="warning",
                    title=f"Unclassified or unexpected document type ({doc.original_filename})",
                    description=(
                        f"Document '{doc.original_filename}' was classified as '{ext.document_type}'. "
                        "Verify whether it belongs to the expected scheme document category."
                    ),
                    involved_document_ids=[doc.id],
                    involved_fields=["document_type"],
                    conflicting_values=[_conflicting_val(doc, "document_type", None, ext.document_type)],
                    evidence=[
                        EvidenceReference(
                            document_id=doc.id,
                            field_name="document_type",
                            observed_value=ext.document_type,
                            source_snippet=ext.relevant_text[:200] if ext.relevant_text else None,
                            page_number=1,
                        )
                    ],
                    rule_reference=doc_type_rule.get("title", "Valid Document Classification"),
                    status="needs_review",
                )
            )

        # Check key fields that are unreadable or uncertain
        key_fields_for_doc = ["applicant_name"]
        if ext.document_type == "income_certificate":
            key_fields_for_doc.extend(["annual_income", "income_period", "expiry_date"])
        elif ext.document_type == "scholarship_application":
            key_fields_for_doc.extend(["annual_income", "income_period", "date_of_birth"])

        for fname in key_fields_for_doc:
            fobj = _field_obj(doc, fname)
            if fobj and fobj.status in {"uncertain", "unreadable"}:
                findings.append(
                    Finding(
                        id=_stable_id("RULE_DOCUMENT_TYPE_VALIDITY", [doc.slot_id], fname, "uncertain"),
                        rule_id="RULE_DOCUMENT_TYPE_VALIDITY",
                        type="uncertain_or_unreadable_field",
                        severity="warning",
                        title=f"Uncertain or unreadable {fname.replace('_', ' ')} in {doc.original_filename}",
                        description=(
                            f"Field '{fname}' in '{doc.original_filename}' has extraction status "
                            f"'{fobj.status}' and requires human review before confirmation."
                        ),
                        involved_document_ids=[doc.id],
                        involved_fields=[fname],
                        conflicting_values=[_conflicting_val(doc, fname, fobj)],
                        evidence=[_evidence_for(doc, fname, fobj)],
                        rule_reference="Human Verification Required",
                        status="needs_review",
                    )
                )

    # ------------------------------------------------------------
    # RULE 1: Applicant Name Discrepancy
    # ------------------------------------------------------------
    name_rule = rules.get("RULE_NAME_CONSISTENCY", {})
    name_docs: list[tuple[DocumentRecord, ExtractedField]] = []
    for doc in extracted_docs:
        nf = _field_obj(doc, "applicant_name")
        if nf and nf.status == "extracted" and nf.value is not None and str(nf.value).strip():
            name_docs.append((doc, nf))

    for (doc_a, fa), (doc_b, fb) in combinations(name_docs, 2):
        cmp = compare_names(str(fa.value), str(fb.value))
        if cmp.classification == "exact":
            continue
        severity = "warning" if cmp.classification == "minor_variation" else "critical"
        status = "needs_review" if cmp.classification == "minor_variation" else "open"
        findings.append(
            Finding(
                id=_stable_id("RULE_NAME_CONSISTENCY", [doc_a.slot_id, doc_b.slot_id], "applicant_name"),
                rule_id="RULE_NAME_CONSISTENCY",
                type="name_discrepancy",
                severity=severity,
                title=f"Applicant name discrepancy between {doc_a.original_filename} and {doc_b.original_filename}",
                description=(
                    f"'{fa.value}' in {doc_a.original_filename} differs from "
                    f"'{fb.value}' in {doc_b.original_filename}. {cmp.reason}"
                ),
                involved_document_ids=[doc_a.id, doc_b.id],
                involved_fields=["applicant_name"],
                conflicting_values=[
                    _conflicting_val(doc_a, "applicant_name", fa, normalize_name(fa.value)),
                    _conflicting_val(doc_b, "applicant_name", fb, normalize_name(fb.value)),
                ],
                evidence=[
                    _evidence_for(doc_a, "applicant_name", fa),
                    _evidence_for(doc_b, "applicant_name", fb),
                ],
                rule_reference=name_rule.get("title", "Consistent Applicant Name"),
                status=status,
                metadata={"similarity": cmp.similarity, "classification": cmp.classification},
            )
        )

    # ------------------------------------------------------------
    # RULE 2: Date of Birth Discrepancy & Ambiguity
    # ------------------------------------------------------------
    dob_rule = rules.get("RULE_DOB_CONSISTENCY", {})
    valid_dobs: list[tuple[DocumentRecord, ExtractedField, date]] = []
    for doc in extracted_docs:
        df = _field_obj(doc, "date_of_birth")
        if df and df.status == "extracted" and df.value is not None and str(df.value).strip():
            nd = normalize_date(df.value)
            if nd.ambiguous or not nd.valid:
                findings.append(
                    Finding(
                        id=_stable_id("RULE_DOB_CONSISTENCY", [doc.slot_id], "date_of_birth", "ambiguous"),
                        rule_id="RULE_DOB_CONSISTENCY",
                        type="ambiguous_or_invalid_date",
                        severity="warning",
                        title=f"Ambiguous or invalid date of birth in {doc.original_filename}",
                        description=nd.reason or "Date of birth requires manual review.",
                        involved_document_ids=[doc.id],
                        involved_fields=["date_of_birth"],
                        conflicting_values=[_conflicting_val(doc, "date_of_birth", df)],
                        evidence=[_evidence_for(doc, "date_of_birth", df)],
                        rule_reference=dob_rule.get("title", "Consistent Date of Birth"),
                        status="needs_review",
                    )
                )
            elif nd.iso_date:
                valid_dobs.append((doc, df, nd.iso_date))

    for (doc_a, fa, da), (doc_b, fb, db) in combinations(valid_dobs, 2):
        if da != db:
            findings.append(
                Finding(
                    id=_stable_id("RULE_DOB_CONSISTENCY", [doc_a.slot_id, doc_b.slot_id], "date_of_birth"),
                    rule_id="RULE_DOB_CONSISTENCY",
                    type="dob_discrepancy",
                    severity="critical",
                    title=f"Date of birth mismatch between {doc_a.original_filename} and {doc_b.original_filename}",
                    description=(
                        f"Date of birth '{fa.value}' ({da.isoformat()}) in {doc_a.original_filename} "
                        f"conflicts with '{fb.value}' ({db.isoformat()}) in {doc_b.original_filename}."
                    ),
                    involved_document_ids=[doc_a.id, doc_b.id],
                    involved_fields=["date_of_birth"],
                    conflicting_values=[
                        _conflicting_val(doc_a, "date_of_birth", fa, da.isoformat()),
                        _conflicting_val(doc_b, "date_of_birth", fb, db.isoformat()),
                    ],
                    evidence=[
                        _evidence_for(doc_a, "date_of_birth", fa),
                        _evidence_for(doc_b, "date_of_birth", fb),
                    ],
                    rule_reference=dob_rule.get("title", "Consistent Date of Birth"),
                    status="open",
                )
            )

    # ------------------------------------------------------------
    # RULE 3: Annual Income Discrepancy
    # ------------------------------------------------------------
    inc_rule = rules.get("RULE_INCOME_CONSISTENCY", {})
    income_docs: list[tuple[DocumentRecord, ExtractedField, Decimal, str, str]] = []
    for doc in extracted_docs:
        inc_f = _field_obj(doc, "annual_income")
        cur_f = _field_obj(doc, "income_currency")
        per_f = _field_obj(doc, "income_period")
        if inc_f and inc_f.status == "extracted" and inc_f.value is not None:
            norm_inc = normalize_income(
                inc_f.value,
                str(cur_f.value) if cur_f and cur_f.value is not None else None,
                str(per_f.value) if per_f and per_f.value is not None else None,
            )
            if not norm_inc.valid or norm_inc.amount is None:
                findings.append(
                    Finding(
                        id=_stable_id("RULE_INCOME_CONSISTENCY", [doc.slot_id], "annual_income", "invalid"),
                        rule_id="RULE_INCOME_CONSISTENCY",
                        type="unparseable_income",
                        severity="warning",
                        title=f"Unverified income value in {doc.original_filename}",
                        description=norm_inc.reason or "Annual income could not be parsed cleanly.",
                        involved_document_ids=[doc.id],
                        involved_fields=["annual_income"],
                        conflicting_values=[_conflicting_val(doc, "annual_income", inc_f)],
                        evidence=[_evidence_for(doc, "annual_income", inc_f)],
                        rule_reference=inc_rule.get("title", "Consistent Annual Household Income"),
                        status="needs_review",
                    )
                )
            else:
                income_docs.append((doc, inc_f, norm_inc.amount, norm_inc.currency, norm_inc.canonical_period))

    for (doc_a, fa, amt_a, cur_a, per_a), (doc_b, fb, amt_b, cur_b, per_b) in combinations(income_docs, 2):
        # Check currency compatibility
        effective_cur_a = "INR" if cur_a == "UNKNOWN" and cur_b == "INR" else cur_a
        effective_cur_b = "INR" if cur_b == "UNKNOWN" and cur_a == "INR" else cur_b
        if effective_cur_a != effective_cur_b:
            findings.append(
                Finding(
                    id=_stable_id("RULE_INCOME_CONSISTENCY", [doc_a.slot_id, doc_b.slot_id], "income_currency"),
                    rule_id="RULE_INCOME_CONSISTENCY",
                    type="incompatible_income_currency",
                    severity="warning",
                    title="Income currencies differ across documents",
                    description=(
                        f"{doc_a.original_filename} reports currency '{cur_a}', while "
                        f"{doc_b.original_filename} reports '{cur_b}'. Direct numeric comparison cannot be assumed."
                    ),
                    involved_document_ids=[doc_a.id, doc_b.id],
                    involved_fields=["annual_income", "income_currency"],
                    conflicting_values=[
                        _conflicting_val(doc_a, "annual_income", fa, f"{cur_a} {amt_a}"),
                        _conflicting_val(doc_b, "annual_income", fb, f"{cur_b} {amt_b}"),
                    ],
                    evidence=[
                        _evidence_for(doc_a, "annual_income", fa),
                        _evidence_for(doc_b, "annual_income", fb),
                    ],
                    rule_reference=inc_rule.get("title", "Consistent Annual Household Income"),
                    status="needs_review",
                )
            )
            continue

        if not periods_compatible(per_a, per_b):
            findings.append(
                Finding(
                    id=_stable_id("RULE_INCOME_CONSISTENCY", [doc_a.slot_id, doc_b.slot_id], "income_period"),
                    rule_id="RULE_INCOME_CONSISTENCY",
                    type="incompatible_income_period",
                    severity="warning",
                    title="Income reporting periods are missing or incompatible",
                    description=(
                        f"{doc_a.original_filename} specifies period '{per_a}' while "
                        f"{doc_b.original_filename} specifies '{per_b}'. Confirm whether both refer to the same financial year."
                    ),
                    involved_document_ids=[doc_a.id, doc_b.id],
                    involved_fields=["annual_income", "income_period"],
                    conflicting_values=[
                        _conflicting_val(doc_a, "annual_income", fa, f"{per_a}: {amt_a}"),
                        _conflicting_val(doc_b, "annual_income", fb, f"{per_b}: {amt_b}"),
                    ],
                    evidence=[
                        _evidence_for(doc_a, "annual_income", fa),
                        _evidence_for(doc_b, "annual_income", fb),
                    ],
                    rule_reference=inc_rule.get("title", "Consistent Annual Household Income"),
                    status="needs_review",
                )
            )
            continue

        if amt_a != amt_b:
            diff = abs(amt_a - amt_b)
            disp_cur = effective_cur_a if effective_cur_a != "UNKNOWN" else "INR"
            findings.append(
                Finding(
                    id=_stable_id("RULE_INCOME_CONSISTENCY", [doc_a.slot_id, doc_b.slot_id], "annual_income"),
                    rule_id="RULE_INCOME_CONSISTENCY",
                    type="income_discrepancy",
                    severity="critical",
                    title=f"Annual income mismatch of {disp_cur} {int(diff):,} across documents",
                    description=(
                        f"{doc_a.original_filename} declares {disp_cur} {int(amt_a):,} ({per_a}), whereas "
                        f"{doc_b.original_filename} states {disp_cur} {int(amt_b):,} ({per_b}) — "
                        f"a difference of {disp_cur} {int(diff):,}."
                    ),
                    involved_document_ids=[doc_a.id, doc_b.id],
                    involved_fields=["annual_income"],
                    conflicting_values=[
                        _conflicting_val(doc_a, "annual_income", fa, f"{disp_cur} {int(amt_a)}"),
                        _conflicting_val(doc_b, "annual_income", fb, f"{disp_cur} {int(amt_b)}"),
                    ],
                    evidence=[
                        _evidence_for(doc_a, "annual_income", fa),
                        _evidence_for(doc_b, "annual_income", fb),
                    ],
                    rule_reference=inc_rule.get("title", "Consistent Annual Household Income"),
                    status="open",
                    metadata={
                        "difference_amount": float(diff),
                        "currency": disp_cur,
                        "period": per_a,
                    },
                )
            )

    # ------------------------------------------------------------
    # RULE 4: Sample Scheme Income Ceiling Check (Demo Rule Only)
    # ------------------------------------------------------------
    thresh_rule = rules.get("RULE_INCOME_THRESHOLD", {})
    max_income = Decimal(str(thresh_rule.get("parameters", {}).get("max_annual_income", 250000)))
    req_currency = thresh_rule.get("parameters", {}).get("currency", "INR")
    for doc, inc_f, amt, cur, per in income_docs:
        if cur in {req_currency, "UNKNOWN"} and per != "MONTHLY" and amt > max_income:
            findings.append(
                Finding(
                    id=_stable_id("RULE_INCOME_THRESHOLD", [doc.slot_id], "annual_income"),
                    rule_id="RULE_INCOME_THRESHOLD",
                    type="sample_income_ceiling_exceeded",
                    severity="critical",
                    title=f"Income exceeds sample scheme ceiling in {doc.original_filename}",
                    description=(
                        f"Reported income {req_currency} {int(amt):,} exceeds the fictional demonstration ceiling "
                        f"of {req_currency} {int(max_income):,}. (Demonstration-rule check only, not official eligibility.)"
                    ),
                    involved_document_ids=[doc.id],
                    involved_fields=["annual_income"],
                    conflicting_values=[_conflicting_val(doc, "annual_income", inc_f, f"{req_currency} {int(amt)}")],
                    evidence=[_evidence_for(doc, "annual_income", inc_f)],
                    rule_reference=thresh_rule.get("title", "Sample Annual Income Ceiling"),
                    status="open",
                    metadata={"ceiling": float(max_income), "demonstration_only": True},
                )
            )

    # ------------------------------------------------------------
    # RULE 5 & RULE 8: Certificate Expiry & Issue Date vs Submission Date
    # ------------------------------------------------------------
    submission_date, _sub_doc = _find_submission_date(extracted_docs)
    expiry_rule = rules.get("RULE_CERTIFICATE_EXPIRY", {})
    issue_rule = rules.get("RULE_ISSUE_BEFORE_SUBMISSION", {})
    cert_types = set(
        expiry_rule.get("parameters", {}).get("target_document_types", ["income_certificate", "residence_certificate"])
    )

    for doc in extracted_docs:
        ext = doc.confirmed_extraction
        assert ext is not None
        if ext.document_type not in cert_types:
            continue

        exp_f = _field_obj(doc, "expiry_date")
        if exp_f and exp_f.status == "extracted" and exp_f.value is not None:
            nd_exp = normalize_date(exp_f.value)
            if nd_exp.ambiguous or not nd_exp.valid:
                findings.append(
                    Finding(
                        id=_stable_id("RULE_CERTIFICATE_EXPIRY", [doc.slot_id], "expiry_date", "ambiguous"),
                        rule_id="RULE_CERTIFICATE_EXPIRY",
                        type="ambiguous_expiry_date",
                        severity="warning",
                        title=f"Ambiguous or invalid expiry date in {doc.original_filename}",
                        description=nd_exp.reason or "Expiry date requires manual verification.",
                        involved_document_ids=[doc.id],
                        involved_fields=["expiry_date"],
                        conflicting_values=[_conflicting_val(doc, "expiry_date", exp_f)],
                        evidence=[_evidence_for(doc, "expiry_date", exp_f)],
                        rule_reference=expiry_rule.get("title", "Certificate Validity at Evaluation Date"),
                        status="needs_review",
                    )
                )
            elif nd_exp.iso_date:
                # Prefer submission date for historical validity; also note current readiness if expired today
                if submission_date and nd_exp.iso_date < submission_date:
                    findings.append(
                        Finding(
                            id=_stable_id("RULE_CERTIFICATE_EXPIRY", [doc.slot_id], "expiry_date"),
                            rule_id="RULE_CERTIFICATE_EXPIRY",
                            type="certificate_expired_at_submission",
                            severity="critical",
                            title=f"Certificate expired before application submission ({doc.original_filename})",
                            description=(
                                f"Certificate expiry date {nd_exp.iso_date.isoformat()} was before the "
                                f"application submission date {submission_date.isoformat()}."
                            ),
                            involved_document_ids=[doc.id],
                            involved_fields=["expiry_date"],
                            conflicting_values=[_conflicting_val(doc, "expiry_date", exp_f, nd_exp.iso_date.isoformat())],
                            evidence=[_evidence_for(doc, "expiry_date", exp_f)],
                            rule_reference=expiry_rule.get("title", "Certificate Validity at Evaluation Date"),
                            status="open",
                        )
                    )
                elif nd_exp.iso_date < today:
                    findings.append(
                        Finding(
                            id=_stable_id("RULE_CERTIFICATE_EXPIRY", [doc.slot_id], "expiry_date", "current"),
                            rule_id="RULE_CERTIFICATE_EXPIRY",
                            type="certificate_expired_for_current_readiness",
                            severity="warning",
                            title=f"Certificate valid at submission, now expired ({doc.original_filename})",
                            description=(
                                f"Certificate was valid at submission but expired on {nd_exp.iso_date.isoformat()} "
                                f"(prior to current readiness date {today.isoformat()}). A renewed certificate may be needed for reapplication."
                            ),
                            involved_document_ids=[doc.id],
                            involved_fields=["expiry_date"],
                            conflicting_values=[_conflicting_val(doc, "expiry_date", exp_f, nd_exp.iso_date.isoformat())],
                            evidence=[_evidence_for(doc, "expiry_date", exp_f)],
                            rule_reference=expiry_rule.get("title", "Certificate Validity at Evaluation Date"),
                            status="open",
                        )
                    )

        iss_f = _field_obj(doc, "issue_date")
        if iss_f and iss_f.status == "extracted" and iss_f.value is not None:
            nd_iss = normalize_date(iss_f.value)
            if nd_iss.ambiguous or not nd_iss.valid:
                findings.append(
                    Finding(
                        id=_stable_id("RULE_ISSUE_BEFORE_SUBMISSION", [doc.slot_id], "issue_date", "ambiguous"),
                        rule_id="RULE_ISSUE_BEFORE_SUBMISSION",
                        type="ambiguous_issue_date",
                        severity="warning",
                        title=f"Ambiguous or invalid issue date in {doc.original_filename}",
                        description=nd_iss.reason or "Issue date requires manual review.",
                        involved_document_ids=[doc.id],
                        involved_fields=["issue_date"],
                        conflicting_values=[_conflicting_val(doc, "issue_date", iss_f)],
                        evidence=[_evidence_for(doc, "issue_date", iss_f)],
                        rule_reference=issue_rule.get("title", "Certificate Issued Prior to Original Submission"),
                        status="needs_review",
                    )
                )
            elif nd_iss.iso_date and submission_date and nd_iss.iso_date > submission_date:
                findings.append(
                    Finding(
                        id=_stable_id("RULE_ISSUE_BEFORE_SUBMISSION", [doc.slot_id], "issue_date"),
                        rule_id="RULE_ISSUE_BEFORE_SUBMISSION",
                        type="issue_date_after_submission",
                        severity="informational",
                        title=f"Certificate issued after original submission date ({doc.original_filename})",
                        description=(
                            f"Certificate issue date ({nd_iss.iso_date.isoformat()}) is after the original "
                            f"application submission date ({submission_date.isoformat()}). A later replacement "
                            "document supports correction or reapplication, though it does not prove prior existence at original submission."
                        ),
                        involved_document_ids=[doc.id],
                        involved_fields=["issue_date"],
                        conflicting_values=[_conflicting_val(doc, "issue_date", iss_f, nd_iss.iso_date.isoformat())],
                        evidence=[_evidence_for(doc, "issue_date", iss_f)],
                        rule_reference=issue_rule.get("title", "Certificate Issued Prior to Original Submission"),
                        status="needs_review",
                    )
                )

    return findings
