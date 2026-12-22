# Stage 4 — Official course-level source audit

## Outcome

This stage records source-level provenance for the four existing B.Tech. Artificial Intelligence and Data Science catalogue versions. It does **not** claim university-wide course-catalogue coverage: the Stage 3 programme listings remain discovery records, not verified semester catalogues.

All four official Anna University Centre for Academic Courses (CAC) PDFs were directly opened. Their full PDF page counts, curriculum table page spans, eight-semester coverage and local catalogue row counts are pinned in `backend/app/data/reference_registry/course_source_audit.json`. The audit validator links each catalogue to its exact official PDF URL and checks identity, row count, semester coverage, source-page inventory, page bounds and calculation-disabled status.

## Official sources audited

| Curriculum | PDF pages | Semesters | Existing catalogue rows |
|---|---:|---|---:|
| R-2017 AI&DS | 105 | I–VIII | 61 |
| Revised R-2021 AI&DS | 408 | I–VIII | 116 |
| R-2025 initial AI&DS | 88 | I–VIII | 62 |
| R-2025 Revision 1 AI&DS | 90 | I–VIII | 63 |
| **Total** | | | **302** |

Official PDFs:
- [R-2017 AI&DS](https://cac.annauniv.edu/aidetails/afug_2017_fu/08.B.Tech.AIDS--.pdf)
- [Revised R-2021 AI&DS](https://cac.annauniv.edu/aidetails/afug_2021_fu/Revised/IandC/B.Tech.AIDS.pdf)
- [R-2025 initial AI&DS](https://cac.annauniv.edu/aidetails/afug_2025_fu/CSIE/B.Tech.%20AI%20and%20DS.pdf)
- [R-2025 Revision 1 AI&DS](https://cac.annauniv.edu/aidetails/afug_2025_fu%20-%20revision/CSIE/B.Tech.%20AI%20and%20DS.pdf)

## Implementation

- `course_source_audit.json`: immutable source-to-catalogue audit manifest.
- `course_source_audit.py`: fail-closed provenance validator.
- `test_course_source_audit.py`: regression tests for official CAC host, page bounds, all-eight-semester coverage, catalogue identity, row count, page inventory and calculation lock.

The existing CI backend test job runs the new tests automatically.

## Remaining gates — deliberately not marked complete

- All four catalogues remain calculation-disabled.
- Admission cohort, readmission orders and exact regulation applicability must be resolved for each student.
- Elective slots without fixed codes require the registered transcript code and college offering.
- Conditional Honours/Minor paths and regulation-specific grading rules require separate policy validation.
- SHA-256 values are null until the actual PDF binaries are downloaded and hashed; no digest is fabricated.
- Other departments' Stage 3 programme listings are not yet course-level catalogues and remain un-ingested.

## Local test

Run from `backend/`:

```bash
python -m pytest -q tests/test_course_source_audit.py
```
