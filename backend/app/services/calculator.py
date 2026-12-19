from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable
class CalculationError(ValueError): pass
def _d(value):
    try: return Decimal(str(value))
    except Exception as exc: raise CalculationError(f"Invalid numeric value: {value}") from exc
def calculate_gpa(courses:Iterable[dict],ruleset:dict)->Decimal:
    if not ruleset.get('enabled'): raise CalculationError('Selected regulation is not enabled for official calculations')
    policy=ruleset.get('calculation_policy') or {}; points=ruleset.get('grade_points') or {}; numerator=Decimal('0'); denominator=Decimal('0')
    for course in courses:
        grade=str(course.get('grade','')).strip().upper()
        if grade not in points: raise CalculationError(f'Unknown grade: {grade}')
        credits=_d(course.get('credits'))
        if credits<=0: raise CalculationError('Course credits must be positive')
        # Only trusted server-side verification code may set this private exclusion flag.
        if course.get('_exclude_from_gpa',False) or grade in set(policy.get('excluded_grades',[])): continue
        numerator+=_d(points[grade])*credits; denominator+=credits
    if denominator==0: raise CalculationError('No eligible credits to calculate GPA')
    return (numerator/denominator).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)
def calculate_cgpa(semesters:Iterable[Iterable[dict]],ruleset:dict)->Decimal:
    return calculate_gpa((course for semester in semesters for course in semester),ruleset)
