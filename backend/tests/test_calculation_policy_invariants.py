"""Calculation-policy invariants for Anna University affiliated UG rulesets.

These tests validate stored policy metadata and the deterministic calculator
without enabling any official regulation or catalogue.
"""
import json
from decimal import Decimal
from pathlib import Path

import pytest

from app.services.calculator import CalculationError, calculate_gpa, calculate_cgpa


REGISTRY_PATH = (
    Path(__file__).resolve().parents[1]
    / "app"
    / "regulations"
    / "registry.json"
)


def _rulesets():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return {
        item["id"]: item
        for item in registry["rulesets"]
        if item["id"] in {
            "AU_R2017_UG",
            "AU_R2021_UG",
            "AU_R2025_UG_AFFILIATED",
        }
    }


def test_supported_ruleset_policy_metadata_is_internally_consistent():
    rulesets = _rulesets()
    assert set(rulesets) == {
        "AU_R2017_UG",
        "AU_R2021_UG",
        "AU_R2025_UG_AFFILIATED",
    }

    for ruleset in rulesets.values():
        policy = ruleset["calculation_policy"]
        grade_points = ruleset["grade_points"]
        excluded = set(policy["excluded_grades"])
        zero_point = set(policy["zero_point_grades"])

        assert excluded.isdisjoint(zero_point)
        assert excluded <= set(grade_points)
        assert zero_point <= set(grade_points)
        assert all(Decimal(str(grade_points[g])) == 0 for g in zero_point)
        assert all(Decimal(str(value)).is_finite() for value in grade_points.values())
        assert policy["formula"] == "weighted_average_grade_points_by_credits"
        assert policy["rounding"] == "two_decimal_places"
        # Research-only policy must never be silently promoted by tests.
        assert ruleset["enabled"] is False
        assert ruleset["calculation_api_ready"] is False


@pytest.mark.parametrize(
    "ruleset_id,passing_grade,excluded_grade,zero_point_grade",
    [
        ("AU_R2017_UG", "O", "RA", "W"),
        ("AU_R2021_UG", "O", "U", "WD"),
        ("AU_R2025_UG_AFFILIATED", "S", None, "U"),
    ],
)
def test_grade_policy_exclusion_and_zero_point_semantics(
    ruleset_id, passing_grade, excluded_grade, zero_point_grade
):
    ruleset = dict(_rulesets()[ruleset_id])
    ruleset["enabled"] = True  # isolated test fixture; registry remains disabled

    grade_points = ruleset["grade_points"]
    passing_points = Decimal(str(grade_points[passing_grade]))

    # A zero-point registered course stays in the denominator.
    result = calculate_gpa(
        [
            {"grade": passing_grade, "credits": 2},
            {"grade": zero_point_grade, "credits": 2},
        ],
        ruleset,
    )
    assert result == (passing_points / 2).quantize(Decimal("0.01"))

    # Explicitly excluded grade does not contribute credits to the denominator.
    if excluded_grade is not None:
        assert calculate_gpa(
            [
                {"grade": passing_grade, "credits": 2},
                {"grade": excluded_grade, "credits": 2},
            ],
            ruleset,
        ) == passing_points.quantize(Decimal("0.01"))


@pytest.mark.parametrize(
    "ruleset_id,zero_grade",
    [
        ("AU_R2025_UG_AFFILIATED", "U"),
        ("AU_R2025_UG_AFFILIATED", "SA"),
        ("AU_R2025_UG_AFFILIATED", "WC"),
    ],
)
def test_each_r2025_zero_point_grade_remains_in_average(ruleset_id, zero_grade):
    ruleset = dict(_rulesets()[ruleset_id])
    ruleset["enabled"] = True

    result = calculate_gpa(
        [
            {"grade": "S", "credits": 3},
            {"grade": zero_grade, "credits": 3},
        ],
        ruleset,
    )
    assert result == Decimal("5.00")


def test_gpa_is_order_independent_and_credit_weighted():
    ruleset = {
        "id": "CALCULATOR_TEST_ONLY",
        "enabled": True,
        "grade_points": {"S": "10", "A": "8", "C": "5"},
        "calculation_policy": {"excluded_grades": []},
    }
    courses = [
        {"grade": "S", "credits": 4},
        {"grade": "A", "credits": 3},
        {"grade": "C", "credits": 2},
    ]

    expected = Decimal("8.22")
    assert calculate_gpa(courses, ruleset) == expected
    assert calculate_gpa(list(reversed(courses)), ruleset) == expected


def test_cgpa_uses_all_attempted_semester_course_credits_not_mean_of_semester_gpas():
    ruleset = {
        "id": "CALCULATOR_TEST_ONLY",
        "enabled": True,
        "grade_points": {"S": "10", "A": "8"},
        "calculation_policy": {"excluded_grades": []},
    }
    semesters = [
        [{"grade": "S", "credits": 1}],
        [{"grade": "A", "credits": 9}],
    ]

    # Credit-weighted result is 8.20, not the unweighted semester mean of 9.00.
    assert calculate_cgpa(semesters, ruleset) == Decimal("8.20")



def test_grade_point_tables_and_exclusion_sets_match_official_regulations():
    rulesets = _rulesets()
    expected = {
        "AU_R2017_UG": {
            "grade_points": {
                "O": "10", "A+": "9", "A": "8", "B+": "7",
                "B": "6", "RA": "0", "SA": "0", "W": "0",
            },
            "excluded": {"RA"},
            "result_sheet_only": {"SA"},
            "zero_point": {"W"},
        },
        "AU_R2021_UG": {
            "grade_points": {
                "O": "10", "A+": "9", "A": "8", "B+": "7",
                "B": "6", "C": "5", "U": "0", "SA": "0", "WD": "0",
            },
            "excluded": {"U"},
            "result_sheet_only": {"SA"},
            "zero_point": {"WD"},
        },
        "AU_R2025_UG_AFFILIATED": {
            "grade_points": {
                "S": "10", "A+": "9", "A": "8", "B+": "7",
                "B": "6.5", "C+": "6", "C": "5",
                "U": "0", "SA": "0", "WC": "0",
            },
            "excluded": set(),
            "result_sheet_only": set(),
            "zero_point": {"U", "SA", "WC"},
        },
    }
    for ruleset_id, policy in expected.items():
        ruleset = rulesets[ruleset_id]
        assert ruleset["grade_points"] == policy["grade_points"]
        assert set(ruleset["calculation_policy"]["excluded_grades"]) == policy["excluded"]
        assert set(ruleset["calculation_policy"]["zero_point_grades"]) == policy["zero_point"]
        assert set(ruleset["calculation_policy"].get("result_sheet_only_grades", [])) == policy["result_sheet_only"]


@pytest.mark.parametrize("ruleset_id", ["AU_R2017_UG", "AU_R2021_UG"])
def test_sa_result_sheet_only_symbol_is_rejected_as_a_gpa_input(ruleset_id):
    ruleset = dict(_rulesets()[ruleset_id])
    ruleset["enabled"] = True
    with pytest.raises(CalculationError, match="appears only on the result sheet"):
        calculate_gpa([{"grade": "SA", "credits": 3}], ruleset)


def test_r2017_value_added_course_policy_is_not_blanket_exclusion():
    rules = _rulesets()["AU_R2017_UG"]
    policy = rules["calculation_policy"]
    assert "value_added" not in policy.get("excluded_course_kinds", [])
    assert "value_added" in policy.get("manual_review_course_kinds", [])
    value_added = rules["value_added_policy"]
    assert value_added["maximum_per_programme"] == "two one-credit courses OR one two-credit course"
    assert value_added["credits_over_programme_requirement"] is True
    assert any("Clause 15.3 lists successful one-credit Value Added Course grades" in item for item in policy["special_cases"])


def test_regulation_grading_policy_is_source_pinned():
    rulesets = _rulesets()
    r2017 = rulesets["AU_R2017_UG"]["grading_policy"]
    assert r2017["system"] == "absolute_marks_to_letter_grades"
    assert r2017["grade_ranges"]["O"] == [91, 100]
    assert r2017["grade_ranges"]["B"] == [50, 60]

    r2021 = rulesets["AU_R2021_UG"]["grading_policy"]
    assert r2021["relative_when_passed_students_gt"] == 30
    assert r2021["absolute_when_passed_students_lte"] == 30
    assert set(r2021["absolute_always_for"]) == {"Project Work", "Internship", "Laboratory Courses"}
    assert r2021["absolute_grade_ranges"]["B"] == [56, 60]

    r2025 = rulesets["AU_R2025_UG_AFFILIATED"]["grading_policy"]
    assert r2025["absolute_for_all_categories"] is True
    assert r2025["absolute_grade_ranges"]["B"] == [61, 65]
    assert r2025["absolute_grade_ranges"]["C+"] == [56, 60]
    assert r2025["nptel_swayam_grade_ranges"]["B"] == [51, 60]
    assert any("round to the nearest integer with .50 rounded upward" in item for item in r2025["conversion_rules"])


def test_r2017_and_r2021_skill_based_replacement_policy_is_explicit_and_fail_closed():
    rulesets = _rulesets()
    for ruleset_id, clause in [("AU_R2017_UG", "4.11"), ("AU_R2021_UG", "4.12")]:
        policy = rulesets[ruleset_id]["skill_based_replacement_policy"]
        assert policy["source_clause"] == clause
        assert policy["max_skill_based_credits"] == 6
        assert policy["two_courses_four_credits"]["dropped_courses"] == 1
        assert "higher_skill_course_grade_point" in policy["two_courses_four_credits"]["grade_point_formula"]
        assert policy["three_courses_six_credits"]["dropped_courses"] == 2
        assert "average" in policy["three_courses_six_credits"]["each_dropped_course_grade_point_formula"]
        assert policy["manual_review_required"] is True


def test_r2021_and_r2025_additional_course_substitution_is_manual_review():
    for ruleset_id in ("AU_R2021_UG", "AU_R2025_UG_AFFILIATED"):
        ruleset = _rulesets()[ruleset_id]
        assert any("substitute" in item.lower() and "manual review" in item.lower() for item in ruleset["calculation_policy"]["special_cases"])


def test_r2021_and_r2025_honours_minor_eligibility_rules_are_explicit():
    rulesets = _rulesets()
    r2021 = rulesets["AU_R2021_UG"]["additional_course_eligibility"]
    assert r2021["honours"]["minimum_cgpa"] == 7.5
    assert r2021["honours"]["minimum_cgpa_through_semester"] == 3
    assert r2021["minor"]["additional_credits"] == 18
    assert r2021["only_one_of_honours_or_minor"] is True
    assert "2020" in r2021["cohort_2020_exception"]

    r2025 = rulesets["AU_R2025_UG_AFFILIATED"]["additional_course_eligibility"]
    assert r2025["honours"]["minimum_cgpa"] == 7.0
    assert r2025["honours"]["minimum_cgpa_semesters"] == [3, 4]
    assert r2025["honours"]["additional_credits"] == 18
    assert r2025["minor"]["additional_credits"] == 18
    assert r2025["only_one_of_honours_or_minor"] is True
    assert r2025["honours"]["degree_award_cgpa_threshold"] == 8.5
    assert "Clause 4.2/4.3" in r2025["minor"]["entry_pathway_exception"]


def test_r2021_nptel_grade_and_credit_transfer_tables_are_source_pinned():
    rules = _rulesets()["AU_R2021_UG"]
    transfer = rules["transfer_policy"]
    assert transfer["max_off_campus_courses"] == 3
    assert transfer["nptel_credit_by_weeks"] == {"4": 1, "8": 2, "12": 3, "16": 4}
    assert transfer["nptel_marks_to_grade"]["O"] == [90, 100]
    assert transfer["nptel_marks_to_grade"]["C"] == [40, 49]
    assert transfer["additional_honours_minor_online_credit_limit"] == 6
    assert rules["grading_policy"]["nptel_swayam_grade_ranges"]["B"] == [50, 59]


def test_value_added_policy_is_regulation_specific():
    rulesets = _rulesets()
    assert "Excluded as an additional course" in rulesets["AU_R2021_UG"]["value_added_policy"]["cgpa_treatment"]
    assert "excluded from CGPA" in rulesets["AU_R2025_UG_AFFILIATED"]["value_added_policy"]["cgpa_treatment"]


def test_r2025_off_campus_and_nptel_transfer_policy_is_source_pinned():
    transfer = _rulesets()["AU_R2025_UG_AFFILIATED"]["transfer_policy"]
    assert transfer["max_off_campus_courses"] == 3
    assert transfer["max_courses_per_semester"] == 2
    assert transfer["allowed_semesters"] == "All except Semester VIII"
    assert transfer["nptel_credit_by_weeks"] == {"4": 1, "8": 2, "12": 3, "16": 4}
    assert transfer["grade_mapping"] == "OC and SLC use Table 14; NPTEL/SWAYAM use Table 15"
    assert "NIRF top 25" in " ".join(transfer["permitted_sources"])
    assert transfer["manual_review_required"] is True
