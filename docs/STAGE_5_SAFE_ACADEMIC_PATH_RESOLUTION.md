# Stage 5 — Safe programme and regulation resolution

## Purpose

Stage 5 adds a fail-closed academic-path resolver between the Stage 3 programme inventory, Stage 4 course-source audit and student calculation workflow. It returns a **candidate academic path**, not an approved regulation decision.

## Current supported resolution boundary

The resolver can produce candidate mappings only for full-time B.Tech. Artificial Intelligence and Data Science in affiliated non-autonomous colleges:

| Admission cohort | Candidate ruleset | Candidate curriculum |
|---|---|---|
| 2017–2020 | AU_R2017_UG | R2017 AI&DS |
| 2021–2024 | AU_R2021_UG | Revised R2021 AI&DS |
| 2025 | AU_R2025_UG_AFFILIATED | R2025 initial AI&DS |
| 2026 | AU_R2025_UG_AFFILIATED | R2025 Revision 1 AI&DS |

These are candidate mappings only. The 2020-21 cohort remains under the R2017 candidate mapping; R2021's transition provisions and any student-specific orders must not be silently ignored.

## Fail-closed rules

- Autonomous colleges, Anna University University Departments, unknown institution types and non-full-time study modes are unsupported.
- B.E. and other B.Tech. programmes may appear in the official programme inventory, but do not receive an AI&DS catalogue fallback. Other course-level catalogues are pending.
- Malformed and unlisted admission years are rejected.
- Readmission/rejoining always requires manual review and the relevant official order.
- R2025 initial/Revision 1 transition is routed to manual review, including continuing cohorts in/after 2026-27.
- Institution category, college-issued curriculum, registered electives, Honours/Minor, full course-credit coverage and grading/attempt rules remain explicit review gates.
- Every response states `calculation_enabled: false`. Stage 5 does not enable a ruleset or catalogue and does not alter the calculation API's existing lock.

## API

`POST /api/v2/resolve-academic-path`

Request fields:
- `institution_type`
- `study_mode`
- `degree`
- `programme_code`
- `department_code`
- `admission_academic_year`
- optional `current_academic_year`
- optional `is_readmitted` and `rejoining_academic_year`

The response includes candidate ruleset/curriculum/catalogue IDs, a status, a reason, manual-review gates and a hard-false calculation flag. Extra request fields are rejected.

## Implementation

- `backend/app/data/reference_registry/academic_path_policy.json`: explicit cohort-to-curriculum candidate map and mandatory review gates.
- `backend/app/services/academic_path_resolver.py`: policy validation, strict year parsing, institution/programme scope checks and readmission/transition handling.
- `backend/tests/test_academic_path_resolver.py`: cohort, unsupported scope, malformed input, readmission, transition, policy-integrity and API tests.

## Completion boundary

Stage 5 does not claim every Stage 3 programme is calculable, does not certify a student's college affiliation or curriculum from self-reported input, and does not approve any catalogue for GPA/CGPA. Those require official institution-level evidence and complete course/ruleset verification.

Run from `backend/`:

```bash
python -m pytest -q tests/test_academic_path_resolver.py
python -m pytest -q
```
