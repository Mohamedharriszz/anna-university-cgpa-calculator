from app.services.submission_audit import audit_submission


def test_submission_audit_detects_duplicate_course_codes_after_normalization():
    result = audit_submission([
        {"course_code": "ma3151", "semester": 1, "filename": "sem1.pdf"},
        {"course_code": " MA 3151 ", "semester": 2, "filename": "sem2.pdf"},
    ])
    assert result["status"] == "needs_attention"
    assert result["duplicate_course_codes"] == [{
        "course_code": "MA3151",
        "occurrence_count": 2,
        "semesters": [1, 2],
        "filenames": ["SEM1.PDF", "SEM2.PDF"],
    }]
    assert len(result["repeat_attempt_candidates"]) == 1
    assert any("Repeated course codes" in warning for warning in result["warnings"])


def test_submission_audit_reports_only_intermediate_semester_gaps():
    result = audit_submission([
        {"course_code": "MA3151", "semester": 1},
        {"course_code": "CS3591", "semester": 3},
        {"course_code": "AD3391", "semester": 4},
    ])
    assert result["detected_semesters"] == [1, 3, 4]
    assert result["missing_intermediate_semesters"] == [2]
    assert any("gaps" in warning for warning in result["warnings"])


def test_submission_audit_flags_unresolved_semesters_and_missing_course_codes():
    result = audit_submission([
        {"course_code": "MA3151", "semester": 1},
        {"course_code": None, "semester": None},
        {"course_code": "CS3591", "semester": 1.0},
        {"course_code": "AD3391", "semester": True},
    ])
    assert result["unresolved_semester_count"] == 3
    assert result["missing_course_code_count"] == 1
    assert result["detected_semesters"] == [1]
    assert result["status"] == "needs_attention"


def test_submission_audit_does_not_claim_completeness_for_clean_single_semester():
    result = audit_submission([
        {"course_code": "MA3151", "semester": 1},
        {"course_code": "PH3151", "semester": 1},
    ])
    assert result["status"] == "review_required"
    assert result["missing_intermediate_semesters"] == []
    assert result["duplicate_course_codes"] == []
    assert result["review_required"] is True
    assert "not automatic duplicate removal" in result["scope_note"]


def test_submission_audit_handles_empty_candidate_list():
    result = audit_submission([])
    assert result["candidate_count"] == 0
    assert result["status"] == "needs_attention"
    assert result["detected_semesters"] == []
    assert any("No course candidates" in warning for warning in result["warnings"])


def test_submission_audit_accepts_parser_candidate_field_names():
    result = audit_submission([
        {"course_code_candidate": "MA3151", "semester_candidate": 1, "filename": "sem1.pdf"},
        {"course_code_candidate": "CS3591", "semester_candidate": 3, "filename": "sem3.pdf"},
    ])
    assert result["missing_course_code_count"] == 0
    assert result["unresolved_semester_count"] == 0
    assert result["detected_semesters"] == [1, 3]
    assert result["missing_intermediate_semesters"] == [2]
    assert result["duplicate_course_codes"] == []


def test_identical_rows_in_same_file_are_collision_candidates_not_deleted():
    result = audit_submission([
        {"course_code_candidate": "CCS335", "semester_candidate": 5, "grade_candidate": "A", "result_candidate": "PASS", "filename": "Nov-Dec-2025.pdf", "source_line_number": 8},
        {"course_code_candidate": "CCS335", "semester_candidate": 5, "grade_candidate": "A", "result_candidate": "PASS", "filename": "Nov-Dec-2025.pdf", "source_line_number": 9},
    ])
    assert result["candidate_count"] == 2
    assert len(result["exact_duplicate_candidates"]) == 1
    assert result["exact_duplicate_candidates"][0]["classification"] == "exact_same_source_row_collision"
    assert result["exact_duplicate_candidates"][0]["source_line_numbers"] == [8, 9]
    assert result["repeat_attempt_candidates"] == []


def test_same_course_in_different_exam_files_is_preserved_as_repeat_attempt_candidate():
    result = audit_submission([
        {"course_code_candidate": "AD3491", "semester_candidate": 4, "grade_candidate": "U", "result_candidate": "RA", "filename": "Apr-May-2025.pdf"},
        {"course_code_candidate": "AD3491", "semester_candidate": 4, "grade_candidate": "A", "result_candidate": "PASS", "filename": "Nov-Dec-2025.pdf"},
    ])
    assert result["candidate_count"] == 2
    assert result["exact_duplicate_candidates"] == []
    assert len(result["repeat_attempt_candidates"]) == 1
    assert result["repeat_attempt_candidates"][0]["classification"] == "possible_repeat_or_cross_session_attempt"
    assert len(result["repeat_attempt_candidates"][0]["outcomes"]) == 2


def test_same_course_code_in_different_semesters_is_not_an_exact_duplicate():
    result = audit_submission([
        {"course_code_candidate": "CCS335", "semester_candidate": 5, "grade_candidate": "A", "result_candidate": "PASS", "filename": "sem5.pdf"},
        {"course_code_candidate": "CCS335", "semester_candidate": 6, "grade_candidate": "A", "result_candidate": "PASS", "filename": "sem6.pdf"},
    ])
    assert result["exact_duplicate_candidates"] == []
    assert len(result["repeat_attempt_candidates"]) == 1
