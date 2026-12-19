from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable
class CalculationError(ValueError): pass
def _d(value) -> Decimal:
    try: return Decimal(str(value))
    except Exception as exc: raise CalculationError(f"Invalid numeric value: {value}") from exc
def calculate_gpa(courses: Iterable[dict], ruleset: dict) -> Decimal:
    if not ruleset.get("enabled"): raise CalculationError("Selected regulation is not enabled for official calculations")
    policy=ruleset.get("calculation_policy") or {}; grade_points=ruleset.get("grade_points") or {}
    numerator=Decimal("0"); denominator=Decimal("0")
    for course in courses:
        code=str(course.get("grade", "")).strip().upper()
        if code not in grade_points: raise CalculationError(f"Unknown grade: {code}")
        credits=_d(course.get("credits"))
        if credits<=0: raise CalculationError("Course credits must be positive")
        if course.get("exclude_from_gpa", False) or code in set(policy.get("excluded_grades", [])): continue
        numerator += _d(grade_points[code])*credits; denominator += credits
    if denominator==0: raise CalculationError("No eligible credits to calculate GPA")
    return (numerator/denominator).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
def calculate_cgpa(semesters: Iterable[Iterable[dict]], ruleset: dict) -> Decimal:
    return calculate_gpa((c for sem in semesters for c in sem),ruleset)
