# Anna University CGPA Calculator

Mobile-friendly regulation-aware result extraction and GPA/CGPA project for Anna University affiliated non-autonomous B.E./B.Tech. programmes.

## Current implementation
- FastAPI backend, responsive upload/review page, PDF text extraction and Tesseract image OCR.
- Separate calibration, credit verification and deterministic Decimal calculation services.
- R2017/R2021/R2025 official grade-point tables recorded with clauses/pages; all rulesets disabled until special cases and programme catalogues are fully audited.
- Partial R2021 B.Tech. AI & DS Semesters I–VI course catalogue; lookup is explicitly unverified and not usable in CGPA calculation.
- Google Colab two-cell Drive backup notebook.

## Run
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000. Docker: `docker build -f backend/Dockerfile -t anna-cgpa .` from repository root.

## API
- `GET /health`
- `GET /api/v1/regulations`
- `POST /api/v1/extract` (multipart `file`; PDF/image)
- `GET /api/v1/catalogue/ai-ds/r2021/{course_code}` (unverified suggestion only)
- `POST /api/v1/calculate` (blocked until verified rulesets are enabled)

## Tests
```bash
cd backend
pytest -q
```
