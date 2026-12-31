# AURA Academic Calculation Verification Matrix

Status: LOCKED — specification and regression cases prepared; not approval to enable calculation.

Scope: Anna University affiliated, non-autonomous, full-time B.E./B.Tech. AI & DS. This matrix separates R2017, R2021 and R2025. Programme-specific curriculum metadata remains separate from regulation-level rules.

## Authoritative source register

| ID | Source | Scope | Evidence |
|---|---|---|---|
| REG-17 | Anna University CAC, UG Affiliated Institutions R2017 regulations | R2017 affiliated UG | https://cac.annauniv.edu/aidetails/reg/2017/00.%20UG%20%28Aff%29%20Reg%20%282017%29%20-%205.9.18.pdf |
| REG-21 | Anna University CAC, UG R2021 regulations | R2021 affiliated full-time UG | https://cac.annauniv.edu/aidetails/reg/UG%20R%202021.pdf |
| REG-25 | Anna University CAC, Academic Regulations 2025 (Affiliated) | Admissions 2025-26 onward, non-autonomous full-time UG | https://cac.annauniv.edu/aidetails/reg/R2025/ACADEMIC%20REGULATIONS%202025%29.pdf |
| CAC | Anna University Centre for Academic Courses | Current regulations, curricula and amendments | https://cac.annauniv.edu/ |

## Regulation-specific grade maps

| Regulation | Grades | Points | Notes |
|---|---|---|---|
| R2017 | O / A+ / A / B+ / B | 10 / 9 / 8 / 7 / 6 | Passing grades |
| R2017 | RA / SA / W | 0 | RA is explicitly excluded from GPA/CGPA; SA is result-sheet-only; W is a zero-point grade-sheet entry and must remain in the denominator |
| R2021 | O / A+ / A / B+ / B / C | 10 / 9 / 8 / 7 / 6 / 5 | Passing grades |
| R2021 | U / SA / WD | 0 | U is explicitly excluded from GPA/CGPA under the 30th AC amended rule; SA is result-sheet-only; WD is a zero-point grade-sheet entry |
| R2025 | S / A+ / A / B+ / B / C+ / C | 10 / 9 / 8 / 7 / 6.5 / 6 / 5 | Passing grades |
| R2025 | U / SA / WC | 0 | Clause 21 does not list these as exclusions; preserve zero-point registered-course treatment and do not alias legacy tokens |

R2025 ordinary-course grade scale must not be conflated with its separate NPTEL/SWAYAM scale. Course category is required to validate mark-to-grade thresholds.

## Weighting and exclusions

For eligible courses, compute sum(credits × grade_points) divided by sum(eligible credits). Keep full precision internally and apply regulation-specific output rounding only at the specified boundary. Never average semester GPAs to obtain CGPA.

R2025 clause 21.2 describes GPA over registered courses; clause 21.4 states CGPA to two decimal places and excludes successful additional courses that are not mandatory for the degree, except completed Honours/Minor pathways under clauses 21.5–21.6. R2017 excludes RA only (with SA result-sheet-only and W a zero-point grade-sheet entry); R2021's 30th Academic Council amendment excludes U (with SA result-sheet-only and WD a zero-point grade-sheet entry). R2025 has no explicit excluded-grade list in clause 21: U, SA and WC carry zero points and are not listed as GPA/CGPA exclusions. These distinctions must be encoded and regression-tested exactly; do not treat every zero-point grade as an excluded grade.

## Required test matrix

| ID | Area | Scenario | Expected invariant | Status |
|---|---|---|---|---|
| CALC-001 | Grade map | Every valid token per regulation | Exact points match that regulation only | Pending executable test |
| CALC-002 | Invalid grades | Unknown token, 0, O, U, RA, SA, W, WD, WC across regulations | Reject or manual-review unsupported token; never silently translate | Pending |
| CALC-003 | Weighted GPA | Two courses with unequal credits and grades | Sum(credit × point) / sum(eligible credits) | Pending |
| CALC-004 | Weighted CGPA | Multiple semesters with unequal semester credits | Aggregate course credit-points; not mean of semester GPAs | Pending |
| CALC-005 | Rounding | Values at rounding boundaries | Preserve exact internal value; output two decimals where regulation says so | Pending |
| CALC-006 | Zero credits | Mandatory non-credit / audit course | Never divide by zero; exclude where official curriculum says non-credit | Pending |
| CALC-007 | Malformed credits | Negative, zero, boolean, string, NaN, infinity | Reject closed | Pending |
| EXCL-001 | R2017 arrear | RA alongside passed courses | RA excluded from GPA/CGPA; attempt retained | Pending |
| EXCL-002 | R2021 arrear | RA alongside passed courses | RA excluded from GPA/CGPA; attempt retained | Pending |
| EXCL-003 | R2025 U | U alongside passed courses | Zero-point registered course under clause 21.2; do not apply R2017/R2021 exclusion policy | Pending |
| EXCL-004 | Attendance | SA grade | Preserve attendance-prevention status; never treat as pass | Pending |
| EXCL-005 | Withdrawal | R2017/R2021 W and R2025 WC | Preserve regulation-specific token and appearance/exclusion policy | Pending |
| EXCL-006 | Audit | Audit course on grade sheet | Exclude from GPA/CGPA as applicable; do not infer credits | Pending |
| EXCL-007 | Value-added | VAC / optional course | Exclude from CGPA where regulation specifies; retain display | Pending |
| EXCL-008 | Internship/NPTEL | Optional course or credit | Include only where approved curriculum and regulation permit | Pending |
| ATT-001 | First attempt | One successful attempt | Count one approved course outcome | Pending |
| ATT-002 | Arrear then pass | RA/U followed by later pass | Preserve both attempts; apply only the regulation's official cleared-course rule | Pending |
| ATT-003 | Multiple arrears | Multiple failed attempts before pass | No row deletion; resolve official final grade and credit acquisition once | Pending |
| ATT-004 | Same source duplicate | Same code/semester/outcome in one source | Collision hint only; never auto-delete | Implemented in review branch; CI pending |
| ATT-005 | Cross-session repeat | Same code across exam files or outcomes | Possible repeat-attempt hint; preserve chronology | Implemented in review branch; CI pending |
| REV-001 | Revaluation pending | Original result exists, revaluation unresolved | Block final calculation for affected course | Pending |
| REV-002 | Revaluation published | Official revised grade supersedes prior grade | Use verified final result; retain superseded evidence | Pending |
| REV-003 | Non-revaluable category | Continuous assessment / laboratory / EEC / SD where prohibited | Do not invent revaluation outcome | Pending |
| READ-001 | Same-regulation rejoin | Approved break and rejoin | Validate applicable curriculum and semester chronology | Pending |
| READ-002 | Regulation changed | Rejoin under new regulation/curriculum | Manual review until CAC-prescribed additions/exemptions verified | Pending |
| READ-003 | After maximum duration | Special permission / additional courses | Block until official CAC/COE order and mapping available | Pending |
| READ-004 | Lateral entry | Third-semester entry | Apply lateral-entry pathway; do not assume Semesters I–II | Pending |
| ELEC-001 | Required PE/OE | Curriculum-required elective | Include exact approved course and credit metadata only | Pending |
| ELEC-002 | Excess PE | More PE courses than required | Apply regulation-specific selection; R2025 clause 18.3(iv) selects higher grades where applicable | Pending |
| ELEC-003 | Honours | Completed Honours requirements | Include additional courses / Capstone only after eligibility proven | Pending |
| ELEC-004 | Minor | Completed Minor requirements | Include additional courses only after Minor completion verified | Pending |
| ELEC-005 | Honours opt-out | Partial coursework and opt-out | Apply substitution/drop provisions; do not double-count PE | Pending |
| ELEC-006 | Elective duplicate | Same course appears in multiple categories | Resolve by official curriculum and registration; reject ambiguous double-count | Pending |
| TRANS-001 | R2017 cohort | Admission-year resolver | R2017 catalogue and grading only | Pending |
| TRANS-002 | R2021 cohort | Admission-year resolver | R2021 catalogue and grading only | Pending |
| TRANS-003 | R2025 initial | Exact approved curriculum version | Match initial catalogue and applicable regulation | Pending |
| TRANS-004 | R2025 Revision 1 | Exact revised curriculum | Match Revision 1; never silently substitute initial version | Pending |
| TRANS-005 | Cross-regulation migration | Readmission / transition | Manual review and official equivalence/additional-course order | Pending |
| TRANS-006 | Unsupported cohort | No exact academic path | Fail closed; no GPA/CGPA output | Pending |
| PROV-001 | Missing course code | OCR code unresolved | Block exact catalogue match and final calculation | Pending |
| PROV-002 | Conflicting metadata | Code/title/credits disagree | Block; preserve evidence and require authoritative resolution | Pending |
| PROV-003 | OCR grade 0 | Candidate likely O | Preserve raw 0; candidate O pending visual review | Pending |
| PROV-004 | Incomplete history | Missing expected semesters/course rows | Provisional only; do not claim complete CGPA | Pending |

## Mandatory arithmetic fixtures

1. Weighted mean: 4-credit grade-point 10 and 1-credit grade-point 5 => GPA 9.00. Arithmetic test only, not grade-policy assertion.
2. Unequal semester sizes: 20 eligible credits at 8.00 and 10 eligible credits at 10.00 => combined CGPA 8.67, not 9.00.
3. Zero-credit rows never affect numerator or denominator; unknown credit is not silently assigned zero.

## Unlock gate

Calculation remains disabled until regulation-specific grade-point and exclusion tests pass for R2017, R2021, R2025 initial and Revision 1; exact AI & DS catalogue/path tests pass; arrear, revaluation, readmission, elective, Honours/Minor and transition cases have official evidence and executable regression tests; no unresolved metadata is used; manual OCR review is complete; and an independent academic reviewer confirms the applicable rules.

Software tests do not constitute Anna University approval or independent academic approval.
