# Anna University CGPA Calculator

Regulation-aware CGPA calculator for Anna University affiliated non-autonomous B.E./B.Tech programmes. OCR extraction, confidence review, course-credit verification and deterministic GPA calculation are separate modules.

## Correctness gates
- R2017, R2021 and R2025 rulesets remain disabled until grade tables, formula, exclusions, amendments and applicability are audited.
- The R2021 AI & DS catalogue is a partial extraction and is not enabled for calculation.
- OCR output is a draft and requires verification; no accuracy guarantee is claimed.
- Course credits require official provenance. Autonomous-college regulations are not inferred.

## Run backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```