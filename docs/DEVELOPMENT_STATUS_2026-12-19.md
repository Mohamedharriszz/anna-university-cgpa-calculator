# Development stage update — 2026-12-19

## Work completed in this development pass

1. **Regulation and catalogue verification foundation**
   - Added CI checks for catalogue source URL/page/section metadata, semester ranges, credits, duplicate course codes and GPA eligibility metadata.
   - Added reconciliation of extracted semester credit sums against the official semester totals stored for R2021, R2025 initial and R2025 Revision 1.
   - Recorded row counts and unresolved code-less title/elective entries in `AI_DS_CATALOGUE_AUDIT.md`.
   - Follow-up source-backed tests now pin R2017 fixed course codes/credits and PE/OE option sets, R2021 fixed course codes/credits and PE/management options, and R2025 initial/Revision 1 semester-table rows. This is a reproducible source transcription audit, not an independent second-person audit of every regulation clause or local college offering. Regulations remain disabled.

2. **Special academic cases**
   - Added an explicit fail-closed academic-case gate.
   - Only ordinary regular first attempts are accepted by the calculation path.
   - Arrear/repeat, revaluation, withdrawal, readmission, skill replacement, Honours/Minor, NCC and value-added cases are explicitly rejected for manual review.
   - Duplicate course-code rows are rejected.
   - Added `GET /api/v1/academic-cases` so the supported and blocked cases are discoverable.
   - This prevents unsafe calculations; it does not yet implement the academic policies for those cases.

3. **OCR evaluation**
   - Added `backend/tools/evaluate_ocr.py` for labelled JSONL datasets.
   - Reports exact-match accuracy for course code, grade and semester, missing predictions, and course-code character error rate.
   - Added synthetic unit tests and instructions.
   - No labelled real student-result corpus was available; real-world accuracy remains unknown.

4. **End-to-end validation**
   - Added a synthetic PDF upload → candidate extraction → catalogue lookup → calculation-lock test.
   - Added regulation-specific semester-credit reconciliation tests.
   - Added API tests for special-case rejection and capability discovery.
   - Existing official calculation gates remain closed.

5. **Frontend review report**
   - Added a print-friendly reviewed-extraction report.
   - Users can print it or use the browser's Save as PDF function after confirming every extracted row.
   - It is clearly a reviewed OCR extraction, not an official transcript or CGPA report.
   - Existing JSON export remains available.

## Additional work completed after the five workstreams

- Hardened course verification so semester evidence is mandatory whenever a course has a fixed or eligible semester in the catalogue.
- Rejected malformed catalogue semester values such as fractional numbers, booleans and out-of-range values.
- Resolved the 2020-2021 non-autonomous affiliated-college cohort mapping to R2017 using the official R2017 applicability clause and the 30th Academic Council minutes (VC 30.21). The registry retains this as a mapping record, not a standalone R2020 regulation.

## Explicitly not completed

- Independent second-person verification of all official regulation clauses and local college curriculum/offerings.
- R2025 Revision 1 transition applicability for continuing cohorts.
- Student-specific PE/OE registration, institution-specific elective availability, and R2017 skill-based PE/OE replacement policy implementation.
- Honours/Minor, internship, additional-course and other exceptional academic-policy implementation.
- Actual repeat/arrear and revaluation calculation logic.
- Live PaddleOCR model benchmarking and representative labelled result-document evaluation.
- Production frontend deployment or official calculation activation.

## Safety status

All official regulation and catalogue calculation switches remain disabled. Passing automated tests does not certify academic correctness. Do not enable calculation until the outstanding official source and student-specific policy audits are independently completed.


## Cohort resolver addition

A new `POST /api/v1/resolve-regulation` endpoint and resolver service map the supported full-time AI & DS non-autonomous affiliated-college admission cohorts to their regulation and curriculum candidate. The 2020-21 cohort maps to R2017; 2021-22 through 2024-25 map to R2021; 2025-26 maps to initial R2025; 2026-27 maps to R2025 Revision 1. Autonomous colleges and University Departments are explicitly excluded. Unknown years return unsupported. The endpoint always returns `calculation_enabled: false`; this is cohort identification only, not academic approval.

## API input hardening update (2026-12-20)

- Calculation API course credits now require a JSON numeric value; booleans and numeric strings are rejected before calculation, and non-finite values remain rejected.
- Semester input now uses strict integer validation, rejecting booleans, floats (including integral floats), and numeric strings rather than silently coercing them.
- The calculation request and course models reject unknown fields, including the private _exclude_from_gpa switch; only trusted server-side verification may determine GPA exclusion.
- Added API regression tests for these cases, including an oversized integer credit payload. Official calculation gates remain disabled.

## Frontend regulation-resolution update (2026-12-20)

- The upload/review page now asks for admission academic year and institution type before enabling course-catalogue lookup.
- It calls the cohort-resolution API and locks the catalogue selector to the returned AI & DS curriculum mapping. Autonomous colleges and University Departments are rejected by the resolver.
- The page warns that lateral entry, readmission, transfers and special University orders require manual review, and that the R2025 Revision 1 transition wording remains unresolved for continuing cohorts.
- Calculation remains visibly locked. CI now extracts the inline frontend script and runs Node syntax validation before the backend test suite.
- The review table switches to stacked record cards on narrow screens, and a static regression test rejects duplicate HTML element IDs. The admission-year and institution-type controls require explicit selections before resolving.

## Calculation API semantics update (2026-12-20)

- Split semester GPA and cumulative CGPA into separate routes: POST /api/v1/calculate accepts courses from exactly one semester; POST /api/v1/calculate/cgpa accepts verified courses across multiple semesters and reports the weighted cumulative result.
- Both routes share the same regulation/catalogue gates, course provenance, semester, credit, grade and academic-case validation. Multi-semester payloads sent to the GPA route are rejected rather than mislabeled as GPA.
- The CGPA route remains locked while production regulation/catalogue gates are disabled.

## Scope and upload-boundary regression coverage (2026-12-20)

- Added exhaustive API regression coverage for every currently mapped admission cohort from AY 2017–18 through AY 2026–27, asserting that the resolver never enables calculation.
- Added explicit rejection tests for unsupported programme and institution types, and for frontend use without selecting both academic year and institution type.
- Added upload-boundary tests for empty and oversized files, unsupported extensions, corrupt PDFs, oversized image dimensions, and extreme PDF page dimensions. These exercise existing safety limits without downloading or extracting external datasets.

## Calculation correctness status (2026-12-20)

- The ordinary first-attempt deterministic GPA engine is covered for all three regulation grade tables, excluded versus zero-point denominator behaviour, credit-weighted CGPA aggregation, order invariance, half-up rounding, invalid/non-finite values and the Anna University 10-point grade scale.
- GPA and CGPA now have separate API routes. The GPA route accepts one semester only; the CGPA route groups verified courses across semesters and computes the credit-weighted cumulative result.
- These are implementation/test milestones, not production approval. All official registry and catalogue gates remain disabled; unsupported special cases continue to fail closed.

## Source-verification status semantics

- Catalogue lookup responses now report source verification separately from calculation approval. Source-checked course rows can be displayed with provenance while calculation remains locked.
- All four AI & DS catalogue versions now expose source-verification status and a separate not-approved calculation status. The R2017 catalogue is source-checked for its fixed coded rows and published PE/OE option sets; local offering and special-policy checks remain open.

## Overall project stage checklist (2026-12-20)

- [x] Stage 0 — Requirements and architecture.
- [x] Stage 1 — Regulation and data foundation for the supported AI & DS cohorts.
- [x] Stage 2 — Ordinary first-attempt GPA/CGPA calculation logic and deterministic policy invariants; unsupported special cases remain blocked.
- [x] Stage 3 — Regulation and catalogue verification engineering is complete for the supported AI & DS scope: source-backed catalogue checks, cohort resolver, elective institution/registration evidence gates, and fail-closed handling of the unresolved R2025 Revision 1 transition. External University transition instructions and college-specific offering/registration records remain evidence prerequisites; no calculation gate is enabled.
- [x] Stage 4 — OCR evaluation framework is complete: synthetic live Tesseract smoke test, PaddleOCR adapter tests, strict privacy-safe labelled JSONL schema, field exact-match/CER evaluator, and deterministic regression suite. A representative consented student-result corpus is not available, so empirical marksheet accuracy and threshold calibration remain explicitly unclaimed.
- [x] Stage 5 — Backend/API hardening is complete for the current application scope: strict and normalised request schemas, finite numeric validation, streamed 50 MiB request ceiling, 12 MiB single-file and 48 MiB/8-file batch limits, bounded PDF/image processing, encrypted/corrupt document rejection, deterministic upload/PDF resource cleanup, partial-batch isolation, explicit error responses, academic-case and calculation readiness gates, and regression coverage. Production gateway rate limiting, timeouts, monitoring and operational abuse controls remain Stage 8 deployment prerequisites; no official calculation gate is enabled.
- [x] Stage 6 — Mobile-first frontend implementation and automated Chromium browser verification complete; physical Android-device validation remains outstanding.
- [ ] Stage 7 — End-to-end testing and release audit; batch OCR upload, partial-file failure reporting and submission-audit tests are covered, but full student-specific workflow validation remains.
- [ ] Stage 8 — Deployment and final handover; not started.

## Explicit first-attempt confirmation gate (2026-12-20)

- Calculation requests no longer default a course to a regular first attempt. Each course must explicitly submit academic_case=regular; omitted or null values are rejected for manual review.
- This prevents an arrear/repeat or otherwise exceptional course from being silently treated as an ordinary first attempt. Unsupported academic cases remain rejected even when explicitly declared.

## Conservative upload-set audit (2026-12-20)

- Single and batch OCR responses now include a submission_audit summary that detects duplicate normalized course codes, missing intermediate semester numbers, unresolved semester rows, missing course codes and empty extraction results.
- The mobile review screen displays these warnings after upload. A clean audit is still marked review_required; it does not prove that all required courses or semesters are present and does not approve a calculation.
- This is a conservative warning layer only. Full missing-course detection remains blocked until each student's actual curriculum/elective registration can be verified against a complete institution-specific catalogue.

## Catalogue coverage API (2026-12-20)

- Added `GET /api/v1/catalogues/{catalogue_id}/coverage` for all four AI & DS catalogue versions.
- Reports coded/code-less course rows, unique fixed codes, per-semester row and credit totals, elective option-group counts, and missing source provenance.
- Endpoint is review-only and always returns `review_required: true`; it never approves calculation or claims institution-specific transcript completeness.
- Added service and API regression tests for all four catalogues and unknown catalogue IDs. Latest GitHub Actions CI passed: 192 tests, 1 non-blocking warning.

## OCR evaluation dataset guardrails (2026-12-20)

- The labelled JSONL evaluator now rejects unexpected top-level metadata (reducing accidental PII inclusion), unsupported field names, malformed prediction objects, empty expected labels, and invalid expected semester labels.
- Missing predictions remain valid and are counted as OCR misses; the evaluator does not coerce malformed expected semester values into valid labels.
- Added schema regression tests. Latest CI on the evaluator change passed: 199 tests, 1 non-blocking warning.
- Real-world Anna University OCR evaluation remains blocked on a consented, de-identified labelled result-sheet corpus; no accuracy claim is made.


## Backend/API hardening completion (2026-12-20)

- Added an ASGI request-body limit that checks both declared Content-Length and streamed body chunks, so requests without a declared length are also bounded at 50 MiB.
- Normalised course codes and grades at the API boundary and rejected whitespace-only identifiers. Ruleset identifiers now have explicit length bounds.
- Added deterministic cleanup for uploaded file handles and PDF reader/rendering resources, including early failure paths. Password-protected PDFs are rejected explicitly.
- Added regression tests for mixed-validity batch uploads, oversized files, unknown nested request fields, whitespace and normalisation, declared and streamed request limits, and encrypted PDFs.
- Added docs/API_SECURITY.md with enforced controls, error semantics, privacy boundaries and production gateway prerequisites.
- The official calculation gates remain disabled. Stage 5 completion is an engineering hardening milestone, not approval to calculate or deploy.


## Stage 6 frontend implementation update (2026-12-20)

- Added a complete AURA-branded responsive workspace for the Anna University AI & DS CGPA project, with a desktop navigation rail, horizontally scrollable mobile section navigation, five-step workflow, academic profile setup, multi-file upload, AI extraction status, editable human-review table, evidence panel, and explicit calculation-lock panel.
- Added drag-and-drop and mobile file-picker support, selected-file list, client-side upload limit prechecks, progress overview, responsive subject review cards, and live status feedback.
- Preserved the FastAPI endpoints and existing regulation resolver, catalogue lookup, OCR extraction, human-review checkbox, reviewed JSON export, and print-to-PDF flow.
- Preserved the privacy boundary: result files are not stored as student records. OCR remains a draft, and every row must be checked manually.
- Calculation remains visibly locked; no CGPA values or simulated student data are presented.
- Added docs/FRONTEND_DESIGN.md documenting the visual direction and ten design references (Linear, Stripe, Vercel, Notion, Raycast, Airbnb, Framer, Square UI, Shadcn Dashboard and Cloudflare's SaaS frontend skill).
- Stage 6 is complete on the implementation and automated-browser-validation scope. The first Chromium run exposed a real review-row rendering defect caused by chaining DOM `append()`; the frontend was corrected and regression-covered.
- Added `frontend/tests/test_browser.py` and GitHub Actions Chromium installation/execution. Four real Chromium browser tests pass: responsive viewport widths 360/390/768/1365, profile resolution, synthetic upload and candidate review, catalogue lookup, edit-invalidates-confirmation, reviewed JSON export, print gating, upload limits, drag/drop, keyboard focus, live status semantics, reduced-motion handling, and no page JavaScript exceptions.
- Latest complete CI: run #50541543489, successful. It reports 7 Chromium browser tests passed and 213 backend tests passed (one non-blocking Starlette/httpx deprecation warning).
- Browser API responses are deterministic test fixtures; the browser tests do not claim live-backend OCR accuracy. TinyFish opened a public HTML preview but did not expose viewport/device emulation or console inspection; one preview report also returned element IDs inconsistent with the immutable GitHub source, so it was not used as a responsive acceptance result. Chromium mobile-device emulation is the verified substitute. Physical Android handset/browser testing remains outstanding. No Vercel preview is linked, and no production deployment was performed.
- Official calculation switches remain disabled. Stage 6 completion is a frontend engineering milestone, not approval to calculate or deploy.

## Stage 7 release audit expansion (2026-12-20)

- Added release-path regression tests for cumulative CGPA fail-closed behavior, unknown catalogue coverage, empty batch rejection, academic-case capability discovery, and the application-served frontend controls.
- Added `docs/STAGE_7_RELEASE_AUDIT.md` documenting the end-to-end release path, safety invariants, acceptance gates and outstanding non-automatable prerequisites.
- These are test and audit additions only. All calculation gates remain disabled; no production deployment or PR merge occurred.
- Stage 7 remains in progress until GitHub Actions validates the expanded suite on the exact new head commit.

## Stage 7 final verification (2026-12-20)

- Corrected one over-specific frontend smoke-test assertion to match the actual visible locked-state copy; no application behavior or safety control was weakened.
- GitHub Actions Backend CI run #277 (50542206010) passed on commit 43a37987e33ac873f12813cef4489290d1802e94.
- Chromium browser suite: 7 passed. Backend suite: 218 passed, 1 non-blocking Starlette/httpx deprecation warning.
- Python compilation and frontend JavaScript validation passed.
- Stage 7 automated end-to-end and release-audit acceptance is complete within the documented synthetic-test scope.
- Outstanding pre-production gates remain: independent regulation/policy approval, representative labelled OCR evaluation, production gateway controls, and physical Android handset verification. Calculation remains disabled; no merge or production deployment.

## Stage 8 deployment preparation (2026-12-20)

- Began deployment-readiness review without provisioning or exposing a public service.
- Confirmed the repository contains a Python 3.12 Dockerfile with Tesseract and the FastAPI-served frontend; /health is the current health probe.
- Added docs/STAGE_8_DEPLOYMENT_READINESS.md with the container verification plan, operational controls, data-protection checks, academic approval gates and explicit deployment boundary.
- Public deployment remains blocked: gateway rate limiting/timeouts/monitoring, OCR resource isolation, independent regulation approval, representative labelled OCR evaluation, privacy/retention review and physical Android verification remain outstanding.
- No paid resource, hosting service, deployment, calculation activation or PR merge has been performed.

## Stage 8 container CI verification (2026-12-20)

- Added Docker image build validation to the GitHub Actions workflow; image is built in CI and is not published.
- Backend CI run #281 (50542412973) passed on commit 4e1a06c2f3f5044355ad828367ec744bfa73ed60.
- Container build passed; Chromium 7 passed; backend 218 passed with one non-blocking Starlette/httpx deprecation warning; Python compile and JavaScript syntax checks passed.
- Stage 8 remains in deployment-preparation scope. No public hosting, paid resource, image publication or production deployment has occurred. Operational and academic approval gates remain outstanding.

## Stage 8 container runtime smoke test (2026-12-20)

- Runtime validation exposed a Docker frontend path mismatch; corrected the Dockerfile to copy the frontend to the path resolved by FastAPI inside the image.
- Added CI runtime smoke testing for container startup, GET /health and the AURA frontend route.
- Backend CI run #286 (50542885303) passed on commit d57c293b7d87526748272c8e47b2075f0da7aa1e. Container build and runtime smoke test passed; Chromium 7 passed; backend 218 passed with one non-blocking Starlette/httpx deprecation warning.
- This is a basic container startup/routing check, not production load/security validation. Public deployment remains blocked pending the Stage 8 operational and academic gates.
