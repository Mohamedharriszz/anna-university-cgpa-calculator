# Stage 7 — End-to-end testing and release audit

**Status:** Automated Stage 7 acceptance passed on 2026-12-20. This is an engineering release audit, not approval to activate official calculation or deploy.  
**Scope:** Synthetic fixtures only. No real student result data, official calculation activation, PR merge or production deployment.

## Verified release path

The release smoke suite exercises the application through its FastAPI test client:

1. Health endpoint and AURA frontend route are reachable.
2. Admission cohort and institution type resolve to the expected regulation/curriculum candidate.
3. Catalogue listing and course lookup expose source provenance separately from calculation approval.
4. A synthetic PDF is uploaded alongside an unsupported file; successful extraction remains visible and the failed file is reported independently.
5. Upload responses remain explicitly review-required and include a conservative submission audit.
6. GPA and cumulative CGPA requests remain blocked by the disabled official regulation/catalogue readiness gates.

## Additional Stage 7 regression coverage

- Cumulative CGPA fail-closed behavior across two semesters.
- Unknown catalogue coverage returns a controlled 404.
- Empty batch submission is rejected.
- Academic-case discovery exposes only regular first attempt as supported and lists exceptional cases for manual review.
- The application-served frontend contains the admission-year, institution-type, upload, review and calculation-lock controls.
- Existing Stage 5 tests continue to cover request-size and file-size boundaries, encrypted/corrupt/unsupported files, strict request schemas and partial-batch isolation.
- Existing Stage 6 Chromium tests cover the deterministic UI workflow, review confirmation invalidation, export/print gating, responsive layouts and mobile emulation.

## Release gate audit

| Gate | Result | Evidence / limitation |
|---|---|---|
| API health and frontend route | Covered | Synthetic FastAPI test client |
| Cohort resolution | Covered | Supported and unsupported institution cases |
| Catalogue provenance | Covered | Source verification distinct from calculation approval |
| PDF extraction and partial batch failure | Covered | Generated synthetic PDF plus unsupported file |
| Submission audit | Covered | Duplicate, gap, unresolved and empty-candidate tests |
| Human-review boundary | Covered | OCR remains draft; review/export flow requires user confirmation |
| GPA calculation lock | Covered | Explicit regular first-attempt request still returns 422 |
| CGPA calculation lock | Covered | Multi-semester request still returns 422 |
| Upload/security limits | Covered | Stage 5 API hardening regression suite |
| Browser workflow | Covered with fixtures | Chromium tests stub API responses; not a live OCR accuracy benchmark |
| Physical Android device | Not verified | Requires testing on the user's actual handset/browser |
| Independent regulation/policy audit | Outstanding | Required before any official calculation approval |
| Production gateway controls | Outstanding | Rate limiting, request timeouts, connection limits, monitoring and abuse alerts |
| Production deployment | Not performed | Explicit approval required |

## Safety invariants

- All official regulation and catalogue calculation switches remain disabled.
- Cohort resolution and source-verified catalogue rows are not academic approval.
- OCR candidates and submission-audit warnings are not proof of transcript completeness.
- Credits are not accepted from OCR as trusted calculation input.
- Exceptional academic cases remain blocked for manual review.
- No student result upload is persisted as a student record.
- No production deployment or PR merge is performed as part of this stage.

## Final CI evidence

- Workflow: Backend CI, run #277 (`50542206010`).
- Head commit: `43a37987e33ac873f12813cef4489290d1802e94`.
- Workflow conclusion: **success**.
- Chromium browser suite: **7 passed**.
- Backend suite: **218 passed, 1 non-blocking Starlette/httpx deprecation warning**.
- Python compilation and frontend JavaScript validation: passed.
- An initial test assertion expected wording not present in the actual frontend. The test was corrected to assert the real locked-state copy (`Accuracy before a number.` and `LOCKED`); application behavior was not changed.

## Stage 7 acceptance result

Stage 7 automated end-to-end and release-audit acceptance is **complete** for the current test scope. The following remain explicit Stage 8 / pre-production gates: independent regulation and policy approval, representative labelled OCR evaluation, production gateway controls (rate limiting, timeouts, connection limits and monitoring), and physical Android handset validation. These gaps do not justify enabling official calculation. Any CI regression must be fixed without weakening calculation, privacy or upload safeguards.
