import re

COURSE_CODE_RE = re.compile(r"\b(?:[A-Z]{2}\d{2}[A-Z]\d{2}|[A-Z]{2,4}\d{3,5}[A-Z]?)\b", re.IGNORECASE)
GRADE_TOKENS = {"O", "A+", "A", "B+", "B", "C+", "C", "S", "U", "RA", "SA", "WD", "W", "WC"}
RESULT_TOKENS = {"PASS", "FAIL", "ABSENT", "WITHHELD", "RA", "SA", "WH"}
AMBIGUOUS_CODE_RE = re.compile(r"\b[A-Z0-9]{6,10}\b", re.IGNORECASE)
OCR_DIGIT_CONFUSIONS = {"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "S": "5", "B": "8"}
SEMESTER_RE = re.compile(r"\b(?:SEMESTER|SEM)\s*[-:]?\s*(VIII|VII|VI|IV|V|III|II|I|[1-8])\b", re.IGNORECASE)
ROMAN_TO_INT = {"I":1,"II":2,"III":3,"IV":4,"V":5,"VI":6,"VII":7,"VIII":8}
TABLE_HEADER_RE = re.compile(r"SEMESTER.*SUBJECT\s*CODE.*GRADE", re.IGNORECASE)


def _semester_value(value: str | None):
    if not value:
        return None
    token = value.strip().upper()
    if token.isdigit() and 1 <= int(token) <= 8:
        return int(token)
    return ROMAN_TO_INT.get(token)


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


def _table_row(line: str):
    """Parse pipe-delimited Anna University result rows without guessing fields."""
    parts = [part.strip() for part in line.strip().strip("|").split("|")]
    if len(parts) < 3:
        return None
    semester = _semester_value(parts[0])
    code, status, suggestions = _course_code_candidate(parts[1])
    if semester is None or not code:
        return None
    grade_raw = parts[2].upper() if len(parts) > 2 else ""
    grade = grade_raw if grade_raw in GRADE_TOKENS else None
    grade_review_hint = ("OCR read 0; verify whether the printed grade is O (Outstanding) or the digit 0. Do not auto-correct." if grade_raw == "0" else ("Grade token was not recognised; compare with the original marksheet." if grade_raw and grade is None else None))
    result = parts[3].upper() if len(parts) > 3 and parts[3].upper() in RESULT_TOKENS else None
    return {
        "course_code_candidate": code,
        "course_code_status": status,
        "possible_course_code_corrections": suggestions,
        "grade_candidate": grade,
        "grade_raw_candidate": grade_raw or None,
        "grade_review_hint": grade_review_hint,
        "result_candidate": result,
        "credit_hint_unverified": None,
        "semester_candidate": semester,
        "source_line": line.strip(),
    }


def parse_result_text(raw_text: str) -> dict:
    candidates = []
    current_semester = None
    lines = [line.strip() for line in (raw_text or "").splitlines() if line.strip()]
    table_mode = False
    for line_number, line in enumerate(lines, start=1):
        if TABLE_HEADER_RE.search(line):
            table_mode = True
            continue
        sem = SEMESTER_RE.search(line)
        if sem:
            current_semester = _semester_value(sem.group(1))
        row = _table_row(line) if "|" in line else None
        if row:
            row["source_line_number"] = line_number
            row["requires_manual_review"] = True
            candidates.append(row)
            continue
        code_value, code_status, code_suggestions = _course_code_candidate(line)
        if not code_value:
            continue
        parts = line.split()
        grade = None
        credit_hint = None
        result = None
        for token in reversed(parts):
            upper = token.strip("|,;:").upper()
            if result is None and upper in RESULT_TOKENS:
                result = upper
            elif grade is None and upper in GRADE_TOKENS:
                grade = upper
        if parts and re.fullmatch(r"\d+(?:\.\d+)?", parts[-1]):
            credit_hint = parts[-1]
        candidates.append({
            "course_code_candidate": code_value,
            "course_code_status": code_status,
            "possible_course_code_corrections": code_suggestions,
            "grade_candidate": grade,
            "result_candidate": result,
            "credit_hint_unverified": credit_hint,
            "semester_candidate": current_semester,
            "source_line": line,
            "source_line_number": line_number,
            "requires_manual_review": True,
        })
    # De-duplicate only exact source repeats; never collapse distinct attempts.
    unique = []
    seen = set()
    for item in candidates:
        key = (item["course_code_candidate"], item.get("semester_candidate"), item.get("grade_candidate"), item.get("source_line"))
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return {
        "course_candidates": unique,
        "candidate_count": len(unique),
        "review_required": True,
        "warning": "These are parsing candidates only. Verify every course, grade, result and semester against the original result. OCR credit hints are never trusted or used for calculation."
    }
