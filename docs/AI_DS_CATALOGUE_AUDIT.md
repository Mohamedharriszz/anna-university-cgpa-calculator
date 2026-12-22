# AI & DS programme catalogue audit

This document distinguishes **source transcription verification** from **approval for official GPA/CGPA calculation**. The four catalogues below have source-backed regression coverage for their published course-code/credit rows, but every catalogue remains disabled for official calculation.

## R2017 — affiliated non-autonomous B.Tech. AI & DS

Official semester syllabus: https://cac.annauniv.edu/aidetails/afug_2017_fu/08.B.Tech.AIDS--.pdf  
Official AI&DS open-elective syllabus: https://cac.annauniv.edu/aidetails/afug_2017_fu/OE/08.%20AIDS.pdf

- Programme total: 183 credits; semester totals 25, 25, 23, 23, 25, 22, 24 and 16.
- Fixed coded semester course codes and credits are pinned by exact regression tests.
- PE-I through PE-V option-code sets and OE-I (24 options)/OE-II (26 options) code sets are pinned against the official PDFs. OEC753 Signals and Systems carries 4 credits; the other listed OE options carry 3 credits.
- The seven code-less PE/OE slot rows also have exact semester/title/credit regression checks. The student's actual registered elective code and college offering must still be checked. Skill-based PE/OE replacement and dropped-course grade-point policy remain unsupported.
- The catalogue remains calculation-locked even though its published coded rows and elective code lists are source-checked.

## R2021 — affiliated non-autonomous B.Tech. AI & DS

Official source: https://cac.annauniv.edu/aidetails/afug_2021_fu/Revised/IandC/B.Tech.AIDS.pdf

- Programme total: 163 credits; semester totals 22, 26, 26, 24, 22, 19, 14 and 10. Semesters VII and VIII may be interchanged when internship is taken in Semester VII.
- Fixed course codes and credit values across Semesters I–VIII are pinned by exact regression tests.
- The 46 distinct professional-elective codes and six management-elective codes are pinned against the revised AI&DS syllabus.
- Open Elective I–IV slots are selected from offerings by other programmes; there is no single AI&DS-only open-elective code list. Actual college offering and student registration must be checked.
- NCC Credit Course Levels 1–3 are excluded from CGPA and official programme-credit totals. The source table displays 2# for Level 1 and 3# for Level 2; the catalogue preserves these as source_credits while setting effective GPA credits to 0. Level 3 has no displayed credit value. Mandatory Courses I and II are explicitly non-credit.
- The catalogue remains calculation-locked pending complete student-specific elective verification and policy approval.
- Exact title/semester/credit assertions now also cover the seven R2017 code-less PE/OE slots and all sixteen R2021 code-less elective, mandatory non-credit and NCC rows. This distinguishes GPA-eligible registered elective slots from explicitly excluded NCC and non-credit entries.


## R2025 initial curriculum — B.Tech. AI & DS

Official source: https://cac.annauniv.edu/aidetails/afug_2025_fu/CSIE/B.Tech.%20AI%20and%20DS.pdf

- Programme total: 167 credits; semester totals 23, 26, 25, 22, 25, 23, 15 and 8.
- Coded course-code/credit rows in Semesters I–IV and code-less curriculum title/credit rows across Semesters II–VIII are pinned by regression tests.
- The initial Semester I table includes ME25C04 Makerspace (2 credits).
- Several PE/OE/SD/IOC/SLC entries have no fixed course code in the semester summary. Their published title/credit is checked, but they are not exact transcript-code matches. Use the actual registered transcript course code and confirm local offering.
- Registered curriculum PE/OE, Foreign Language, Skill Development, Industry Oriented and Self-Learning courses are not automatically excluded from GPA simply because the summary row has no fixed code.
- The 30 title-only programme-elective options across six published streams are now transcribed in separate elective groups; they have no fixed course codes and require exact transcript-code and institution-offering confirmation.
- The Semester I NCC / NSS / NSO / YRC line is preserved as a zero-credit co-curricular row, not a GPA course.
- The catalogue remains calculation-locked pending transition and transcript-specific validation.

## R2025 Revision 1 (2026) — B.Tech. AI & DS

Official source: https://cac.annauniv.edu/aidetails/afug_2025_fu%20-%20revision/CSIE/B.Tech.%20AI%20and%20DS.pdf

- Programme total: 167 credits; semester totals 23, 26, 25, 22, 25, 23, 15 and 8.
- Coded course-code/credit rows in Semesters I–IV and code-less curriculum title/credit rows across Semesters II–VIII are pinned by regression tests.
- Semester I replaces ME25C04 Makerspace (2 credits) with ME25C16 (Mechanical Engineering group, 1 credit) and EE25C11 (EEE & ECE group, 1 credit).
- The official document heading says effective from AY 2026–27 “to all students of the UG programme”. Do not assume this applies only to new 2026 entrants; transition applicability for continuing cohorts must be checked against University/college instructions and the student's record.
- The CAC circular dated 11 September 2026 permits eligible students affected by regulation changes who have only final-year project work pending to complete that project under the same regulations applicable to their respective programme: https://cac.annauniv.edu/Guidelines-AI/Circular%20-%20Same%20Regulations.pdf. This is a limited project-completion permission, not a general Revision 1 cohort-transition order.
- The catalogue remains calculation-locked pending transition and transcript-specific validation.

## Structural audit snapshot

The CI integrity tests reconcile each catalogue's semester credit totals, check duplicate fixed course codes, verify source URL/section/page metadata, and enforce the calculation safety gates.

| Curriculum | Fixed rows | Coded rows | Code-less rows | Elective-slot rows |
|---|---:|---:|---:|---:|
| R2017 AI & DS | 61 | 54 | 7 | 7 |
| R2021 AI & DS | 116 | 100 | 16 | 11 |
| R2025 initial (2025–26) | 62 | 33 | 29 | 13 |
| R2025 Revision 1 (2026–27) | 63 | 34 | 29 | 13 |

R2017's PE/OE option lists are stored separately from its fixed semester rows: five PE groups, OE-I with 24 options, and OE-II with 26 options.

## Verification versus calculation approval

Each catalogue reports:
- `source_verified: true` — published course-code/credit rows and listed option sets have source-backed checks;
- `enabled_for_calculation: false` — not approved for official GPA/CGPA use;
- `calculation_approval_status` — full regulation policy, transition applicability, local offering and transcript-matching work remains.

Passing automated tests does not certify every University clause or every college's actual course offering. No calculation gate may be enabled until the remaining regulation and student-specific checks are independently reviewed.

## Machine-readable coverage audit

The API now exposes `GET /api/v1/catalogues/{catalogue_id}/coverage` for each of `r2017`, `r2021`, `r2025_2025_26` and `r2025_rev1_2026_27`. It reports coded and code-less row counts, per-semester row/credit totals, PE stream/elective option-group counts, conditional Honours/Minor pathway group and option counts, and missing row-level provenance. The endpoint is explicitly review-only: it does not establish college-specific elective availability, student registration, transcript completeness or calculation approval.


### Regulation-policy precision audit (2026-12-22)

The regulation registry now separates explicit GPA exclusions from symbols that do not appear on the grade sheet:

- R2017: RA is the explicit GPA/CGPA exclusion; SA appears only on the result sheet; W is a zero-point grade-sheet symbol. R2017 successful one-credit Value Added Course grades appear on the marksheet under Clause 15.3, and the grade-sheet GPA/CGPA text covers all courses enrolled while explicitly excluding RA. The source-based default is inclusion when the approved course, credit, registration and marksheet row are verified; institution-specific evidence keeps the case in manual review.
- R2021: U is explicitly excluded under Clause 15.5; SA appears only on the result sheet; WD is a zero-point grade-sheet symbol. GPA/CGPA is based on curricular courses, not additional courses, with the completed Honours/Minor exception under Clause 15.5 and additional-course rules under Clause 4.10.
- R2025: U, SA and WC carry zero points and are not explicitly excluded by Clause 21.2. Clause 21.4 excludes additional courses not mandatory for the degree; Clauses 21.5–21.6 include Honours/Minor courses after successful completion. Value Added Courses are excluded under Clauses 10.10 and 17.19(xi).

The calculator rejects SA as an input for R2017/R2021 because the official regulations say it appears only on the result sheet. The R2025 grade table is not subject to that result-sheet-only restriction in the reviewed source.

All rulesets and catalogues remain disabled for official calculation. These source interpretations still require independent academic review before any calculation approval.


### R2025 programme-elective stream catalogue (2026-12-22)

- Added all 30 title-only Programme Elective options from the official AI & DS curriculum's six streams: Intelligent Computing, Data Analytics, Robotics, Data Storage and Security, Emerging Technology, and Internet of Things and Smart Applications.
- The semester summary assigns 3 credits to each of PE-I through PE-V. The stream table itself does not provide fixed course codes; the catalogue therefore preserves titles and the 3-credit PE-slot basis without fabricating transcript codes.
- Both initial R2025 and Revision 1 catalogues carry the same 30-title stream list, with the exact source PDF retained on each version.
- A title match is not a verified transcript match. The student-specific code, actual institution offering and registration still require evidence. The options remain calculation-locked.


### R2025 zero-credit co-curricular line

Both the initial and Revision 1 AI & DS semester-I tables explicitly list “NCC / NSS / NSO / YRC” with no course code, periods or credits. The catalogue now preserves this row as a zero-credit co-curricular record with GPA eligibility false. It is not silently dropped and cannot enter the weighted-average denominator.


### R2025 conditional Honours / Minor additional-course slots

Both R2025 curriculum versions now preserve the six optional Honours/Minor pathway groups shown for Semesters V, VI and VII. These slots are outside the 167-credit base curriculum and their CGPA treatment is conditional on successful completion under Clauses 21.5–21.6. The curriculum does not assign fixed course codes to these slots, so a transcript code and student-specific completion record are required.

The source repeats “Capstone Design Project - Level I” in both Semesters V and VI, repeats Honours/Minor Elective I/II labels across those semesters, and does not show a Level II capstone label. AURA preserves the printed wording and flags these rows for manual academic review; it does not infer corrections or treat repeated titles as unique registered courses.
