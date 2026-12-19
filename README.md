# Anna University CGPA Calculator

A mobile-friendly, regulation-aware result extraction and GPA/CGPA project for Anna University affiliated non-autonomous B.E./B.Tech. programmes.

## Current implementation
- FastAPI backend with health, regulation registry, calculation guard and PDF/image extraction endpoints.
- Mobile-friendly upload/review page served at `/`.
- PDF embedded-text extraction and Tesseract image OCR with confidence tokens.
- Separate OCR calibration, course verification and deterministic Decimal GPA/CGPA services.
- Official R2017, R2021 and R2025 grade-point tables recorded with clauses/pages. All rulesets remain disabled until special cases and programme catalogues are fully audited.
- Partial R2021 B.Tech. AI & DS fixed-course catalogue for Semesters I–VI; not enabled for calculation.
- Google Colab-compatible Drive backup script.

## Correctness principles
OCR output is a draft; low confidence or conflicting fields require manual review. Credits need official programme/regulation provenance. Autonomous-college regulations are not inferred. GPA is blocked for unverified rulesets.

## Run locally
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000`.

## Docker
From repository root: `docker build -f backend/Dockerfile -t anna-cgpa .` then `docker run -p 8000:8000 anna-cgpa`. Docker image installs Tesseract system binary.

## API
`GET /health`, `GET /api/v1/regulations`, `POST /api/v1/extract` (multipart `file`), `POST /api/v1/calculate` (currently blocked pending verified rule activation).

## Tests
```bash
cd backend
pytest -q
```
