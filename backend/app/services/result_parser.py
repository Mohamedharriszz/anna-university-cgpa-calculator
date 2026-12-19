import re
COURSE_CODE_RE = re.compile(r"\b(?:[A-Z]{2}\d{2}[A-Z]\d{2}|[A-Z]{2,4}\d{3,5}[A-Z]?)\b", re.IGNORECASE)
GRADE_TOKENS = {"O", "A+", "A", "B+", "B", "C+", "C", "S", "U", "RA", "SA", "WD", "W", "WC"}
SEMESTER_RE = re.compile(r"\bSEMESTER\s*[-:]?\s*(VIII|VII|VI|IV|V|III|II|I|[1-8])\b", re.IGNORECASE)
ROMAN_TO_INT = {"I":1,"II":2,"III":3,"IV":4,"V":5,"VI":6,"VII":7,"VIII":8}
def parse_result_text(raw_text: str) -> dict:
    candidates = []
    current_semester = None
    lines = [line.strip() for line in (raw_text or "").splitlines() if line.strip()]
    for line_number, line in enumerate(lines, start=1):
        sem = SEMESTER_RE.search(line)
        if sem:
            token = sem.group(1).upper()
            current_semester = int(token) if token.isdigit() else ROMAN_TO_INT[token]
        code = COURSE_CODE_RE.search(line)
        if not code:
            continue
        parts = line.split()
        grade = None
        credit_hint = None
        if parts and re.fullmatch(r"\d+(?:\.\d+)?", parts[-1]):
            credit_hint = parts[-1]
            if len(parts) > 1 and parts[-2].upper() in GRADE_TOKENS:
                grade = parts[-2].upper()
        elif parts and parts[-1].upper() in GRADE_TOKENS:
            grade = parts[-1].upper()
        candidates.append({
            "course_code_candidate": code.group(0).upper(),
            "grade_candidate": grade,
            "credit_hint_unverified": credit_hint,
            "semester_candidate": current_semester,
            "source_line": line,
            "source_line_number": line_number,
            "requires_manual_review": True,
        })
    return {
        "course_candidates": candidates,
        "candidate_count": len(candidates),
        "review_required": True,
        "warning": "These are parsing candidates only. Verify every course, grade and semester against the original result. Credit hints are not trusted and are never used for calculation."
    }
