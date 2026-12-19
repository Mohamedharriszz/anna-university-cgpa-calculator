from collections import defaultdict
from typing import Any


def _normalise_semester(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if 1 <= value <= 8 else None
    if isinstance(value, str) and value.strip().isdigit():
        semester = int(value.strip())
        return semester if 1 <= semester <= 8 else None
    return None


def audit_submission(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """Detect obvious upload-set issues without claiming transcript completeness."""
    code_occurrences: dict[str, list[dict[str, Any]]] = defaultdict(list)
    detected_semesters: set[int] = set()
    unresolved_semester_count = 0
    missing_course_code_count = 0

    for candidate in candidates:
        raw_semester = candidate.get("semester")
        if raw_semester is None:
            raw_semester = candidate.get("semester_candidate")
        semester = _normalise_semester(raw_semester)

        raw_code = candidate.get("course_code")
        if raw_code is None:
            raw_code = candidate.get("course_code_candidate")
        code = "".join(str(raw_code).upper().split()) if raw_code is not None else ""
        if code:
            code_occurrences[code].append({
                "semester": semester,
                "filename": candidate.get("filename"),
            })
        else:
            missing_course_code_count += 1

        if semester is None:
            unresolved_semester_count += 1
        else:
            detected_semesters.add(semester)

    duplicates = []
    for code, occurrences in sorted(code_occurrences.items()):
        if len(occurrences) > 1:
            duplicates.append({
                "course_code": code,
                "occurrence_count": len(occurrences),
                "semesters": sorted({item["semester"] for item in occurrences if item["semester"] is not None}),
                "filenames": sorted({item["filename"] for item in occurrences if item["filename"]}),
            })

    ordered_semesters = sorted(detected_semesters)
    missing_intermediate = (
        [semester for semester in range(ordered_semesters[0] + 1, ordered_semesters[-1]) if semester not in detected_semesters]
        if len(ordered_semesters) >= 2
        else []
    )

    warnings = []
    if not candidates:
        warnings.append("No course candidates were extracted; check the source document and OCR output manually.")
    if duplicates:
        warnings.append("Repeated course codes were found; check duplicate uploads and repeat-attempt history.")
    if missing_intermediate:
        warnings.append("There are gaps between the detected semester numbers in the uploaded files.")
    if unresolved_semester_count:
        warnings.append("Some course rows have a missing or unresolved semester; review them manually.")
    if missing_course_code_count:
        warnings.append("Some course rows have no course code and cannot be matched exactly to the catalogue.")

    return {
        "status": "needs_attention" if warnings else "review_required",
        "candidate_count": len(candidates),
        "detected_semesters": ordered_semesters,
        "missing_intermediate_semesters": missing_intermediate,
        "duplicate_course_codes": duplicates,
        "unresolved_semester_count": unresolved_semester_count,
        "missing_course_code_count": missing_course_code_count,
        "warnings": warnings,
        "review_required": True,
        "scope_note": "This audit detects obvious issues only. It does not prove that all required courses or semesters are present and is not academic or calculation approval.",
    }
