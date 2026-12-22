"""Validation primitives for AURA's versioned academic reference registry.

This module is deliberately fail-closed and uses only the Python standard library.
It validates the new registry manifest and the existing catalogue JSON format,
allowing incremental migration without changing current calculation behaviour.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlparse
import json
import re
from typing import Callable, Any

SUPPORTED_SCOPE = "affiliated_non_autonomous"
UNSUPPORTED_SCOPES = {"autonomous", "university_department"}
CREDIT_STATES = {"verified_exact", "verified_non_credit", "provisional_median", "unresolved"}


class ReferenceRegistryError(ValueError):
    """Raised when academic reference data violates a registry invariant."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ReferenceRegistryError(message)


def validate_registry(registry: dict[str, Any], catalogue_loader: Callable[[str], dict[str, Any]] | None = None) -> dict[str, int]:
    _require(isinstance(registry, dict), "registry must be an object")
    _require(registry.get("institution_scope") == SUPPORTED_SCOPE, "registry scope must be affiliated_non_autonomous")
    _require(registry.get("calculation_enabled") is False, "Stage 2 registry must not enable calculations")
    _require(registry.get("schema_version") == "1.0.0", "unsupported registry schema version")
    _require(isinstance(registry.get("registry_revision"), int) and registry["registry_revision"] > 0, "registry_revision must be a positive integer")
    _require(UNSUPPORTED_SCOPES.issubset(set(registry.get("unsupported_institution_scopes", []))), "autonomous and university_department scopes must remain explicitly unsupported")
    _require(set(registry.get("credit_confidence_states", [])) == CREDIT_STATES, "credit confidence states are incomplete")
    _require(registry.get("matching_policy") == ["institution_scope", "admission_cohort_and_regulation_version", "programme_and_department", "curriculum_version", "semester_and_course_code"], "matching policy order is invalid")

    entries = registry.get("programme_catalogues")
    _require(isinstance(entries, list) and entries, "programme_catalogues must be a non-empty array")
    ids: set[str] = set()
    identities: set[tuple[str, str, str, str]] = set()
    loaded = 0
    for entry in entries:
        _require(isinstance(entry, dict), "catalogue entry must be an object")
        cid = entry.get("catalogue_id")
        _require(isinstance(cid, str) and cid.strip(), "catalogue_id is required")
        _require(cid not in ids, f"duplicate catalogue_id: {cid}")
        ids.add(cid)
        _require(entry.get("institution_scope") == SUPPORTED_SCOPE, f"{cid}: unsupported institution scope")
        _require(entry.get("calculation_enabled") is False, f"{cid}: calculation must remain disabled")
        _require(entry.get("credit_policy") == "exact_source_only", f"{cid}: unsafe credit policy")
        _require(entry.get("status") in {"verified_reference", "partially_verified", "not_yet_supported"}, f"{cid}: invalid coverage status")
        identity = (entry.get("programme_code"), entry.get("regulation_id"), entry.get("regulation_revision"), entry.get("curriculum_version"))
        _require(all(isinstance(v, str) and v for v in identity), f"{cid}: incomplete academic identity")
        _require(identity not in identities, f"{cid}: duplicate programme/regulation/revision/curriculum identity")
        identities.add(identity)
        if catalogue_loader:
            catalogue = catalogue_loader(entry["catalogue_path"])
            validate_legacy_catalogue(catalogue, cid)
            _require(catalogue.get("catalogue_id") == cid, f"{cid}: manifest/catalogue ID mismatch")
            _require(catalogue.get("ruleset_id") == entry.get("regulation_id"), f"{cid}: regulation mismatch")
            loaded += 1
    return {"catalogues": len(entries), "catalogues_loaded": loaded}


def validate_legacy_catalogue(catalogue: dict[str, Any], label: str = "catalogue") -> dict[str, int]:
    """Validate legacy catalogue rows without mutating or reinterpreting their data."""
    _require(isinstance(catalogue, dict), f"{label}: catalogue must be an object")
    _require(isinstance(catalogue.get("source_url"), str) and urlparse(catalogue["source_url"]).scheme == "https", f"{label}: official HTTPS source_url is required")
    courses = catalogue.get("courses")
    _require(isinstance(courses, list), f"{label}: courses must be an array")
    seen: set[tuple[int | None, str]] = set()
    verified = 0
    provisional = 0
    for index, row in enumerate(courses):
        where = f"{label}.courses[{index}]"
        _require(isinstance(row, dict), f"{where}: row must be an object")
        code = row.get("course_code")
        semester = row.get("semester")
        if code:
            normalized = str(code).strip().upper()
            _require(bool(re.fullmatch(r"[A-Z0-9]{3,16}", normalized)), f"{where}: invalid course code")
            key = (semester, normalized)
            _require(key not in seen, f"{where}: duplicate course identity {key}")
            seen.add(key)
        page = row.get("source_pdf_page")
        _require(isinstance(page, int) and not isinstance(page, bool) and page > 0, f"{where}: positive 1-based source_pdf_page is required")
        source = row.get("source_url") or catalogue.get("source_url")
        _require(isinstance(source, str) and urlparse(source).scheme == "https", f"{where}: official HTTPS source URL is required")
        _require(bool(row.get("source_section") or row.get("source_clause")), f"{where}: source_section or source_clause is required")
        try:
            credits = Decimal(str(row.get("credits")))
        except (InvalidOperation, TypeError, ValueError):
            raise ReferenceRegistryError(f"{where}: credits must be a finite decimal") from None
        _require(credits.is_finite() and Decimal("0") <= credits <= Decimal("30"), f"{where}: credits outside supported range")
        kind = row.get("kind")
        if kind in {"mandatory_non_credit", "non_credit"}:
            _require(credits == 0 and row.get("eligible_for_gpa") is False, f"{where}: verified non-credit row must be zero-credit and GPA-ineligible")
        _require(row.get("credit_confidence") != "provisional_median", f"{where}: provisional median cannot be stored as verified catalogue credit")
        verified += 1
    return {"course_rows": len(courses), "coded_course_rows": len(seen), "source_checked_rows": verified, "provisional_rows": provisional}
