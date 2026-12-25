from app.services.result_parser import parse_result_text


def test_parses_anna_university_pipe_table_with_semester_grade_and_result():
    text = """Result for April / May Examination, 2026
Semester | Subject Code | Grade | Result
06 | CCS353 | B+ | PASS
06 | CCS354 | A | PASS
06 | CCS366 | A | PASS
06 | CCS372 | A | PASS
06 | CS3691 | A | PASS
06 | MX3089 | O | PASS
06 | SBB015 | O | PASS
"""
    parsed = parse_result_text(text)
    assert parsed["candidate_count"] == 7
    assert [row["course_code_candidate"] for row in parsed["course_candidates"]] == [
        "CCS353", "CCS354", "CCS366", "CCS372", "CS3691", "MX3089", "SBB015"
    ]
    assert all(row["semester_candidate"] == 6 for row in parsed["course_candidates"])
    assert [row["grade_candidate"] for row in parsed["course_candidates"]] == [
        "B+", "A", "A", "A", "A", "O", "O"
    ]
    assert all(row["result_candidate"] == "PASS" for row in parsed["course_candidates"])


def test_parses_tab_delimited_ocr_rows_with_zero_padded_semesters():
    text = """Result for Nov. / Dec. Examination, 2025
Semester\tSubject Code\tGrade\tResult
05\tAD3501\tA\tPASS
05\tAD3511\tO\tPASS
05\tAD3512\tO\tPASS
04\tAD3491\tA\tPASS
04\tGE3451\tA+\tPASS
"""
    parsed = parse_result_text(text)
    rows = parsed["course_candidates"]
    assert len(rows) == 5
    assert [(row["course_code_candidate"], row["semester_candidate"], row["grade_candidate"], row["result_candidate"]) for row in rows] == [
        ("AD3501", 5, "A", "PASS"),
        ("AD3511", 5, "O", "PASS"),
        ("AD3512", 5, "O", "PASS"),
        ("AD3491", 4, "A", "PASS"),
        ("GE3451", 4, "A+", "PASS"),
    ]


def test_does_not_invent_missing_grade_or_semester():
    parsed = parse_result_text("Semester | Subject Code | Grade | Result\n06 | CCS353 | [unclear] | PASS")
    row = parsed["course_candidates"][0]
    assert row["semester_candidate"] == 6
    assert row["grade_candidate"] is None
    assert row["result_candidate"] == "PASS"


def test_normalizes_ocr_zero_to_outstanding_and_preserves_raw_value():
    parsed = parse_result_text("Semester | Subject Code | Grade | Result\\n06 | MX3689 | 0 | PASS")
    row = parsed["course_candidates"][0]
    assert row["grade_candidate"] == "O"
    assert row["grade_raw_candidate"] == "0"
    assert "normalized to O (Outstanding)" in row["grade_review_hint"]


def test_preserves_outstanding_u_grade_and_ra_result_tokens():
    parsed = parse_result_text(
        "Semester | Subject Code | Grade | Result\n"
        "05 | CCS333 | O | PASS\n"
        "05 | CCS334 | U | RA"
    )
    rows = parsed["course_candidates"]
    assert [(row["grade_candidate"], row["result_candidate"]) for row in rows] == [
        ("O", "PASS"),
        ("U", "RA"),
    ]


def test_preserves_grades_and_results_in_stacked_vertical_ocr_table():
    text = """Result for Nov. / Dec. Examination, 2023
Semester
Subject Code
Grade
Result
01
BS3171
O
PASS
01
CY3151
A
PASS
01
GE3151
B+
PASS
01
GE3152
A
PASS
01
GE3171
A
PASS
01
GE3172
A+
PASS
01
HS3152
B+
PASS
01
MA3151
B+
PASS
01
PH3151
B+
PASS
Legends
"""
    parsed = parse_result_text(text)
    rows = parsed["course_candidates"]
    assert len(rows) == 9
    assert [row["course_code_candidate"] for row in rows] == [
        "BS3171", "CY3151", "GE3151", "GE3152", "GE3171",
        "GE3172", "HS3152", "MA3151", "PH3151",
    ]
    assert [row["grade_candidate"] for row in rows] == [
        "O", "A", "B+", "A", "A", "A+", "B+", "B+", "B+",
    ]
    assert all(row["result_candidate"] == "PASS" for row in rows)
    assert all(row["semester_candidate"] == 1 for row in rows)


def test_parses_whitespace_collapsed_rows_and_preserves_semester_six():
    text = """Result for April / May Examination, 2026
Semester Subject Code Grade Result
06 CCS353 B+ PASS
06 CCS354 A PASS
06 CCS366 A PASS
06 CCS372 A PASS
06 CS3691 A PASS
06 MX3089 O PASS
06 SBB015 O PASS
"""
    rows = parse_result_text(text)["course_candidates"]
    assert len(rows) == 7
    assert [(row["course_code_candidate"], row["semester_candidate"], row["grade_candidate"], row["result_candidate"]) for row in rows] == [
        ("CCS353", 6, "B+", "PASS"),
        ("CCS354", 6, "A", "PASS"),
        ("CCS366", 6, "A", "PASS"),
        ("CCS372", 6, "A", "PASS"),
        ("CS3691", 6, "A", "PASS"),
        ("MX3089", 6, "O", "PASS"),
        ("SBB015", 6, "O", "PASS"),
    ]


def test_flags_exact_duplicate_rows_without_removing_either_candidate():
    text = """Semester | Subject Code | Grade | Result
05 | CCS335 | B+ | PASS
05 | CCS335 | B+ | PASS
"""
    rows = parse_result_text(text)["course_candidates"]
    assert len(rows) == 2
    assert all(row["possible_duplicate_in_source"] is True for row in rows)
    assert all(row["duplicate_occurrence_count"] == 2 for row in rows)
    assert rows[0]["duplicate_source_line_numbers"] == [2, 3]


def test_does_not_flag_different_semesters_or_grades_as_exact_duplicates():
    text = """Semester | Subject Code | Grade | Result
05 | CCS335 | U | RA
05 | CCS335 | B+ | PASS
04 | CCS335 | B+ | PASS
"""
    rows = parse_result_text(text)["course_candidates"]
    assert len(rows) == 3
    assert all(row.get("possible_duplicate_in_source") is not True for row in rows)


def test_duplicate_detection_is_scoped_to_each_source_parse():
    text = """Semester | Subject Code | Grade | Result
05 | CCS335 | B+ | PASS
"""
    first = parse_result_text(text)["course_candidates"][0]
    second = parse_result_text(text)["course_candidates"][0]
    assert first.get("possible_duplicate_in_source") is not True
    assert second.get("possible_duplicate_in_source") is not True


def test_preserves_unrecognised_single_letter_grades_g_and_h_for_manual_review():
    text = """Semester | Subject Code | Grade | Result
06 | CCS353 | G | PASS
06 | CCS354 | H | PASS
"""
    rows = parse_result_text(text)["course_candidates"]
    assert [row["grade_candidate"] for row in rows] == ["G", "H"]
    assert all("manual review only" in row["grade_review_hint"] for row in rows)
    assert all(row["requires_manual_review"] is True for row in rows)


def test_vertical_table_preserves_unrecognised_single_letter_grade_for_manual_review():
    text = """Semester
Subject Code
Grade
Result
06
CCS353
H
PASS
"""
    row = parse_result_text(text)["course_candidates"][0]
    assert row["grade_candidate"] == "H"
    assert "manual review only" in row["grade_review_hint"]


def test_ocr_grade_zero_is_normalized_to_outstanding_and_raw_value_is_preserved():
    from app.services.result_parser import parse_result_text

    parsed = parse_result_text("6 | MX3089 | 0 | PASS")
    row = parsed["course_candidates"][0]
    assert row["grade_candidate"] == "O"
    assert row["grade_raw_candidate"] == "0"
    assert "normalized to O (Outstanding)" in row["grade_review_hint"]


def test_whitespace_row_grade_zero_is_normalized_to_outstanding():
    from app.services.result_parser import parse_result_text

    parsed = parse_result_text("6 MX3089 0 PASS")
    row = parsed["course_candidates"][0]
    assert row["grade_candidate"] == "O"
    assert row["grade_raw_candidate"] == "0"


def test_zero_to_o_has_structured_audit_record_and_remains_review_gated():
    parsed = parse_result_text("6 | MX3089 | 0 | PASS")
    row = parsed["course_candidates"][0]
    assert row["grade_raw_candidate"] == "0"
    assert row["grade_candidate"] == "O"
    assert row["grade_normalization_audit"] == {
        "field": "grade",
        "raw_value": "0",
        "normalized_value": "O",
        "rule": "ocr_numeric_zero_to_outstanding",
        "reason": "A numeric zero in the grade field is treated as a likely OCR misread of O (Outstanding).",
        "status": "pending_visual_verification",
        "requires_manual_review": True,
    }
    assert row["requires_manual_review"] is True


def test_unmodified_grade_has_no_normalization_audit_record():
    parsed = parse_result_text("6 | MX3089 | O | PASS")
    row = parsed["course_candidates"][0]
    assert row["grade_raw_candidate"] == "O"
    assert row["grade_candidate"] == "O"
    assert row["grade_normalization_audit"] is None
