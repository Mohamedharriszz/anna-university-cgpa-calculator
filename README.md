# Anna University CGPA Calculator

A mobile-friendly, regulation-aware result extraction and CGPA project scoped to full-time B.E./B.Tech. Artificial Intelligence and Data Science students in Anna University affiliated non-autonomous colleges. University Department and autonomous-college rules are not resolved by this app.

## Current implementation
- FastAPI backend with single-file and batch upload (up to 8 files, 48 MB combined).
- PDF embedded-text extraction and scanned-PDF rasterisation/OCR using PyMuPDF.
- Optional PaddleOCR 3.x/2.x adapter with Tesseract fallback.
- OCR token geometry, reading-line reconstruction and per-field confidence calibration.
- Conservative upload-set audit flags duplicate course codes, intermediate semester gaps, unresolved semesters, missing course codes and empty extraction results; it does not prove transcript completeness.
- Editable browser review table for course code, grade and semester, with a client-side JSON review export. No student result data is persisted on the server.
- Versioned AI & DS course catalogues for R2017, R2021, R2025 initial and R2025 Revision 1; fixed published course-code/credit rows and the listed R2017/R2021 elective code sets have source-backed regression checks.
- Separate R2019 University Department ruleset entry; it is not used for affiliated non-autonomous colleges.
- Deterministic Decimal GPA/CGPA engine, calibration and course-verification services.
- Explicit fail-closed academic-case gate: repeat/arrear, revaluation, withdrawal, readmission, skill replacement, Honours/Minor, NCC and value-added cases require manual policy review.
- Reproducible labelled OCR evaluation harness reporting field exact-match accuracy and course-code character error rate.
- Printable reviewed-extraction report (browser Print / Save as PDF); it is not an official transcript or CGPA report.
- Google Colab Drive backup notebook.

## Run locally
Install the Tesseract system binary, then:
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000.

Optional PaddleOCR engine (large install; wheel availability depends on OS/Python):
```bash
pip install -r requirements-paddle.txt
```
Docker: `docker build -f backend/Dockerfile -t anna-cgpa .` from repository root.

## API
- `GET /health`
- `GET /api/v1/regulations`
- `GET /api/v1/catalogues` — reports source-verification and calculation-approval states separately
- `GET /api/v1/catalogues/{catalogue_id}/coverage` — reports coded/code-less rows, semester coverage, elective option counts and provenance gaps; review-only, never calculation approval
- `GET /api/v1/academic-cases` — supported regular attempts and special cases blocked for manual policy review
- `POST /api/v1/resolve-regulation` — maps a supported admission cohort and institution type to a candidate regulation; never enables calculations
- `POST /api/v1/extract` — one PDF/image
- `POST /api/v1/extract/batch` — up to 8 files
- `GET /api/v1/catalogue/ai-ds/r2017/{course_code}` — source-checked R2017 fixed-course/elective lookup with provenance; calculation remains locked
- `GET /api/v1/catalogue/ai-ds/r2021/{course_code}` — source-checked R2021 lookup; calculation remains locked
- `GET /api/v1/catalogue/ai-ds/r2025/{curriculum_version}/{course_code}` — source-checked coded rows for `2025-26` or `2026-27-rev1`; calculation remains locked
- `POST /api/v1/calculate` — single-semester GPA, fail-closed until an approved regulation and complete credit catalogue are available
- `POST /api/v1/calculate/cgpa` — weighted cumulative CGPA across verified semesters; same fail-closed approval gates
- Each submitted course must explicitly set `academic_case: "regular"` to confirm a regular first attempt; there is no implicit default. Unsupported cases are rejected for manual review.

## Academic correctness and safety
- R2017/R2021/R2025 rules are for affiliated non-autonomous colleges; R2019 is a separate University Departments regulation.
- The R2025 Revision 1 document states it takes effect from AY 2026-27 for all UG students. Do not assume it is only for the 2026 admission batch; verify each student's transition applicability.
- R2021 AI & DS curriculum summary totals 163 credits. R2025 AI & DS initial and Revision 1 curricula each total 167 credits.
- Source verification and calculation approval are reported separately. Published code/credit rows are source-checked, but all regulation rulesets and course catalogues remain disabled for official calculations pending complete regulation-policy, transition, institution-specific offering and transcript-matching validation.
- OCR output is always a draft; every field requires manual review. Credits are never accepted from OCR.
- Autonomous colleges are not assigned affiliated-college rules by inference.

See `docs/REGULATION_STATUS.md` and `docs/AI_DS_CATALOGUE_AUDIT.md` for regulation scope, official sources and unresolved transition rules.

## Tests
```bash
cd backend
pytest -q
```
