from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Iterable


class CalculationError(ValueError):
    pass


def _d(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise CalculationError(f"Invalid numeric value: {value}") from exc
    if not number.is_finite():
        raise CalculationError("Numeric values must be finite")
    return number


def calculate_gpa(courses: Iterable[dict], ruleset: dict) -> Decimal:
    if not ruleset.get("enabled"):
        raise CalculationError("Selected regulation is not enabled for official calculations")

    policy = ruleset.get("calculation_policy") or {}
    points = ruleset.get("grade_points") or {}
    excluded_grades = set(policy.get("excluded_grades", []))
    result_sheet_only_grades = set(policy.get("result_sheet_only_grades", []))
    numerator = Decimal("0")
    denominator = Decimal("0")

    for course in courses:
        grade = str(course.get("grade", "")).strip().upper()
        if grade in result_sheet_only_grades:
            raise CalculationError(
                f"Grade {grade} appears only on the result sheet under this regulation; "
                "it is not a grade-sheet GPA/CGPA input"
            )
        if grade not in points:
            raise CalculationError(f"Unknown grade: {grade}")

        credits = _d(course.get("credits"))
        if credits <= 0:
            raise CalculationError("Course credits must be positive")

        grade_point = _d(points[grade])
        if grade_point < 0:
            raise CalculationError("Grade points cannot be negative")
        if grade_point > 10:
            raise CalculationError("Grade points cannot exceed the Anna University 10-point scale")

        # Only trusted server-side verification code may set this private exclusion flag.
        if course.get("_exclude_from_gpa", False) or grade in excluded_grades:
            continue

        numerator += grade_point * credits
        denominator += credits

    if denominator == 0:
        raise CalculationError("No eligible credits to calculate GPA")

    try:
        return (numerator / denominator).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    except (InvalidOperation, ZeroDivisionError) as exc:
        raise CalculationError("Unable to produce a finite GPA") from exc


def calculate_cgpa(semesters: Iterable[Iterable[dict]], ruleset: dict) -> Decimal:
    return calculate_gpa(
        (course for semester in semesters for course in semester), ruleset
    )
