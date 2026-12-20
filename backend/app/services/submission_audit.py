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


def _normalise_token(value: Any) -> str | None:
    if value is None:
        return None
    token = " ".join(str(value).upper().split())
    return token or None


def audit_submission(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """Separate exact same-source row collisions from likely repeat attempts.

    This is a review hint only: a matching row is never silently removed and
    different exam files are never treated as proof of duplicate uploads.
    """
    code_occurrences: dict[str, list[dict[str, Any]]] = defaultdict(list)
    detected_semesters: set[int] = set()
    unresolved_semester_count = 0
    missing_course_code_count = 0

    for candidate in candidates:
        semester = _normalise_semester(candidate.get("semester", candidate.get("semester_candidate")))
        code = _normalise_token(candidate.get("course_code", candidate.get("course_code_candidate")))
        if code:
            code_occurrences[code].append({
                "semester": semester,
                "filename": _normalise_token(candidate.get("filename")),
                "grade": _normalise_token(candidate.get("grade", candidate.get("grade_candidate"))),
                "result": _normalise_token(candidate.get("result", candidate.get("result_candidate"))),
                "source_line_number": candidate.get("source_line_number"),
            })
        else:
            missing_course_code_count += 1

        if semester is None:
            unresolved_semester_count += 1
        else:
            detected_semesters.add(semester)

    exact_duplicate_candidates = []
    repeat_attempt_candidates = []
    repeated_course_codes = []

    for code, occurrences in sorted(code_occurrences.items()):
        if len(occurrences) < 2:
            continue
        repeated_course_codes.append({
            "course_code": code,
            "occurrence_count": len(occurrences),
            "semesters": sorted({x["semester"] for x in occurrences if x["semester"] is not None}),
            "filenames": sorted({x["filename"] for x in occurrences if x["filename"]}),
        })

        # Exact row collisions are only identified within the same source file.
        # A row from another exam session is an attempt candidate, not a duplicate.
        by_source_and_outcome: dict[tuple, list[dict[str, Any]]] = defaultdict(list)
        for occurrence in occurrences:
            if occurrence["filename"] and occurrence["semester"] is not None and occurrence["grade"] and occurrence["result"]:
                key = (
                    occurrence["filename"],
                    occurrence["semester"],
                    occurrence["grade"],
                    occurrence["result"],
                )
                by_source_and_outcome[key].append(occurrence)

        for (filename, semester, grade, result), rows in by_source_and_outcome.items():
            if len(rows) > 1:
                exact_duplicate_candidates.append({
                    "course_code": code,
                    "filename": filename,
                    "semester": semester,
                    "grade": grade,
                    "result": result,
                    "occurrence_count": len(rows),
                    "source_line_numbers": [x["source_line_number"] for x in rows if x["source_line_number"] is not None],
                    "classification": "exact_same_source_row_collision",
                    "action": "Keep every row; compare the original page before removing any OCR duplicate.",
                })

        # Same course code across distinct exam files, or with different outcomes,
        # may represent arrear/repeat history. It must be preserved for chronology review.
        if len(occurrences) > 1 and not any(x["course_code"] == code for x in repeat_attempt_candidates):
            distinct_sources = {x["filename"] for x in occurrences if x["filename"]}
            distinct_outcomes = {(x["semester"], x["grade"], x["result"]) for x in occurrences}
            if len(distinct_sources) > 1 or len(distinct_outcomes) > 1:
                repeat_attempt_candidates.append({
                    "course_code": code,
                    "occurrence_count": len(occurrences),
                    "semesters": sorted({x["semester"] for x in occurrences if x["semester"] is not None}),
                    "filenames": sorted(distinct_sources),
                    "outcomes": [
                        {"semester": x["semester"], "grade": x["grade"], "result": x["result"], "filename": x["filename"]}
                        for x in occurrences
                    ],
                    "classification": "possible_repeat_or_cross_session_attempt",
                    "action": "Preserve all attempts and verify exam-session chronology against official marksheets.",
                })

    ordered_semesters = sorted(detected_semesters)
    missing_intermediate = (
        [semester for semester in range(ordered_semesters[0] + 1, ordered_semesters[-1]) if semester not in detected_semesters]
        if len(ordered_semesters) >= 2 else []
    )

    warnings = []
    if not candidates:
        warnings.append("No course candidates were extracted; check the source document and OCR output manually.")
    if exact_duplicate_candidates:
        warnings.append("Identical course rows occur more than once in the same source file; verify against the original image before removing anything.")
    if repeat_attempt_candidates:
        warnings.append("Repeated course codes across files or with different outcomes may be legitimate arrear/repeat attempts; preserve the full history.")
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
        "duplicate_course_codes": repeated_course_codes,
        "exact_duplicate_candidates": exact_duplicate_candidates,
        "repeat_attempt_candidates": repeat_attempt_candidates,
        "unresolved_semester_count": unresolved_semester_count,
        "missing_course_code_count": missing_course_code_count,
        "warnings": warnings,
        "review_required": True,
        "scope_note": "These are conservative review hints, not automatic duplicate removal or academic attempt resolution. All source rows are retained.",
    }
