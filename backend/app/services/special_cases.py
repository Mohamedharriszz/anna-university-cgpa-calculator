"""Fail-closed handling for academic cases requiring regulation-specific policy."""
from dataclasses import dataclass

SUPPORTED_ATTEMPT_TYPES = {"regular"}
MANUAL_REVIEW_CASES = {
    "arrear_repeat": "Repeat/arrear attempt sequencing is not implemented for this regulation.",
    "revaluation": "Revaluation supersession and result-version rules require verified transcript evidence.",
    "withdrawal": "Withdrawal/absence grade treatment must be resolved against the applicable regulation.",
    "dropped_course": "Dropped-course grade-point treatment is regulation-specific and must be computed from the applicable clause and official attempt history.",
    "additional_course_substitution": "Additional Honours/Minor or other courses may substitute PE/OE slots only under the applicable regulation; select counted courses using the official completion, grade and substitution rules.",
    "readmission": "Readmission may change the applicable regulation or curriculum; verify the student's transition record.",
    "skill_replacement": "Skill-based PE/OE replacement requires the regulation's special grade-point computation.",
    "honours_minor": "Honours/Minor additional-course inclusion depends on successful completion and programme rules.",
    "ncc": "NCC course treatment must be established from the student's exact curriculum.",
    "value_added": "Value-added course GPA treatment and course identity must be checked against the applicable regulation and the institution-approved offering/registration record.",
    "off_campus_transfer": "Off-campus, SWAYAM, NPTEL or external course-credit transfer requires regulation-specific approval, grade conversion, credit mapping and transcript/learning-agreement evidence.",
}


@dataclass(frozen=True)
class AcademicCaseResult:
    accepted: bool
    code: str
    message: str


def validate_academic_case(case_type: str | None) -> AcademicCaseResult:
    """Accept only an ordinary first-attempt course until special policies are audited."""
    case = (case_type or "regular").strip().lower()
    if case in SUPPORTED_ATTEMPT_TYPES:
        return AcademicCaseResult(True, "regular", "Ordinary course attempt; continue with catalogue verification.")
    if case in MANUAL_REVIEW_CASES:
        return AcademicCaseResult(False, case, MANUAL_REVIEW_CASES[case])
    return AcademicCaseResult(False, "unknown", "Unknown academic case; manual review is required.")
