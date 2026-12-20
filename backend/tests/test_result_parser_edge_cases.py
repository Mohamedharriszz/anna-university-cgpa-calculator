from app.services.result_parser import _course_code_candidate, parse_result_text


def test_short_ambiguous_course_code_does_not_raise_index_error():
    # Six-character ambiguous tokens are valid input to the fallback matcher.
    # Optional correction positions must be bounds-checked before indexing.
    assert _course_code_candidate("AB12C3") == (None, None, [])


def test_result_parser_handles_short_ambiguous_line():
    result = parse_result_text("SEMESTER I\nAB12C3")
    assert result["candidate_count"] == 0
    assert result["course_candidates"] == []


def test_long_ambiguous_course_code_still_returns_review_suggestions():
    value, status, suggestions = _course_code_candidate("AB12C3D4")
    assert value == "AB12C3D4"
    assert status == "ambiguous_ocr_characters"
    assert isinstance(suggestions, list)
