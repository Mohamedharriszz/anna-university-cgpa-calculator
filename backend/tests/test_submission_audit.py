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
        "filenames": ["sem1.pdf", "sem2.pdf"],
    }]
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
    assert "does not prove" in result["scope_note"]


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
