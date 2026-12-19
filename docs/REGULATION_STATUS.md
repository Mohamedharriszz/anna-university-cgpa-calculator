# Regulation status and verified rule extraction

Scope: Anna University affiliated non-autonomous B.E./B.Tech. programmes. Autonomous colleges are outside this ruleset scope.

## R2017
Official source: https://cac.annauniv.edu/aidetails/reg/2017/Approved%20R2017/UG%20Programme%20-%20Academic%20Regulations%202017.pdf
- Applies to affiliated institutions from AY 2017–2018 (scope clause 1, PDF page 1).
- Clause 15.1, PDF page 17: O=10, A+=9, A=8, B+=7, B=6; RA/SA/W=0.
- Grade-sheet GPA/CGPA formula, PDF page 18: weighted sum of credits × grade points divided by acquired credits; RA grades excluded.
- Skill-based replacement of PE/OE courses has a special grade-point calculation (clause 4.11, PDF pages 5–7); not implemented yet.
- Rejoining students may be governed by regulations in force at rejoining (clause 18.3, PDF page 21).

## R2021
Official source: https://cac.annauniv.edu/aidetails/reg/Approved%20R2021/Undergraduate%20Programme%20-%20Academic%20Regulations%202021.pdf
- Applies from AY 2021–2022 to non-autonomous affiliated institutions (scope clause, PDF page 1).
- Clause 15.1, PDF page 25: O=10, A+=9, A=8, B+=7, B=6, C=5; U=0, SA=0, WD=0.
- Clause 15.5, PDF page 27: U grades excluded; additional courses excluded except qualifying Honours/Minor courses; weighted GPA/CGPA formula.
- Mandatory courses are not considered for CGPA (clause 4.9). Skill-based courses can replace PE/OE courses with special calculation (clause 4.12, PDF pages 10–12).
- Relative grading applies in specified cases; absolute grading applies to small cohorts and laboratory/project courses.

## R2025
Official source: https://cac.annauniv.edu/aidetails/reg/R2025/ACADEMIC%20REGULATIONS%202025%29.pdf
- Applies to affiliated non-autonomous UG B.E./B.Tech. students admitted from AY 2025–2026 (clause 2.1, PDF page 1).
- Clause 20.1, PDF page 43: S=10, A+=9, A=8, B+=7, B=6.5, C+=6, C=5, U=0, SA=0, WC=0.
- Clause 21.2 gives weighted GPA; clause 21.4 computes CGPA to two decimals and excludes additional courses not mandatory for degree; clauses 21.5–21.6 add qualifying Honours/Minor courses.
- Value Added Course credits are not considered for CGPA (clause 17.19(xi), PDF page 36). NPTEL/SWAYAM uses a distinct mark-range table (Table 15); ordinary grading uses Table 14.

## 2020 admission cohort
No standalone R2020 affiliated UG B.E./B.Tech. regulation has been confirmed. R2017 scope starts AY 2017–18 and R2021 scope starts AY 2021–22. Thus 2020–21 entrants are provisionally associated with R2017 unless readmission/rejoining transition applies; R2017 clause 18.3 says rejoining students follow the regulation in force at rejoining and may need bridge courses. Do not assign solely by year where rejoining history matters.

## Safety gate
Extracted grade maps are recorded in `backend/app/regulations/registry.json`, but all rulesets remain disabled. Special cases must be implemented and tested, amendments reconciled, and each programme catalogue audited before activation.
