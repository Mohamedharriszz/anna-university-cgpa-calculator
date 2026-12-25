import re

COURSE_CODE_RE = re.compile(r"\b(?:[A-Z]{2}\d{2}[A-Z]\d{2}|[A-Z]{2,4}\d{3,5}[A-Z]?)\b", re.IGNORECASE)
GRADE_TOKENS = {"O", "A+", "A", "B+", "B", "C+", "C", "S", "U", "RA", "SA", "WD", "W", "WC"}
RESULT_TOKENS = {"PASS", "FAIL", "ABSENT", "WITHHELD", "RA", "SA", "WH"}
AMBIGUOUS_CODE_RE = re.compile(r"\b[A-Z0-9]{6,10}\b", re.IGNORECASE)
OCR_DIGIT_CONFUSIONS = {"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "S": "5", "B": "8"}
SEMESTER_RE = re.compile(r"\b(?:SEMESTER|SEM)\s*[-:]?\s*(VIII|VII|VI|IV|V|III|II|I|[1-8])\b", re.IGNORECASE)
ROMAN_TO_INT = {"I":1,"II":2,"III":3,"IV":4,"V":5,"VI":6,"VII":7,"VIII":8}


def _semester_value(value: str | None):
    if not value:
        return None
    token = value.strip().upper()
    if token.isdigit() and 1 <= int(token) <= 8:
        return int(token)
    return ROMAN_TO_INT.get(token)


def _grade_candidate(raw_value: str | None):
    """Normalize OCR digit zero to Anna University letter grade O, preserving raw OCR."""
    raw = (raw_value or "").strip().upper()
    if raw == "0":
        return "O", "0", "OCR grade 0 automatically normalized to O (Outstanding). Original OCR value 0 is preserved for audit; verify against the marksheet."
    grade = raw if raw in GRADE_TOKENS else (raw if re.fullmatch(r"[A-Z]", raw) else None)
    hint = ("Unrecognised grade token; preserved for manual review only. Confirm the official grade before using it."
            if raw and raw not in GRADE_TOKENS and grade is not None else
            ("Grade token was not recognised; compare with the original marksheet." if raw and grade is None else None))
    return grade, raw or None, hint



def _grade_normalization_audit(raw_value: str | None) -> dict | None:
    """Return explicit, review-gated provenance when OCR digit zero maps to O."""
    raw = (raw_value or "").strip().upper()
    if raw != "0":
        return None
    return {
        "field": "grade",
        "raw_value": "0",
        "normalized_value": "O",
        "rule": "ocr_numeric_zero_to_outstanding",
        "reason": "A numeric zero in the grade field is treated as a likely OCR misread of O (Outstanding).",
        "status": "pending_visual_verification",
        "requires_manual_review": True,
    }

def _course_code_candidate(line: str):
    match = COURSE_CODE_RE.search(line)
    if match:
        return match.group(0).upper(), "pattern_match", []
    for token_match in AMBIGUOUS_CODE_RE.finditer(line):
        raw = token_match.group(0).upper()
        suggestions = set()
        for position in (2, 3, 5, 6):
            if position >= len(raw):
                continue
            replacement = OCR_DIGIT_CONFUSIONS.get(raw[position])
            if replacement:
                corrected = raw[:position] + replacement + raw[position + 1:]
                if COURSE_CODE_RE.fullmatch(corrected):
                    suggestions.add(corrected)
        if suggestions:
            return raw, "ambiguous_ocr_characters", sorted(suggestions)
    return None, None, []


def _row_candidate(semester_raw: str, code_raw: str, grade_raw: str, result_raw: str, line: str):
    semester = _semester_value(semester_raw)
    code, status, suggestions = _course_code_candidate(code_raw)
    if semester is None or not code:
        return None
    grade, grade_raw, hint = _grade_candidate(grade_raw)
    result_token = result_raw.strip().upper()
    result = result_token if result_token in RESULT_TOKENS else None
    return {
        "course_code_candidate": code,
        "course_code_status": status,
        "possible_course_code_corrections": suggestions,
        "grade_candidate": grade,
        "grade_raw_candidate": grade_raw or None,
        "grade_review_hint": hint,
        "grade_normalization_audit": _grade_normalization_audit(grade_raw),
        "result_candidate": result,
        "credit_hint_unverified": None,
        "semester_candidate": semester,
        "source_line": line.strip(),
        "requires_manual_review": True,
    }


def _table_row(line: str):
    """Parse pipe-delimited or tab-delimited Anna University result rows."""
    if "|" in line:
        parts = [part.strip() for part in line.strip().strip("|").split("|")]
    elif "\t" in line:
        parts = [part.strip() for part in line.split("\t") if part.strip()]
    else:
        return None
    if len(parts) < 4:
        return None
    return _row_candidate(parts[0], parts[1], parts[2], parts[3], line)


def _vertical_table_candidates(lines: list[str], start: int) -> tuple[list[dict], int]:
    """Read OCR tables where each column value is emitted on its own line."""
    candidates = []
    index = start
    pending_semester = None
    while index < len(lines):
        line = lines[index].strip()
        upper = line.upper().strip(":")
        if upper.startswith(("LEGENDS", "DISCLAIMER", "CONTENT OWNED", "DESIGNED AND DEVELOPED")):
            break
        if upper in {"SEMESTER", "SUBJECT CODE", "GRADE", "RESULT"}:
            index += 1
            continue
        if upper in {"I", "II", "III", "IV", "V", "VI", "VII", "VIII"} or re.fullmatch(r"0?[1-8]", upper):
            pending_semester = _semester_value(upper)
            index += 1
            continue
        code, code_status, suggestions = _course_code_candidate(line)
        if not code or pending_semester is None:
            index += 1
            continue
        source_line = line
        source_line_number = index + 1
        index += 1
        grade_raw = lines[index].strip().upper() if index < len(lines) else ""
        if grade_raw in RESULT_TOKENS:
            result = grade_raw
            grade_raw = ""
        else:
            index += 1
            result = lines[index].strip().upper() if index < len(lines) and lines[index].strip().upper() in RESULT_TOKENS else None
        grade, grade_raw, hint = _grade_candidate(grade_raw)
        candidates.append({
            "course_code_candidate": code,
            "course_code_status": code_status,
            "possible_course_code_corrections": suggestions,
            "grade_candidate": grade,
            "grade_raw_candidate": grade_raw or None,
            "grade_review_hint": hint,
            "grade_normalization_audit": _grade_normalization_audit(grade_raw),
            "result_candidate": result,
            "credit_hint_unverified": None,
            "semester_candidate": pending_semester,
            "source_line": source_line,
            "source_line_number": source_line_number,
            "requires_manual_review": True,
        })
        if result is not None:
            index += 1
    return candidates, index


def _annotate_possible_duplicates(candidates: list[dict]) -> None:
    """Flag exact repeated result rows within this one source document.

    Rows remain separate. Different grades, results, or semesters are distinct
    attempts and are never grouped together.
    """
    groups = {}
    for index, row in enumerate(candidates):
        key = (
            row.get("course_code_candidate"),
            row.get("semester_candidate"),
            row.get("grade_candidate"),
            row.get("result_candidate"),
        )
        if all(value is not None for value in key):
            groups.setdefault(key, []).append(index)

    for indexes in groups.values():
        if len(indexes) < 2:
            continue
        line_numbers = [candidates[index].get("source_line_number") for index in indexes]
        for index in indexes:
            candidates[index]["possible_duplicate_in_source"] = True
            candidates[index]["duplicate_occurrence_count"] = len(indexes)
            candidates[index]["duplicate_source_line_numbers"] = line_numbers


def parse_result_text(raw_text: str) -> dict:
    candidates = []
    current_semester = None
    lines = [line.strip() for line in (raw_text or "").splitlines() if line.strip()]
    vertical_header = False
    for i, line in enumerate(lines):
        if line.upper() == "SEMESTER" and i + 3 < len(lines):
            header = [x.upper().strip(":") for x in lines[i:i+4]]
            if header == ["SEMESTER", "SUBJECT CODE", "GRADE", "RESULT"]:
                vertical_header = True
                break
    if vertical_header:
        start = next(i for i, line in enumerate(lines) if line.upper() == "SEMESTER") + 4
        vertical_rows, _ = _vertical_table_candidates(lines, start)
        candidates.extend(vertical_rows)
    else:
        for line_number, line in enumerate(lines, start=1):
            sem = SEMESTER_RE.search(line)
            if sem:
                current_semester = _semester_value(sem.group(1))
            row = _table_row(line)
            if row:
                row["source_line_number"] = line_number
                candidates.append(row)
                continue
            # Some OCR providers collapse a four-column table into whitespace-separated rows.
            # Only accept this shape when the first token is a valid semester and the
            # next tokens match course-code / grade / result columns.
            parts = line.split()
            if len(parts) >= 4 and _semester_value(parts[0]) is not None:
                whitespace_row = _row_candidate(parts[0], parts[1], parts[2], parts[3], line)
                if whitespace_row and whitespace_row["grade_candidate"] is not None and whitespace_row["result_candidate"] is not None:
                    whitespace_row["source_line_number"] = line_number
                    candidates.append(whitespace_row)
                    continue
            code_value, code_status, code_suggestions = _course_code_candidate(line)
            if not code_value:
                continue
            parts = line.split()
            grade = None
            grade_raw = None
            result = None
            for token in reversed(parts):
                upper = token.strip("|,;:").upper()
                if result is None and upper in RESULT_TOKENS:
                    result = upper
                elif grade is None and (upper in GRADE_TOKENS or upper == "0"):
                    grade, grade_raw, _ = _grade_candidate(upper)
            _, grade_raw, grade_hint = _grade_candidate(grade_raw)
            candidates.append({
                "course_code_candidate": code_value,
                "course_code_status": code_status,
                "possible_course_code_corrections": code_suggestions,
                "grade_candidate": grade,
                "grade_raw_candidate": grade_raw,
                "grade_review_hint": grade_hint,
                "grade_normalization_audit": _grade_normalization_audit(grade_raw),
                "result_candidate": result,
                "credit_hint_unverified": None,
                "semester_candidate": current_semester,
                "source_line": line,
                "source_line_number": line_number,
                "requires_manual_review": True,
            })
    # One parser invocation represents one uploaded source; never merge attempts across files.
    _annotate_possible_duplicates(candidates)
    return {
        "course_candidates": candidates,
        "candidate_count": len(candidates),
        "review_required": True,
        "warning": "These are parsing candidates only. Verify every course, grade, result and semester against the original result. OCR credit hints are never trusted or used for calculation."
    }
