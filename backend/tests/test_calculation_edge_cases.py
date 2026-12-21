"""Edge-case tests for deterministic GPA/CGPA calculations.

These tests use isolated fixtures and do not enable production regulations.
"""
from decimal import Decimal

import pytest

from app.services.calculator import CalculationError, calculate_cgpa, calculate_gpa
from app.services.special_cases import validate_academic_case


RULES = {
    "id": "EDGE_CASE_TEST_ONLY",
    "enabled": True,
    "grade_points": {"O": "10", "A": "8", "B": "6.5", "U": "0"},
    "calculation_policy": {"excluded_grades": ["U"]},
}


@pytest.mark.parametrize("courses", [[], iter(())])
def test_empty_course_collection_is_rejected(courses):
    with pytest.raises(CalculationError, match="No eligible credits"):
        calculate_gpa(courses, RULES)


def test_empty_semesters_are_rejected():
    with pytest.raises(CalculationError, match="No eligible credits"):
        calculate_cgpa([], RULES)


def test_only_excluded_grades_are_rejected():
    with pytest.raises(CalculationError, match="No eligible credits"):
        calculate_gpa([{"grade": "U", "credits": 4}], RULES)


@pytest.mark.parametrize("credits", [0, -1, "-0.5", "NaN", "Infinity", "-Infinity", None, True])
def test_invalid_credit_values_are_rejected(credits):
    with pytest.raises(CalculationError):
        calculate_gpa([{"grade": "O", "credits": credits}], RULES)


def test_fractional_credit_values_are_supported():
    result = calculate_gpa(
        [{"grade": "O", "credits": "1.5"}, {"grade": "A", "credits": "0.5"}],
        RULES,
    )
    assert result == Decimal("9.50")


def test_grade_matching_is_case_and_whitespace_normalized():
    assert calculate_gpa([{"grade": " o ", "credits": 3}], RULES) == Decimal("10.00")


def test_rounding_uses_half_up_to_two_decimal_places():
    rules = {
        "id": "ROUNDING_TEST_ONLY",
        "enabled": True,
        "grade_points": {"HIGH": "10", "LOW": "8.25"},
        "calculation_policy": {"excluded_grades": []},
    }
    assert calculate_gpa(
        [{"grade": "HIGH", "credits": 1}, {"grade": "LOW", "credits": 1}],
        rules,
    ) == Decimal("9.13")


def test_special_case_names_are_normalized_but_not_implicitly_accepted():
    assert validate_academic_case(" REGULAR ").accepted
    result = validate_academic_case(" ARREAR_REPEAT ")
    assert not result.accepted
    assert result.code == "arrear_repeat"


def test_unknown_special_case_remains_blocked():
    result = validate_academic_case("grade_improvement")
    assert not result.accepted
    assert result.code == "unknown"



def test_calculator_rejects_grade_points_above_anna_university_ten_point_scale():
    rules = {
        "id": "INVALID_SCALE_TEST",
        "enabled": True,
        "grade_points": {"O": "10.01"},
        "calculation_policy": {"excluded_grades": []},
    }
    with pytest.raises(CalculationError, match="cannot exceed the Anna University 10-point scale"):
        calculate_gpa([{"grade": "O", "credits": 3}], rules)
