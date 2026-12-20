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
        grade = grade_raw if grade_raw in GRADE_TOKENS else None
        hint = ("OCR read 0; verify whether the printed grade is O (Outstanding) or the digit 0. Do not auto-correct." if grade_raw == "0" else ("Grade token was not recognised; compare with the original marksheet." if grade_raw and grade is None else None))
        candidates.append({
            "course_code_candidate": code,
            "course_code_status": code_status,
            "possible_course_code_corrections": suggestions,
            "grade_candidate": grade,
            "grade_raw_candidate": grade_raw or None,
            "grade_review_hint": hint,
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
                "grade_raw_candidate": grade,
                "result_candidate": result,
                "credit_hint_unverified": credit_hint,
                "semester_candidate": current_semester,
                "source_line": line,
                "source_line_number": line_number,
                "requires_manual_review": True,
            })
    # Preserve repeated rows: duplicate course codes can be legitimate separate
    # entries/attempts in an official result table. Never collapse table rows.
    return {
        "course_candidates": candidates,
        "candidate_count": len(candidates),
        "review_required": True,
        "warning": "These are parsing candidates only. Verify every course, grade, result and semester against the original result. OCR credit hints are never trusted or used for calculation."
    }
