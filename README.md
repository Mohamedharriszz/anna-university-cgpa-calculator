# Anna University CGPA Calculator

Mobile-friendly regulation-aware result extraction and GPA/CGPA project for Anna University affiliated non-autonomous B.E./B.Tech. programmes.

## Current implementation
- FastAPI backend with single-file and multi-file (up to 8) upload endpoints.
- PDF embedded-text extraction and scanned-PDF rasterisation/OCR using PyMuPDF.
- Optional PaddleOCR 3.x/2.x adapter with Tesseract fallback.
- OCR token geometry, line reconstruction and per-field confidence calibration.
- Editable browser review table for course code, grade and semester; course lookup is clearly marked unverified.
- Separate deterministic Decimal GPA/CGPA, calibration and course-verification services.
- R2017/R2019/R2021/R2025 grade-point tables recorded with official clauses/pages; R2019 is scoped to University Departments and remains disabled; all rulesets remain disabled until special cases and complete programme catalogues are audited.
- Partial R2021 B.Tech. AI & DS catalogue; not approved for calculation.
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
- `POST /api/v1/extract` — one PDF/image
- `POST /api/v1/extract/batch` — up to 8 files, 48 MB combined
- `GET /api/v1/catalogue/ai-ds/r2021/{course_code}` — unverified lookup only
- `POST /api/v1/calculate` — blocked for disabled regulation rulesets

## Correctness
OCR output is a draft. Every field requires manual review. Credits are never accepted from OCR. No ruleset is enabled until grade mappings, special exclusions, programme catalogue and admission applicability are independently audited. Autonomous colleges are not inferred.

## Tests
```bash
cd backend
pytest -q
```
