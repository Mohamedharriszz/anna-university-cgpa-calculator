# AI & DS programme catalogue audit

## R2021 — affiliated non-autonomous B.Tech. AI & DS
Official source: https://cac.annauniv.edu/aidetails/afug_2021_fu/Revised/IandC/B.Tech.AIDS.pdf

The curriculum covers Semesters I–VIII and states total programme credits of 163. Semester credit totals are 22, 26, 26, 24, 22, 19, 14 and 10; Semesters VII and VIII may be interchanged when internship is taken in Semester VII. NCC courses are recorded but are not included in official programme-credit totals or CGPA. Mandatory courses are non-credit. Course tables appear on printed pages 5–8; management electives on page 8; professional elective verticals on pages 10–13; open-elective lists start on page 14. The JSON includes fixed courses, slots, listed AI & DS professional-elective codes and management electives. Open-elective coverage remains partial, so the catalogue is disabled.

## R2025 initial curriculum — B.Tech. AI & DS
Official source: https://cac.annauniv.edu/aidetails/afug_2025_fu/CSIE/B.Tech.%20AI%20and%20DS.pdf

The official programme table states 167 total credits, with semester totals 23, 26, 25, 22, 25, 23, 15 and 8. The initial Semester I table includes ME25C04 Makerspace (2 credits). This is stored as a distinct initial curriculum version.

## R2025 Revision 1 (2026) — B.Tech. AI & DS
Official source: https://cac.annauniv.edu/aidetails/afug_2025_fu%20-%20revision/CSIE/B.Tech.%20AI%20and%20DS.pdf

The official document heading says effective from AY 2026–27 to all students of the UG programme. The programme remains 167 credits with semester totals 23, 26, 25, 22, 25, 23, 15 and 8. Semester I replaces ME25C04 with ME25C16 and EE25C11, each one credit. Do not assume this revision applies only to new 2026 entrants; transition applicability must be checked against official notices and the student's record.

## Data safety
All course records retain source URL, section and PDF page where extracted. Courses with no fixed code are represented as title/slot rows and cannot be looked up by course code. Electives, honours/minor, skill courses, internships and self-learning require student-specific policy handling. All catalogues remain disabled until a second-person source audit is complete.


## Automated structural audit snapshot

The repository's CI now checks that every catalogue row has a source PDF page, a source section/clause, a valid credit value, a valid fixed or eligible semester range, and no duplicate non-empty course code. It also reconciles the semester credit sums against the official totals recorded in each catalogue.

| Curriculum | Rows | Course-code rows | Title-only rows | Elective-slot rows |
|---|---:|---:|---:|---:|
| R2021 AI & DS | 114 | 98 | 0 | 11 |
| R2025 initial (2025-26) | 61 | 33 | 13 | 13 |
| R2025 Revision 1 (2026-27) | 62 | 34 | 13 | 13 |

The 2025 catalogues have substantial code-less title-only and elective-slot entries. They cannot be treated as a complete transcript-to-course-code mapping. The R2021 catalogue still has partial open-elective coverage and student-specific PE/OE selection. These are structural checks against the stored extraction and declared official totals, not an independent second-person audit of the source PDFs; all catalogues remain disabled.
