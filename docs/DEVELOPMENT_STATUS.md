# Development status — Stage 3 review workflow

## Completed
- Single-file PDF/image extraction.
- Optional PaddleOCR adapter with Tesseract fallback.
- Scanned PDF OCR through PyMuPDF page rasterisation.
- Token bounding boxes and approximate line reconstruction.
- Per-course-code and per-grade confidence calibration; all candidates remain review-required.
- Multi-file upload endpoint and editable browser review grid.
- CI workflow committed; run status must be confirmed from GitHub Actions.

## Still blocked intentionally
- All regulation rulesets remain disabled.
- AI & DS R2021 catalogue remains partial and unverified.
- Course corrections are not yet persisted.
- Credit lookup is informational and cannot be used for calculation.
- No production deployment has been made.

## Next gates
1. Verify OCR on representative real result formats with user-provided consented samples.
2. Audit complete course/credit catalogues and each regulation's exclusions and repeat/revaluation logic.
3. Persist review sessions and audit corrections.
4. Implement regulation-aware GPA/CGPA and export only after ruleset approval.
