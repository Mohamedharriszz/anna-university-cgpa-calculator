# Development status — AURA Anna University CGPA Calculator

Last verified: 2026-12-22

## Live deployment

- Frontend: https://anna-university-cgpa-calculator-blond.vercel.app/
- Backend: https://anna-university-cgpa-api.onrender.com
- Backend health: `/health` returned `{"status":"ok","service":"anna-university-cgpa-calculator","version":"0.6.0"}`.
- Vercel is deployed through the direct source-file workflow; the project is intentionally not GitHub-linked. The deployed frontend's `/api/:path*` rewrite reaches the Render backend.
- The separate Operational Genius project was not modified.

## Stage 1–2 — Foundation and scope

- Repository and independent AURA project structure are established.
- Current academic scope is full-time B.E./B.Tech. Artificial Intelligence and Data Science in Anna University affiliated non-autonomous colleges.
- Autonomous-college and University Department cases are not inferred into this scope.

## Stage 3 — Regulation and curriculum evidence

- R2017, R2021, R2025 initial and R2025 Revision 1 AI & DS catalogues are represented separately.
- Fixed published course-code/credit rows and listed elective code sets have source-backed regression checks.
- The 2020–2021 affiliated non-autonomous cohort maps to R2017; there is no separately approved R2020 ruleset.
- R2019 is a separate University Department regulation and is not the default for affiliated colleges.
- R2025 Revision 1 transition applicability for continuing cohorts remains subject to student-specific official instructions.
- **Not approved:** full regulation-policy, transition, institution-specific elective and transcript reconciliation. All calculation gates remain disabled.

## Stage 4 — GPA/CGPA engine and validation

- Deterministic Decimal GPA/CGPA engine, course verification and academic-case gate are implemented.
- Calculation requests require explicit regular first-attempt confirmation, verified course/credit matches and a complete approved catalogue.
- Arrear/repeat, revaluation, withdrawal, readmission, skill-based replacement, Honours/Minor, NCC and value-added cases fail closed for manual review.
- Automated backend and calculation-safety regression tests pass in the latest main-branch CI.
- **Not approved:** official GPA/CGPA output remains disabled until independent academic review and complete student-specific validation.

## Stage 5 — OCR and backend

- FastAPI extraction API supports PDF/image extraction, batch uploads, scanned-PDF OCR and local OCR fallback.
- OCR results are untrusted candidates; course credits are not accepted from OCR.
- No student result data is persisted by the application.
- Backend is deployed on Render. Initial requests may experience a free-instance cold start.
- **Pending:** representative, consented and de-identified Anna University result-sheet benchmark; empirical field-level accuracy is not yet established.

## Stage 6 — Frontend, CI and deployment

- Mobile-first AURA interface and independent single-/multi-semester upload workflow are implemented.
- Live browser smoke test passed page loading, AURA heading, single/multiple mode, three semester cards, distinct semester selection and calculation-lock checks; no browser console errors were observed.
- Main-branch GitHub Actions run for commit `c65b06573bd00ff06c52dd4e476b86ef7bb75b64` passed frontend JavaScript validation, container build/security/runtime checks, Chromium browser tests and backend tests.
- The Chromium CI suite checks 360px, 390px, 768px and 1365px viewport widths for horizontal overflow.
- Live Vercel deployment and Vercel-to-Render API rewrite were verified.
- **Pending:** actual Android device interaction and real document upload verification.

## Stage 7 — Real-result OCR benchmark

- A six-image Colab benchmark workflow is available in the repository's open PR #16.
- It compares baseline Tesseract, preprocessed Tesseract and the deployed OCR API.
- **Blocked on real input:** six redacted, consented result images and human-labelled ground truth must be supplied by the owner. No real-world accuracy claim is made.

## Stage 8 — Release readiness

Remaining work before describing this as an academically validated production CGPA calculator:
1. Independent review of regulation clauses, cohort transitions and special-case treatment.
2. Verify local elective offerings and transcript-to-catalogue matching.
3. Run the six-image and broader real-result OCR benchmark.
4. Add gateway-level rate limiting, request/connection limits and abuse monitoring.
5. Complete privacy/logging/retention review and operational monitoring.
6. Test real PDF/image uploads on Android and verify error/retry behavior.

**Current safety position:** AURA is deployed as a result-extraction and human-review workspace. It is not an official Anna University service and does not issue approved GPA/CGPA results.
