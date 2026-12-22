# Stage 3 — Official multi-department programme inventory

**Snapshot date:** 2026-12-22  
**Authority:** Anna University Centre for Academic Courses (CAC)  
**Scope:** Full-time B.E./B.Tech. programmes in affiliated non-autonomous institutions.

## Delivered

- `backend/app/data/reference_registry/official_programme_inventory.json`: five official curriculum-index snapshots.
- `backend/app/data/reference_registry/official_programme_inventory.schema.json`: JSON Schema Draft 2020-12 contract.
- `backend/app/services/programme_inventory.py`: fail-closed validator.
- `backend/tests/test_programme_inventory.py`: integrity regression tests.

## Official snapshots

| Snapshot | Cohort / revision | Official CAC index |
|---|---|---|
| R-2017 CBCS | Cohort applicability must be resolved from regulation | https://cac.annauniv.edu/aidetails/ai_ug_cands_2017ft.html |
| R-2021 CBCS revised | Revised R-2021 section | https://cac.annauniv.edu/aidetails/ai_ug_cands_2021ft.html |
| R-2021 CBCS base | Separate base R-2021 section | https://cac.annauniv.edu/aidetails/ai_ug_cands_2021ft.html |
| R-2025 initial | 2025–2026 first-year batch | https://cac.annauniv.edu/aidetails/ai_ug_cands_2025ft.html |
| R-2025 Revision 1 | 2026–2027 batch | https://cac.annauniv.edu/aidetails/revision_ai_ug_cands_2025ft.html |

The official R-2025 UG regulation applies to B.E./B.Tech. students in affiliated non-autonomous institutions from academic year 2025–2026. It distinguishes a degree programme from its discipline/branch and requires a specific semester-wise curriculum for each programme. These identities must remain separate in matching.

## Inventory invariants

1. Programme names are captured from official CAC indexes and grouped by the faculty shown on the source.
2. R-2021 revised and base indexes are separate immutable snapshots, never merged into one curriculum.
3. R-2025 initial and Revision 1 are separate snapshots: 2025–2026 and 2026–2027 cohorts respectively.
4. B.Arch., B.Des. and B.Plan. are excluded; their degree-specific regulations and curricula are separate.
5. Part-time and Training Integrated tracks are excluded from the full-time pathway.
6. Autonomous colleges and University Departments are explicit exclusions; their data cannot be fallback references.
7. A programme index listing does not mean its semester course rows, credits, amendments, elective offerings or grading rules have been ingested or verified.
8. This inventory cannot enable CGPA calculations. Existing AI & DS catalogues are unchanged.

## Completion boundary

Stage 3 completes official programme-family discovery and immutable curriculum-index snapshot capture for the five listed B.E./B.Tech. full-time tracks. It does not claim course-level curriculum extraction or verification; that is Stage 4. Cohort and institution-specific applicability must be resolved before a student is routed to any catalogue.

Run from `backend/`:

```bash
pytest -q tests/test_programme_inventory.py
pytest -q
```
