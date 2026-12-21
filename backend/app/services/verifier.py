from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class VerificationResult:
    valid: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]


def _same_credit(left, right):
    try:
        a, b = Decimal(str(left)), Decimal(str(right))
        return a.is_finite() and b.is_finite() and a == b
    except (InvalidOperation, TypeError, ValueError):
        return False


def _valid_semester(value):
    # Reject booleans and fractional floats instead of silently coercing them.
    if isinstance(value, bool) or isinstance(value, float):
        return None
    if isinstance(value, str) and not value.strip().isdigit():
        return None
    try:
        semester = int(value)
        return semester if 1 <= semester <= 8 else None
    except (TypeError, ValueError, OverflowError):
        return None


def verify_course(record: dict, catalogue: dict, ruleset: dict) -> VerificationResult:
    errors = []
    warnings = []
    code = str(record.get("course_code", "")).strip().upper()

    if isinstance(catalogue.get("courses"), list):
        entry = next(
            (row for row in catalogue["courses"]
             if str(row.get("course_code") or "").strip().upper() == code),
            None,
        )
        if entry is None:
            for group in catalogue.get("elective_catalogues", []):
                option = next(
                    (row for row in group.get("options", [])
                     if str(row.get("course_code") or "").strip().upper() == code),
                    None,
                )
                if option is not None:
                    entry = {
                        **option,
                        "kind": "elective_option",
                        "semester": group.get("semester"),
                        "source_section": group.get("slot"),
                        "source_pdf_page": group.get("source_pdf_page"),
                        "source_url": group.get("source_url") or catalogue.get("source_url"),
                        "eligible_for_gpa": True,
                    }
                    break
        source_url = (entry.get("source_url") or catalogue.get("source_url")) if entry else catalogue.get("source_url")
        source_section = (entry.get("source_section") or entry.get("source_clause")) if entry else None
        cat_ruleset = catalogue.get("ruleset_id")
    else:
        entry = catalogue.get(code)
        source_url = entry.get("source_url") if entry else None
        source_section = (
            (entry.get("source_section") or entry.get("source_clause"))
            if entry else None
        )
        cat_ruleset = entry.get("ruleset_id") if entry else None

    if not entry:
        errors.append("course code not found in catalogue")
    else:
        # A University-wide elective list proves syllabus availability, not that
        # a college offered it or that this student registered it.
        if entry.get("kind") == "elective_option":
            if entry.get("institution_offering_verified") is not True:
                errors.append("institution-specific elective offering is not verified")
            if entry.get("student_registration_verified") is not True:
                errors.append("student elective registration is not verified")
        if record.get("credits") is not None and not _same_credit(
            record["credits"], entry.get("credits")
        ):
            errors.append("supplied credits do not match catalogue")
        if cat_ruleset != ruleset.get("id"):
            errors.append("course catalogue belongs to a different ruleset")
        if not source_url or not source_section:
            errors.append("course credit provenance is incomplete")
        eligibility = entry.get("eligible_for_gpa")
        if eligibility is False:
            errors.append("course is excluded from GPA/CGPA by the programme curriculum")
        elif eligibility is None:
            warnings.append("course is an elective slot or has no confirmed GPA eligibility")
        elif eligibility is not True:
            errors.append("course GPA eligibility metadata must be an explicit boolean")

        supplied_semester = record.get("semester")
        catalogue_semester = entry.get("semester")
        eligible = entry.get("eligible_semesters")
        if catalogue_semester is None and not eligible:
            errors.append("catalogue semester metadata is incomplete")
        if supplied_semester is None:
            if catalogue_semester is not None or eligible:
                errors.append("semester is required to verify the course against the selected curriculum")
        if catalogue_semester is not None:
            expected = _valid_semester(catalogue_semester)
            if expected is None:
                errors.append("catalogue contains an invalid semester value")
            elif supplied_semester is not None and expected != supplied_semester:
                errors.append("semester does not match the selected curriculum")

        if eligible:
            allowed = [_valid_semester(value) for value in eligible]
            if None in allowed:
                errors.append("catalogue contains an invalid eligible semester")
            elif supplied_semester is not None and supplied_semester not in allowed:
                errors.append("course is not listed for the supplied semester")

        if catalogue.get("enabled_for_calculation") is False:
            warnings.append("catalogue is extracted but not approved for official calculations")

    grade = str(record.get("grade", "")).strip().upper()
    if grade not in (ruleset.get("grade_points") or {}):
        errors.append("grade is not defined by the selected ruleset")
    if not ruleset.get("enabled"):
        errors.append("selected ruleset is disabled pending official verification")

    return VerificationResult(not errors, tuple(errors), tuple(warnings))
