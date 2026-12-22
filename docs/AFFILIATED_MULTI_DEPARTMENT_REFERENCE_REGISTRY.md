# Affiliated-college multi-department reference registry — Stage 1 design

## 1. Product scope

AURA's supported target is full-time undergraduate B.E./B.Tech. programmes in Anna University affiliated, non-autonomous colleges.

Autonomous colleges and Anna University University Departments are explicitly out of calculation scope. Their institution categories must remain distinguishable in the data model and onboarding so that their rules can never silently fall through to the affiliated-college pathway.

## 2. Existing repository baseline (audited 2026-12-22)

- The live product implementation and current README are scoped to B.E./B.Tech. AI & DS in affiliated non-autonomous colleges.
- Separate AI & DS catalogue files exist for R2017, R2021, R2025 initial (2025-26) and R2025 Revision 1 (2026-27).
- The regulation registry also contains a separate R2019 University Department entry; it is not a supported affiliated-college calculation path.
- Catalogue source checks and calculation approval are deliberately separate.
- Catalogue coverage and provenance-gap reporting already exist.
- The calculation API is fail-closed and requires a verified course match, explicit regular first-attempt confirmation, and an approved complete ruleset/catalogue.
- The existing AI & DS catalogue files are not yet a university-wide, multi-department registry. Do not claim other departments are supported until their sources, course rows and tests are added.
- Existing R2017/R2021/R2025 catalogue data must not be overwritten or merged across regulation versions.

## 3. Registry entities

The next implementation should normalize the academic reference data into these linked entities (existing JSON catalogues may be migrated incrementally; no big-bang rewrite):

1. Institution scope
   - institution category: affiliated_non_autonomous | autonomous | university_department
   - supported flag and explicit reason
   - college identifier/name where a college-specific offering or order matters
2. Programme
   - degree, programme code, programme title, department/branch
   - study mode and duration
3. Regulation version
   - regulation identifier and revision
   - applicability start/end academic year
   - transition notes and source-backed applicability evidence
   - immutable version identity; amendments create a new version or amendment record
4. Curriculum version
   - programme + regulation + curriculum revision + effective cohort
   - semester and course/elective slot definitions
5. Course reference
   - normalized course code, title, semester, course category, source credit value, effective GPA credit value, eligibility and special treatment
6. Source provenance
   - issuing authority, official document title, canonical URL, document date/version
   - PDF page number (1-based) and optional printed page label
   - source excerpt or locator, retrieval/verification date, reviewer, verification status
   - checksum of the downloaded source document where practical

## 4. Required matching order

For each extracted transcript row:

1. Resolve institution scope. Reject unsupported categories; never infer autonomous or University Department rules.
2. Resolve admission academic year and the applicable regulation/version.
3. Resolve degree/programme/department.
4. Resolve the exact curriculum version and semester.
5. Match normalized course code within that exact programme + regulation + curriculum version.
6. Validate course title/category and any elective registration evidence where relevant.
7. Accept credits as verified only when the exact course mapping has approved source provenance.
8. Otherwise route to manual review. A median credit may be shown as a provisional suggestion only; it must never become verified or enter a verified calculation silently.

No cross-department or cross-regulation credit fallback is allowed.

## 5. Credit confidence states

- verified_exact: exact code, curriculum context and official source/page have been checked.
- provisional_median: statistical suggestion only; visibly labelled and excluded from verified calculation until accepted under an explicit provisional workflow.
- unresolved: no safe credit value; manual review required.
- verified_non_credit: official source explicitly defines the course as non-credit; preserve the course and result but apply the source-defined GPA treatment.

A positive estimated credit is not an official credit. Zero-credit mandatory courses must not receive a median fallback.

## 6. Calculation and audit invariants

- Every calculated course must resolve to one exact curriculum version and a source-backed credit rule.
- No OCR-provided credit is trusted.
- No unknown course is silently assigned credits.
- No regulation version is overwritten when a new revision arrives.
- Every credit decision must be traceable to document URL + page + course code + version.
- Preserve original OCR evidence and every manual correction as an auditable event.
- Preserve repeated attempts; attempt-selection rules are regulation-specific and must not be generalized across departments.
- Electives are resolved using the student's registered course and supported college offering, not by guessing from a slot title.
- If any mandatory academic context is missing or contradictory, fail closed and request review.

## 7. Coverage and onboarding

The student onboarding sequence should collect:
- admission academic year;
- institution category (only affiliated non-autonomous is currently supported);
- college;
- degree/programme;
- department/branch.

AURA should then display the matched regulation and curriculum with a clear coverage state:
- Verified reference;
- Partially verified — review required;
- Not yet supported.

The current supported scope must be explicit. Unsupported departments should not be offered as if their catalogues were complete.

## 8. Stage 1 audit findings and next work

Stage 1 baseline is complete at repository/documentation level. The next implementation sequence is:

1. Define and validate a machine-readable registry schema with provenance required on every verified course row.
2. Add schema/integrity tests for institution scope, immutable regulation versions, course uniqueness and source-page provenance.
3. Build a coverage inventory for each affiliated non-autonomous B.E./B.Tech. department and regulation from official Anna University sources.
4. Add one programme catalogue at a time, with independent source reconciliation and regression tests.
5. Extend onboarding and resolver only when a programme/regulation combination has sufficient verified reference coverage.
6. Keep calculation gates closed for incomplete programme catalogues.

## 9. Explicit non-goals for this stage

- No claim of university-wide department coverage yet.
- No enablement of official calculation APIs.
- No inferred credit mapping from similar course titles or other departments.
- No autonomous-college or University Department calculation support.
- No replacement of the existing AI & DS catalogues.
