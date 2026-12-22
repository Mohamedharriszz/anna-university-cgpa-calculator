"""Fail-closed academic path resolver for AURA Stage 5.

A cohort mapping is a candidate only. It is not institutional verification and
never enables GPA/CGPA calculation.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import json
import re
from typing import Any

_POLICY_PATH = Path(__file__).resolve().parents[1] / "data" / "reference_registry" / "academic_path_policy.json"
_YEAR_RE = re.compile(r"^(20[0-9]{2})-(\d{2})$")
_INSTITUTION_ALIASES = {
    "non_autonomous_affiliated": "affiliated_non_autonomous",
    "affiliated_non_autonomous": "affiliated_non_autonomous",
    "non-autonomous affiliated": "affiliated_non_autonomous",
    "autonomous_affiliated": "autonomous",
    "autonomous": "autonomous",
    "university_department": "university_department",
    "anna_university_university_department": "university_department",
}


class AcademicPathResolutionError(ValueError):
    """Invalid or internally inconsistent academic path policy."""


@dataclass(frozen=True)
class AcademicPathResolution:
    supported: bool
    status: str
    institution_scope: str | None
    degree: str | None
    programme_code: str | None
    department_code: str | None
    admission_academic_year: str
    ruleset_id: str | None
    curriculum_id: str | None
    catalogue_id: str | None
    curriculum_label: str | None
    calculation_enabled: bool
    manual_review_required: bool
    review_gates: tuple[str, ...]
    reason: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["review_gates"] = list(self.review_gates)
        return data


def load_academic_path_policy(path: Path | None = None) -> dict[str, Any]:
    policy = json.loads((path or _POLICY_PATH).read_text(encoding="utf-8"))
    if not isinstance(policy, dict) or policy.get("schema_version") != "1.0.0":
        raise AcademicPathResolutionError("unsupported academic path policy schema")
    if policy.get("institution_scope") != "affiliated_non_autonomous" or policy.get("study_mode") != "full_time":
        raise AcademicPathResolutionError("academic path policy scope is unsafe")
    if policy.get("calculation_enabled") is not False:
        raise AcademicPathResolutionError("academic path policy cannot enable calculation")
    rules = policy.get("cohort_rules")
    if not isinstance(rules, list) or not rules:
        raise AcademicPathResolutionError("cohort rules are missing")
    years: set[int] = set()
    identities: set[tuple[str, str]] = set()
    for item in rules:
        start, end = item.get("admission_start"), item.get("admission_end")
        if not isinstance(start, int) or not isinstance(end, int) or start > end:
            raise AcademicPathResolutionError("invalid cohort year range")
        for year in range(start, end + 1):
            if year in years:
                raise AcademicPathResolutionError("overlapping admission cohort rules")
            years.add(year)
        identity = (item.get("ruleset_id"), item.get("curriculum_id"))
        if not all(isinstance(value, str) and value for value in identity) or identity in identities:
            raise AcademicPathResolutionError("invalid or duplicate curriculum identity")
        identities.add(identity)
        urls = item.get("source_urls")
        if not isinstance(urls, list) or not urls or any(not str(url).startswith("https://cac.annauniv.edu/") for url in urls):
            raise AcademicPathResolutionError("cohort rule requires official CAC source URLs")
    return policy


def _academic_year_start(value: str) -> int | None:
    match = _YEAR_RE.fullmatch((value or "").strip())
    if not match:
        return None
    start, suffix = int(match.group(1)), match.group(2)
    if int(suffix) != (start + 1) % 100:
        return None
    return start


def resolve_academic_path(
    *,
    institution_type: str,
    study_mode: str,
    degree: str,
    programme_code: str,
    department_code: str,
    admission_academic_year: str,
    current_academic_year: str | None = None,
    is_readmitted: bool = False,
    rejoining_academic_year: str | None = None,
    policy: dict[str, Any] | None = None,
) -> AcademicPathResolution:
    policy = policy or load_academic_path_policy()
    institution = _INSTITUTION_ALIASES.get((institution_type or "").strip().lower(), "unknown")
    mode = (study_mode or "").strip().lower().replace("-", "_")
    degree_value = (degree or "").strip().upper().replace(" ", "")
    programme = (programme_code or "").strip().upper().replace("&", "_").replace(" ", "_")
    department = (department_code or "").strip().upper().replace("&", "_").replace(" ", "_")
    year = _academic_year_start(admission_academic_year)
    gates = tuple(policy["mandatory_review_gates"])

    def result(supported: bool, status: str, reason: str, rule: dict[str, Any] | None = None, review: bool = True):
        return AcademicPathResolution(
            supported=supported, status=status, institution_scope=institution if institution != "unknown" else None,
            degree=degree.strip() or None, programme_code=programme or None, department_code=department or None,
            admission_academic_year=(admission_academic_year or "").strip(),
            ruleset_id=rule.get("ruleset_id") if rule else None,
            curriculum_id=rule.get("curriculum_id") if rule else None,
            catalogue_id=rule.get("catalogue_id") if rule else None,
            curriculum_label=rule.get("label") if rule else None,
            calculation_enabled=False, manual_review_required=review,
            review_gates=gates if review else (), reason=reason,
        )

    if institution != "affiliated_non_autonomous":
        return result(False, "unsupported_institution_scope", "Only affiliated non-autonomous colleges are in the current calculation pathway. Autonomous colleges and Anna University University Departments are separate unsupported institution categories.")
    if mode != "full_time":
        return result(False, "unsupported_study_mode", "Only full-time programmes are inventoried in the current pathway.")
    if degree_value != "B.TECH.":
        return result(False, "programme_catalogue_pending", "A B.E./B.Tech. programme listing is not a verified course catalogue. This resolver currently has course-level AI&DS catalogues only.")
    if programme != "AI_DS" or department != "AI_DS":
        return result(False, "programme_catalogue_pending", "The programme and department must both resolve to the AI&DS course catalogue. Other Stage 3 programme listings are discovery records only.")
    if year is None:
        return result(False, "invalid_admission_academic_year", "Admission academic year must use a valid YYYY-YY range such as 2024-25.")
    current_year = _academic_year_start(current_academic_year) if current_academic_year else None
    if current_academic_year and current_year is None:
        return result(False, "invalid_current_academic_year", "Current academic year must use a valid YYYY-YY range.")
    rule = next((item for item in policy["cohort_rules"] if item["admission_start"] <= year <= item["admission_end"]), None)
    if rule is None:
        return result(False, "cohort_not_verified", "No official cohort-to-curriculum candidate is recorded for this admission year. AURA will not infer a regulation.")
    if is_readmitted:
        if not rejoining_academic_year or _academic_year_start(rejoining_academic_year) is None:
            return result(True, "readmission_evidence_required", "Readmission/rejoining requires the official rejoining order and applicable curriculum. The admission-cohort candidate is not safe to apply automatically.", rule)
        return result(True, "readmission_manual_review", "Readmitted students require review of the original admission cohort, rejoining date, University/college order and applicable regulation. The candidate below is informational only.", rule)
    if rule["status"] == "transition_review_required":
        reason = "R2025 initial/revision transition requires the college-issued curriculum for the student's cohort and semester. The Revision 1 source states a 2026-27 effect for UG students; continuing-cohort application must be confirmed rather than inferred."
        if current_year is not None and current_year >= 2026 and year == 2025:
            reason += " This is a continuing 2025-26 cohort in/after 2026-27, so Revision 1 transition review is mandatory."
        return result(True, "transition_manual_review", reason, rule)
    return result(True, "candidate_only", "Cohort mapping is a candidate, not an approved student-level regulation decision. Confirm institution category, college-issued curriculum, electives, amendments and the applicable regulation before any calculation.", rule)
