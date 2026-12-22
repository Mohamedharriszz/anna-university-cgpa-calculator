"""Resolve the affiliated non-autonomous full-time UG regulation by admission cohort.

This is an applicability lookup only. It never enables a regulation for calculation.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class RegulationResolution:
    supported: bool
    ruleset_id: str | None
    curriculum_id: str | None
    status: str
    reason: str


def resolve_affiliated_cohort(admission_academic_year: str, institution_type: str, programme: str = "AI_DS") -> RegulationResolution:
    year = (admission_academic_year or "").strip()
    institution = (institution_type or "").strip().lower()
    programme_code = (programme or "").strip().upper()

    if institution != "non_autonomous_affiliated":
        return RegulationResolution(
            False, None, None, "unsupported_institution_type",
            "This resolver covers only full-time non-autonomous affiliated colleges. Autonomous colleges and University Departments require separate rulesets.",
        )
    if programme_code != "AI_DS":
        return RegulationResolution(
            False, None, None, "programme_catalogue_pending",
            "This initial resolver is scoped to B.Tech. Artificial Intelligence and Data Science.",
        )

    mapping = {
        **{f"{y}-{str(y + 1)[-2:]}": ("AU_R2017_UG", "r2017", "R2017") for y in range(2017, 2021)},
        **{f"{y}-{str(y + 1)[-2:]}": ("AU_R2021_UG", "r2021", "R2021") for y in range(2021, 2025)},
        "2025-26": ("AU_R2025_UG_AFFILIATED", "r2025_2025_26", "R2025 initial curriculum"),
        "2026-27": ("AU_R2025_UG_AFFILIATED", "r2025_rev1_2026_27", "R2025 Revision 1"),
    }
    resolved = mapping.get(year)
    if resolved is None:
        return RegulationResolution(
            False, None, None, "cohort_not_verified",
            "No verified regulation mapping exists for this admission academic year. Do not infer a regulation.",
        )

    ruleset_id, curriculum_id, label = resolved
    if year in {"2025-26", "2026-27"}:
        return RegulationResolution(
            True, ruleset_id, curriculum_id, "mapping_only_transition_review_required",
            f"Admission cohort maps to {label} as a candidate only. The official R2025 Revision 1 AI & DS curriculum states effect from AY 2026-27 to all UG students; continuing-cohort transition details are not fully specified. Verify the college-issued semester curriculum and registered course list. Calculation remains disabled.",
        )
    return RegulationResolution(
        True, ruleset_id, curriculum_id, "mapping_only_calculation_disabled",
        f"Admission cohort maps to {label}; this is an applicability lookup only. Regulation and programme catalogue remain disabled for official calculations.",
    )
