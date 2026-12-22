# Regulation and programme catalogue status

## Scope distinctions
This project supports Anna University programmes only when the exact institution type, admission year, programme, and applicable regulation are established. Autonomous colleges may use their own approved regulations and must not be assigned affiliated-college rules by inference.

## Regulation families
- **R2017**: official affiliated non-autonomous UG B.E./B.Tech. regulations. Academic Council minutes identify 2020-2021 affiliated non-autonomous cohorts under R2017; do not create an R2020 ruleset from the admission year alone.
- **R2019**: official B.E./B.Tech. regulations for Anna University University Departments, not the default non-autonomous affiliated-college ruleset. It has cohort-specific grade and CGPA amendments and a special skill-based PE/OE replacement rule. It needs its own scope-specific implementation.
- **R2021**: official affiliated non-autonomous UG B.E./B.Tech. regulations. R2021 B.Tech. AI & DS revised curriculum covers Semesters I-VIII; official semester totals are 22, 26, 26, 24, 22, 19, 14 and 10 credits (Semesters VII/VIII may swap when internship is taken in VII), total 163. NCC credit courses are recorded but excluded from CGPA; mandatory courses are non-credit.
- **R2025 initial curriculum**: B.Tech. AI & DS curriculum for the 2025-2026 batch; total programme credits 167.
- **R2025 Revision 1 (2026)**: B.Tech. AI & DS curriculum for the 2026-2027 batch; total programme credits 167. Semester I makerspace structure differs from the initial R2025 curriculum. Do not merge the two catalogues.

## Programme catalogues
- `ai_ds_r2021_extracted.json`: fixed course codes/credits checked across all eight semesters; the 46 distinct professional-elective codes and six management-elective codes are pinned against the official syllabus. Open-elective slots are supplied by other programmes, so college offerings and student registration still require transcript-level review.
- `ai_ds_r2025_2025_26.json`: initial R2025 AI & DS course structure and curriculum version.
- `ai_ds_r2025_rev1_2026_27.json`: R2025 Revision 1 AI & DS course structure and curriculum version.

## Calculation gate
All catalogues and regulation rulesets remain disabled for official calculation. Extracted catalogue credits are informational until each row, source page, elective choice, programme rule and transcript mapping is independently reconciled. OCR credits are never trusted.


## R2019 and 2020 cohort distinction
The R2019 B.E./B.Tech. regulation PDF explicitly scopes itself to Anna University University Departments (not non-autonomous affiliated colleges). Its grade tables differ by applicable grading route/cohort: one table contains O/A+/A/B+/B/RA/SA/W, while another contains O/A+/A/B+/B/C/U/SA/WD. Clauses 13.1/13.1a distinguish curricular and additional courses; Clause 13.2 excludes value-added credits; Clause 4.13 defines skill-based courses and replacement of PE/OE slots with special grade-point computations. R2019 remains disabled until the grade-table route and cohort amendments are fully resolved.

A standalone R2020 regulation is not indicated by the official sources reviewed. For the project scope (full-time B.E./B.Tech. in non-autonomous affiliated colleges), the 2020-2021 admission cohort maps to R2017: the R2017 regulations apply from AY 2017-2018 onwards, while R2021 applies from AY 2021-2022 onwards. The 30th Academic Council minutes (VC 30.21) refer to 2020-2021 non-autonomous affiliated-college students under R-2017 specifically in the Hons./Minor pathway; that minute is corroborating evidence, not the sole basis for general cohort applicability. University Department students are a separate R2019 pathway. Autonomous colleges remain excluded because their own regulations apply. This mapping resolves the admission-year ambiguity but does not approve any calculation ruleset.

## GPA grade-symbol exclusions (verified clause interpretation)
- R2017: RA is explicitly excluded from GPA/CGPA; SA is result-sheet-only and not a grade-sheet GPA entry; W carries zero grade points and is not listed as an explicit exclusion.
- R2021: U is explicitly excluded under Clause 15.5; SA is result-sheet-only and not a grade-sheet GPA entry; WD carries zero grade points and is not listed as an explicit exclusion.
- R2025: Clauses 21.2 and 21.4 use registered courses and do not list U, SA or WC as excluded; those symbols carry zero grade points. Additional non-mandatory courses are excluded, with Hons./Minor completion exceptions under Clauses 21.5–21.6.
These policies remain research-only and all calculation APIs stay disabled until the complete course-verification and special-case engine is approved.


## R2017 AI & DS programme catalogue
The official R2017 AI & DS syllabus transcription in `ai_ds_r2017_pending.json` now has exact course-code/credit assertions for the fixed coded rows in all eight semesters, all five PE groups, and both OE groups. The official semester totals (25, 25, 23, 23, 25, 22, 24, 16) sum to 183. The file remains a draft because college-specific elective availability, student transcript mapping, and the special skill-based PE/OE substitution calculation are not implemented. R2017 calculations must not borrow credits from the R2021 or R2025 catalogues.


## Special academic-case implementation status (fail-closed)

The calculation request now accepts an explicit `academic_case` marker. Only `regular` first-attempt courses pass this gate. The following cases are explicitly rejected for manual review until the applicable regulation and student transcript evidence are implemented and tested: arrear/repeat, revaluation, withdrawal, readmission, skill-based PE/OE replacement, Honours/Minor additional courses, NCC, and value-added courses. This is a safety gate, not a completed policy implementation. Duplicate course-code rows are also rejected rather than guessed as repeat attempts.


## Official 2020-2021 cohort mapping evidence (reviewed 2026-12-19)

- [Anna University R2017 affiliated UG B.E./B.Tech. regulation](https://cac.annauniv.edu/aidetails/reg/2017/00.%20UG%20%28Aff%29%20Reg%20%282017%29%20-%205.9.18.pdf): Clause 1 states applicability from academic year 2017-2018 onwards for affiliated institutions other than autonomous colleges.
- [Anna University 30th Academic Council minutes, VC 30.21, page 42](https://cac.annauniv.edu/AC%20Minutes/30th%20AC%20Minutes.pdf#page=42): expressly identifies 2020-2021 non-autonomous affiliated-college students under R-2017 for the Hons./Minor pathway.
- [Anna University R2021 affiliated UG B.E./B.Tech. regulation](https://cac.annauniv.edu/aidetails/reg/UG%20R%202021.pdf): Clause 1 states applicability from academic year 2021-2022 onwards.
- [Anna University letter 3639/AU/CAC/Reg/2021, dated 22 September 2021](https://jit.ac.in/files/coe/notifications/2021/2021-10-01---Letter%20Amendments%20-%20R-2017.pdf): R2017 amendments for non-autonomous affiliated colleges, to be followed “henceforth”. For B.E./B.Tech. programmes, the circular revises Clause 15.2 (co-curricular activity is not compulsory for degree award) and Clause 14.2 (arrear-attempt assessment treatment); it also removes the separate laboratory-course repeat clause. These are progression/degree-requirement amendments, not a replacement R2020 ruleset or a new grade-point table. The applicable attempt date and any institution-specific implementation must be checked for each student's history.

The registry entry `AU_R2020_UG_UNVERIFIED` is retained only as a cohort-mapping record, points to `AU_R2017_UG`, and is not a separate regulation or calculation ruleset. Individual readmission, transfer, lateral-entry, autonomous-college or special-order cases still require their own evidence.


## R2017 AI & DS extraction evidence (2026-12-19)

- Official Anna University R2017 AI & DS curriculum PDF: https://cac.annauniv.edu/aidetails/afug_2017_fu/08.B.Tech.AIDS--.pdf
- The syllabus summary states 183 total credits and publishes eight semester totals; the extracted draft records those totals and the fixed courses/elective slots.
- The official syllabus separately lists PE-I through PE-V option groups. The AI & DS-specific R2017 open-elective PDF has also been transcribed: OE-I has 24 options and OE-II has 26 options (including one four-credit option).
- Fixed semester-table course codes/credits and PE/OE option-code sets have now been checked against the official syllabus PDFs with regression tests. The R2017 catalogue and calculation route remain disabled pending institution-specific availability and special-case handling.

The official OE syllabus is: https://cac.annauniv.edu/aidetails/afug_2017_fu/OE/08.%20AIDS.pdf.

## Catalogue integrity audit (2026-12-20)

A structural audit reconciled semester credit totals by summing every curriculum row, including elective slots and non-credit entries, rather than only rows with course codes. Results:
- R2017 AI & DS: 183 credits; semester totals 25, 25, 23, 23, 25, 22, 24, 16.
- R2021 AI & DS: 163 credits; semester totals 22, 26, 26, 24, 22, 19, 14, 10. The official summary labels the final two totals as VII/VIII interchangeable internship placements.
- R2025 initial AI & DS: 167 credits; semester totals 23, 26, 25, 22, 25, 23, 15, 8.
- R2025 Revision 1 AI & DS: 167 credits; semester totals 23, 26, 25, 22, 25, 23, 15, 8.

This arithmetic reconciliation is now supplemented by source-backed code/credit assertions for fixed R2017 and R2021 semester rows, R2017 PE/OE/management elective lists, and R2025 coded Semester I–IV rows. Rows without course codes are explicit curriculum slots or title-only entries and cannot be used as exact transcript course-code matches. R2021 open-elective offerings and all institution-specific registrations remain transcript-level checks. Catalogue integrity tests enforce semester totals, code uniqueness, source metadata shape, verified elective-code sets and disabled calculation gates. All catalogues remain disabled.

## R2025 Revision 1 transition applicability — unresolved gate

The official R2025 Revision 1 AI & DS curriculum cover states that it is effective from AY 2026-2027 "to all the students of UG Programme". This wording is broader than a simple 2026-2027 admission-cohort rule. The current admission-year resolver maps the 2026-2027 cohort to the Revision 1 catalogue, but it does not infer that older cohorts automatically transition to it. Before supporting continuing students under Revision 1, obtain and review the applicable University transition/implementation instructions and reconcile the student's actual registered curriculum. Until then, retain the conservative fail-closed behavior and do not enable the Revision 1 catalogue for calculation solely from admission year.

### R2025 AI & DS Revision 1 curriculum delta audit

- The official R2025 Revision 1 AI & DS semester-summary PDF was checked against the extracted initial and Revision 1 catalogue rows for the published semester tables.
- The confirmed Semester I Makerspace change is: initial R2025 lists **ME25C04 Makerspace (2 credits)**; Revision 1 lists **ME25C16 Makerspace: Group A – Mechanical Engineering (1 credit)** and **EE25C11 Makerspace: Group B – EEE & ECE (1 credit)**. Both versions retain the same Semester I total of 23 credits.
- The extracted fixed semester-summary rows for Semesters II–VIII are identical between the two catalogue JSON files; Revision 1's fixed-row delta is limited to the Semester I Makerspace split.
- A regression test now pins this distinction so the two admission-year catalogues cannot silently collapse into one.
- This confirms catalogue transcription for the listed semester-summary rows only; it does not resolve the University-wide transition wording on the Revision 1 cover or independently audit every elective stream option.

### R2017 AI & DS elective-code spot check

- The five R2017 Professional Elective groups (PE-I through PE-V) were checked against the official AI & DS syllabus elective tables (printed pages 5–6).
- The integrity test now asserts the exact five course codes in each PE group, not only the option count and uniqueness.
- The exact code sets for all 24 OE-I and 26 OE-II options are now pinned against the official Open Electives PDF. College-specific offerings and the student's actual registration remain open checks. The R2017 catalogue remains disabled.

### R2021 AI & DS semester-table audit

- Re-opened the official revised affiliated-college AI & DS PDF and compared the fixed course-code/credit rows across Semesters I–VIII against the extracted catalogue.
- Added a regression test that pins the exact coded course set and credit values in every semester, including fractional laboratory credits (1.5) and the 2-credit Semester V summer internship.
- The official PDF confirms Semester V total 22, Semester VI total 19, Semester VII/VIII totals 14 and 10, and the internship swap note. The extracted rows preserve the source course credits; NCC entries remain zero-contribution rows because the source explicitly excludes their grades from CGPA and the programme-credit total.
- Clarified the R2021 catalogue admission-year metadata to 2021–2024. This is the ordinary cohort mapping only; readmission, transfer and special University orders still require individual checks.
- This audit covers fixed semester-table codes and credits. It does not complete institution-specific open-elective verification or special academic-case policy validation. The R2021 catalogue remains disabled.

### R2025 AI & DS semester-table audit

- Compared the initial R2025 and Revision 1 semester-summary tables against the official Anna University PDFs.
- Added exact course-code and credit assertions for the coded entries in Semesters I–IV for both curriculum versions.
- The existing revision-delta test verifies the Semester I Makerspace split; all other extracted fixed rows remain identical between the two JSON catalogues.
- Semesters V–VIII contain several title-only courses and elective slots without published course codes in the summary tables. They remain explicitly non-matchable by exact course code and cannot be used to infer a transcript course code.
- This verifies the transcribed summary rows and credit values; stream-level Programme Elective options and individual student elective registrations remain separate verification work. Both R2025 catalogues remain disabled.

### R2017 AI & DS fixed-course table audit

- Compared the fixed coded courses and credit values in Semesters I–VIII against the official R2017 AI & DS curriculum tables (printed pages 3–7).
- Added exact code-to-credit regression assertions for every fixed coded semester entry, including the 1-credit HS8381 and 10-credit AD8811 project.
- Professional Elective I–V option codes are separately pinned by the earlier PE-group audit. The semester IV/V/VI/VII/VIII elective slots remain code-less until a student's actual elective registration is available.
- This verifies the fixed semester-summary rows and listed PE option codes, not local college elective offerings, all open-elective alternatives, or the special skill-course replacement route. The R2017 catalogue remains disabled.

### R2017 AI & DS open-elective table audit

- Compared all 24 OE-I and 26 OE-II course codes against the official R2017 AI & DS Open Electives PDF (Semester V and Semester VII tables).
- Added exact set-equality regression tests for both groups, with a specific credit assertion for OEC753 Signals and Systems (4 credits); all other listed options carry 3 credits.
- This verifies the University-published option list, not whether a specific affiliated college offered a course in a given semester or whether an individual student registered it. Those must be checked against the student's actual transcript/college offering. The R2017 catalogue remains disabled.

### R2021 AI & DS professional/management elective audit

- The official revised R2021 AI & DS syllabus lists the PE verticals for AI&DS I/II and cross-programme verticals. The extracted catalogue contains the 46 distinct course codes appearing across those overlapping verticals; exact-set and 3-credit tests now pin this list.
- The six Management Elective codes (GE3751–GE3755 and GE3792) are also pinned against the official table.
- The PDF's Open Elective I–IV slots are selected from offerings by other programmes; no AI&DS-only open-elective code list is implied. Actual institution/semester offering and student registration remain transcript-level checks.
- This closes the published R2021 PE/management code-list transcription audit, but not college-specific availability or the full calculation-policy approval. R2021 remains disabled.

### Grade-point table and denominator-policy audit

- Rechecked the official R2017, R2021 and R2025 affiliated UG regulation grade tables.
- Confirmed the key distinction: R2017 B = 6; R2021 B = 6; R2025 B = 6.5. R2025 also includes C+ = 6, while R2017/R2021 use C = 5.
- Added exact regression assertions for every grade-point mapping and the configured excluded-grade versus zero-point-grade sets.
- Official policy interpretation retained: R2017 RA is excluded while W is a zero-point grade; R2021 U is excluded while WD is a zero-point grade; R2025 U/SA/WC are zero-point grades and are not explicitly excluded in Clause 21. This is a clause-based implementation interpretation; all rulesets remain disabled pending full special-case approval.

### GPA eligibility correction for curriculum elective/SD slots (2026-12-20)

- A deeper read of R2025 Clauses 17.14–17.16, 17.15 and 21.2/21.4 shows that curriculum Industry Oriented Courses, Skill Development courses, Self-Learning, Foreign Language and registered PE/OE courses are curriculum courses with evaluation/grades; they are not automatically excluded from GPA merely because the semester-summary table has no course code.
- R2025 Clause 17.14 requires two curriculum IOCs; Clause 17.15 defines one SLC in the programme and its grade conversion; Clause 17.16 describes SD evaluation. Clause 21.2 uses registered courses, while Clause 21.4 excludes additional non-mandatory courses. Value Added courses are separately excluded under Clause 17.19(xi).
- R2021 PE/OE slots are also curricular elective slots; once a student registers an actual eligible option, the course contributes under the R2021 GPA policy. Mandatory non-credit and NCC exclusions remain distinct.
- Corrected all elective_slot rows in the R2017/R2021/R2025 catalogues to eligible_for_gpa: true; the actual course code/registration is still required for exact matching. This does not invent a course code or enable calculations.
- Added a regression test requiring every curricular elective slot to remain GPA-eligible. The catalogue gates remain disabled pending transcript-specific course identification and remaining special-case validation.

### Catalogue verification-status semantics

- Catalogue metadata now separates `source_verified` / `source_verification_status` from `calculation_approval_status` and `enabled_for_calculation`.
- A course-code lookup can therefore report that its published code/credit row is source-checked while also stating that the catalogue is not approved for official GPA/CGPA use. The legacy `verified` lookup field now aliases source verification; `calculation_approved` and `usable_for_calculation` report the separate approval gate.
- This distinction is important for R2017: its fixed course and PE/OE code-credit rows have been checked against official PDFs, but institution-specific availability and special skill-course policy remain unresolved, so calculation remains disabled.
- The deterministic calculator now rejects grade-point values outside the Anna University 0–10 scale, in addition to non-finite and negative values; a regression test protects the upper bound.

### R2025 Revision 1 transition evidence review (2026-12-20)

- Checked the Anna University Centre for Academic Courses circular dated 11 September 2026, referring to the 34th Academic Council (21 May 2026): https://cac.annauniv.edu/Guidelines-AI/Circular%20-%20Same%20Regulations.pdf.
- The circular is a limited permission for students affected by a regulation change who have not completed only their final-year project; it permits that project to be completed under the same regulations applicable to their respective programme and applies to University Departments and affiliated non-autonomous institutions.
- This is evidence that certain continuing students remain under their respective regulations for final-year project completion, but it is not a general order explaining how R2025 Revision 1 applies to all continuing cohorts.
- The CAC website continues to list R2017, R2021 and R2025 regulations for affiliated full-time B.E./B.Tech. programmes and lists R2025 Revision curriculum separately. Keep the admission-cohort resolver conservative; do not automatically switch R2017/R2021 students or infer the R2025 Revision 1 transition for 2025–26 students without a specific University/college order.


## Institution-specific elective safety gate (2026-12-20)

University syllabus elective options are not evidence that an affiliated college actually offered the option or that a particular student registered it. Course verification now rejects elective options unless both `institution_offering_verified` and `student_registration_verified` are explicitly true on the trusted catalogue record. Catalogue lookup exposes both fields and sets `institution_validation_required` for elective options. The central syllabus catalogue does not set either field, so elective options remain review-only and cannot pass course verification by inference. These fields must be populated only from approved institution-level offering records and the student's official registration/transcript evidence. The overall calculation gates remain disabled.


## Source-verified grade-sheet GPA policy audit (2026-12-22)

This section separates (a) symbols explicitly excluded by the GPA clause, (b) symbols that appear only on the result sheet and therefore are not valid grade-sheet GPA inputs, and (c) zero-point grades that remain in the denominator. These categories must not be collapsed into one rule.

| Ruleset | Explicit GPA exclusion | Result-sheet-only symbol | Zero-point grade-sheet symbol(s) | Primary source |
|---|---|---|---|---|
| R2017 affiliated UG | RA | SA | W | Official Regulations 2017, pp. 17–18, Clause 15 and grade-sheet GPA/CGPA text |
| R2021 affiliated UG | U | SA | WD | Official Regulations 2021, pp. 25–27, Clauses 15.1 and 15.5 |
| R2025 affiliated UG | None stated in Clause 21 | None designated as result-sheet-only in the reviewed grade table | U, SA, WC | Official Academic Regulations 2025, pp. 43–44, Clauses 20.1–20.2 and 21.2–21.6 |

- R2017 Clause 15 states that RA and W appear in the marksheet and result sheet, while SA appears only in the result sheet. RA is explicitly excluded from GPA/CGPA; W has zero grade points. SA is represented separately as a result-sheet-only symbol and rejected as a grade-sheet GPA input.
- R2021 Clause 15.1 states that SA appears only in the result sheet; U is explicitly excluded by Clause 15.5. WD has zero grade points. SA is represented separately and rejected as a grade-sheet GPA input.
- R2025 Table 13 assigns zero points to U, SA and WC. Clause 21.2 calculates GPA over registered courses; Clause 21.4 excludes additional courses not mandatory for the degree; Clauses 21.5–21.6 add Honours/Minor courses only after successful completion. No blanket exclusion for U/SA/WC is stated in Clause 21.
- The calculator rejects SA as an input for R2017/R2021 because the official regulations say it appears only on the result sheet. This is a fail-closed validation rule, not a change to Anna University's published grade table.

### R2017 Value Added Course denominator ambiguity

R2017 Clause 4.7 says Value Added Course credits are over and above the programme's total credit requirement. Clause 15.3 places successful one-credit Value Added Course grades on the marksheet. The grade-sheet GPA/CGPA text covers all courses enrolled and expressly excludes RA grades only. The source-based default interpretation is therefore that a successfully completed, approved Value Added Course contributes when its actual course, credit and grade-sheet entry are verified. It remains a manual-review case because the central AI & DS curriculum does not provide a fixed universal code list; the college-approved offering, student registration, credit and marksheet row must be checked.

Official source: https://cac.annauniv.edu/aidetails/reg/2017/Approved%20R2017/UG%20Programme%20-%20Academic%20Regulations%202017.pdf

Official R2021 source: https://cac.annauniv.edu/aidetails/reg/Approved%20R2021/Undergraduate%20Programme%20-%20Academic%20Regulations%202021.pdf

Official R2025 source: https://cac.annauniv.edu/aidetails/reg/R2025/ACADEMIC%20REGULATIONS%202025%29.pdf


## Cohort and curriculum-revision applicability audit (2026-12-22)

| Admission / curriculum period | Source rule | AURA mapping status |
|---|---|---|
| AY 2017–2018 through AY 2020–2021 | R2017 Clause 1 applies to affiliated non-autonomous B.E./B.Tech. programmes from AY 2017–2018. | Map ordinary full-time affiliated cohorts to R2017, subject to amendments and individual academic history. |
| AY 2020–2021 specifically | No separate R2020 regulation was located. R2017 Clause 1 covers the base cohort. R2021 Clause 4.10 separately permits students admitted in 2020 to register for Honours/Minor under a transitional 7.50 CGPA-through-Semester-V condition; this does not replace the R2017 base curriculum. | AU_R2020_UG_UNVERIFIED remains a cohort alias only and maps to AU_R2017_UG. Apply the R2021 Honours/Minor add-on only when the 2020 cohort and its individual registration/eligibility records are verified. |
| AY 2021–2022 onward, before R2025 | R2021 Clause 1 applies from AY 2021–2022 to B.E./B.Tech. programmes at non-autonomous affiliated colleges. | Ordinary cohort mapping is R2021; readmission, transfer and special orders require individual review. |
| AY 2025–2026 | R2025 Clause 2.1 applies to students admitted from AY 2025–2026 in affiliated non-autonomous UG B.E./B.Tech. programmes. | Initial R2025 AI & DS curriculum is maintained as a distinct catalogue. |
| R2025 Revision 1 AI & DS | The official AI & DS Revision 1 curriculum cover states: “with effect from the AY 2026–27 to all the students of UG Programme”. | The wording is broader than a new-admission-only rule. No general transition order explaining every continuing cohort was located. Do not silently remap a student's earlier semesters to Revision 1; retain manual transition review until the University/college record identifies the applicable curriculum. |

### Applicable amendments and scope boundaries

- R2017: dropped-course grade-point treatment under Clause 4.11 and skill-based PE/OE replacement remain explicit manual-review cases; the calculation engine must not approximate these adjustments. The official CAC notification 1645/AU/CAC/R-2017/2020 dated 30 September 2020 updates Clause 14.2 for the 2017–2018 and 2018–2019 admission cohorts; it is not a new R2020 regulation: https://cac.annauniv.edu/Annoucement/AI/Notification%20-%20R-2017%20%28AI%29%20-%20Clause%2014.2.pdf. The University-authored letter 3639/AU/CAC/Reg/2021 dated 22 September 2021 amends selected R2017 clauses for non-autonomous affiliated colleges and states that the amendments should be followed henceforth. This is an amendment set, not a replacement grade-point table. Mirrored copy: https://jit.ac.in/files/coe/notifications/2021/2021-10-01---Letter%20Amendments%20-%20R-2017.pdf
- R2021: the official CAC amendment index lists 28th and 30th Academic Council amendments. The 28th AC amendment (approved 12 August 2022) changes professional electives to verticals, replaces audit courses with mandatory courses, and updates Honours/Minor rules: https://cac.annauniv.edu/aidetails/ammend/28th%20AC/01.%20UG%20Amendments%202021%20-%2019.11.2022.pdf. The 30th AC amendment (approved 27 July 2023) revises Value Added Courses, off-campus/credit transfer, grade-sheet treatment and grading rules: https://cac.annauniv.edu/aidetails/ammend/30th%20AC/01.%20UG%20Amendments%20R2021-16.10.2023.pdf. The AI & DS catalogue uses the revised syllabus and its 27-07-2023 PE vertical changes. The R2021 calculation registry now applies the revised Clause 15.5: U is excluded, while additional-course CGPA treatment is governed by the amended Hons/Minor clauses.
- R2025 initial regulation: https://cac.annauniv.edu/aidetails/reg/R2025/ACADEMIC%20REGULATIONS%202025%29.pdf
- R2025 Revision 1 AI & DS curriculum: https://cac.annauniv.edu/aidetails/afug_2025_fu%20-%20revision/CSIE/B.Tech.%20AI%20and%20DS.pdf
- The 11 September 2026 circular on completion of final-year project under the same regulations is a limited project-completion permission; it is not a general R2025 Revision 1 cohort-transition order: https://cac.annauniv.edu/Guidelines-AI/Circular%20-%20Same%20Regulations.pdf
- R2019 University Department regulations are a separate institutional pathway. Autonomous colleges are excluded from this affiliated-college ruleset. Lateral entry, B.Sc. entry, transfer, readmission, break-of-study, and individual equivalence orders require student-specific evidence.

### Calculation gate

The cohort resolver may return a candidate ruleset and catalogue for review, but this does not establish transcript completeness, institution-specific offering, or official CGPA eligibility. All regulation and catalogue calculation gates remain disabled.


### R2025 zero-credit row completeness

The semester-I “NCC / NSS / NSO / YRC” line appears in both official AI & DS curriculum PDFs with no course code and no credit value. It is recorded as a zero-credit co-curricular row, not as a credit-bearing course. This preserves the source line while excluding it from GPA/CGPA.


## Grading and conversion policy audit (2026-12-22)

| Ruleset | Published grading system | GPA-relevant rule |
|---|---|---|
| R2017 | Absolute marks-to-letter-grade conversion under Clause 15.1. | Grade table O/A+/A/B+/B; RA excluded, SA result-sheet-only, W zero-point grade-sheet row. |
| R2021 | Relative grading when more than 30 students pass a course; absolute grading when 30 or fewer pass. Project Work, Internship and Laboratory courses always use absolute grading (30th AC amendment, Clause 15.1.2). | The 30th AC amendment changes the grade-sheet GPA exclusion from RA to U; SA is result-sheet-only; WD is zero-point. |
| R2025 | Absolute grading for all course categories under Clause 20.2. | Regular marks ranges are Table 14; NPTEL/SWAYAM use separate Table 15 ranges. SLC/Off Campus grade-point conversion uses a 10-point scale and .50 rounds upward. |

R2025 grade points are S=10, A+=9, A=8, B+=7, B=6.5, C+=6, C=5, U=0, SA=0 and WC=0. The R2025 NPTEL/SWAYAM marks thresholds differ from the regular Table 14 thresholds, so transferred grades cannot be mapped using the ordinary course table. Off Campus and Self-Learning conversions require source certificate and approval evidence.

Official sources:
- R2017 Regulations, Clause 15.1: https://cac.annauniv.edu/aidetails/reg/2017/Approved%20R2017/UG%20Programme%20-%20Academic%20Regulations%202017.pdf
- R2021 30th AC amendment, Clause 15.1.2 and Clause 15.5: https://cac.annauniv.edu/aidetails/ammend/30th%20AC/01.%20UG%20Amendments%20R2021-16.10.2023.pdf
- R2025 Regulations, Clauses 17.18–17.19 and 20.1–21.10: https://cac.annauniv.edu/aidetails/reg/R2025/ACADEMIC%20REGULATIONS%202025%29.pdf


## Elective replacement and additional-course policy audit (2026-12-22)

- R2017 Clause 4.11 and R2021 Clause 4.12 permit up to six skill-based credits to replace PE/OE slots. One two-credit skill course does not replace a PE/OE. Two courses/four credits replace one three-credit PE/OE; the dropped course grade point is calculated as (2 × higher skill-course grade point + 1 × lower skill-course grade point) / 3. Three courses/six credits replace two three-credit PE/OE courses; each dropped-course grade point is the average of the three skill-course grade points. Failed skill-based courses are not recorded; if a PE/OE was dropped in anticipation of passing, it must be re-registered if the skill credits were not earned. Mixed 1-credit/2-credit patterns outside the published table remain manual review.
- R2021 amended Clauses 4.10(6)–(7): if a student opts out of Honours/Minor after completing additional courses, qualifying courses may substitute required PE/OE slots. Where more courses are completed than required, higher grades are considered and excess courses are excluded from CGPA.
- R2025 Clauses 19.7–19.8 provide Minor opt-out/OE substitution and higher-grade selection when excess OEs are completed. This is not equivalent to simply counting every additional course.
- These cases are now explicit manual-review case types. The weighted-average engine does not approximate dropped-course grade points or choose substitute electives automatically.


The R2021 Clause 4.10 transitional provision for students admitted in 2020 is a narrow Honours/Minor add-on. It does not make the whole 2020 cohort an R2021 curriculum cohort. A 2020 entrant's ordinary AI & DS semester catalogue remains R2017 unless a separate University/college order establishes otherwise.


R2025 Honours/Minor eligibility is also source-pinned: 18 additional credits; a 7.0 CGPA across Semesters III and IV; the standard-entry no-arrear-history condition; and the separate Clause 4.2/4.3 lateral/B.Sc. entry condition. Honours additionally requires an 8.50 CGPA and no arrear history for award. Only one of Honours or Minor may be pursued.


R2021 amended Clause 4.8 permits up to three off-campus courses across physical/online/hybrid modes. The NPTEL/SWAYAM transfer table assigns 1/2/3/4 credits for 4/8/12/16-week courses and maps marks O=90–100, A+=80–89, A=70–79, B+=60–69, B=50–59, C=40–49. These ranges differ from the regular R2021 grade table. Honours/Minor pathways may include up to six SWAYAM-NPTEL credits under the amendment. These transfers remain manual review because approval and transcript/credit evidence are required.


Value Added Course policy is regulation-specific. R2017 permits at most two one-credit courses or one two-credit course; the approved course and its marksheet row are manual-review evidence, with a provisional GPA/CGPA inclusion interpretation from Clause 15.3 and the all-courses grade-sheet wording. R2021 treats approved Value Added Courses as additional courses outside the curricular GPA/CGPA set under amended Clause 15.5. R2025 explicitly excludes Value Added Course credits from CGPA under Clause 17.19(xi).


## Stage 3 internal source-audit closure snapshot (2026-12-22)

The internal regulation/curriculum transcription and policy audit now covers:

| Catalogue | Published course rows | Coded rows | Code-less rows | Programme credits |
|---|---:|---:|---:|---:|
| R2017 AI & DS | 61 | 54 | 7 | 183 |
| R2021 AI & DS revised syllabus | 116 | 100 | 16 | 163 |
| R2025 initial AI & DS | 62 | 33 | 29 | 167 |
| R2025 Revision 1 AI & DS | 63 | 34 | 29 | 167 |

R2017 PE/OE code lists, R2021 PE/Management code lists, R2025's 30 title-only PE options across six streams, zero-credit co-curricular row, and six conditional Honours/Minor pathway groups are represented with source provenance. R2025 additional-course alternatives contain 15 title-only option rows across Semesters V–VII and remain separate from the 167-credit base programme totals.

Regulation policy metadata now distinguishes grade-sheet-only symbols, explicit GPA exclusions, zero-point grades, absolute/relative grading, NPTEL/SWAYAM mappings, online/off-campus credit transfer, Value Added Courses, skill-based PE/OE replacement, dropped-course grade-point formulas, Honours/Minor eligibility, and additional-course substitution. Unsupported student-specific cases are routed to manual review.

**Stage 3 internal implementation status: source audit and catalogue coverage complete.** Remaining external evidence items are not silently guessed:
1. Anna University's general transition instructions for R2025 Revision 1's “all students” wording, beyond the limited final-year-project circular.
2. The repeated R2025 Semester V/VI Honours/Minor labels and repeated “Capstone Design Project - Level I” label; transcript course codes/University clarification are needed to identify distinct courses.
3. Institution-specific elective offerings, registrations, credit transfers and special academic histories for an individual student.

All rulesets and catalogues remain disabled for official GPA/CGPA calculation until independent academic review and student-specific verification are completed. Passing CI validates the software and source transcription tests; it does not constitute University approval.


R2025 Off Campus rules are recorded separately from the additional-course exclusion: Clause 10.11 permits up to three Off Campus courses, no more than two in a semester, and not in Semester VIII, with prior Director/CAC approval and no post-facto approval. NIRF top-25 institutions, QS top-500 foreign universities, approved research/industry partners and SWAYAM/NPTEL are listed routes. Clause 5.5(iii) assigns one credit per four weeks for SWAYAM/NPTEL. Off Campus and Self-Learning use Table 14; NPTEL/SWAYAM use Table 15. External grade-scale conversion and all transfer evidence remain manual review.
