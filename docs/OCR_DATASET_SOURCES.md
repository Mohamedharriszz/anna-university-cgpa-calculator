# Public OCR datasets and result-sheet data policy

Updated: 2026-12-19

## What can be used now

These resources help test OCR engines, layout parsing, and field extraction. They are **not Anna University marksheet ground truth** and must not be used to claim course-code, grade, semester, or CGPA accuracy.

| Resource | Contents | Use in this project | Constraints |
|---|---|---|---|
| [FUNSD](https://guillaumejaume.github.io/FUNSD/) | 199 annotated noisy scanned forms, word boxes and semantic entities | General form layout, text detection, field association | Dataset terms restrict use to non-commercial research/education; read and accept the terms before download/use. |
| [CORU OCR split](https://huggingface.co/datasets/abdoelsayed/CORU/tree/main/OCR) | OCR text-line images and labels; train/validation/test ZIPs | General text recognition smoke/benchmark tests | Dataset card and repository metadata have shown differing license labels; inspect the exact current LICENSE and dataset card before use. Do not redistribute the data with this repository. |
| [SROIE](https://huggingface.co/datasets/jsdnrs/ICDAR2019-SROIE) | 987 English receipt images with text and key-field annotations | General OCR robustness and text-box evaluation | Receipts are not academic records; verify the dataset license and attribution obligations. |
| [Anna University ACOE result-sheet specimen](https://acoe.annauniv.edu/Home/reg_result_pdf/) | Blank University Departments result-sheet template | Visual layout reference only | Not a filled result and not the affiliated non-autonomous college format. |

## Recommended sequence

1. Use synthetic fixtures generated from the project's own schema for deterministic parser, validation and end-to-end tests.
2. Use FUNSD/CORU/SROIE only for general OCR engine smoke tests, respecting their terms and attribution.
3. For Anna University-specific field accuracy, build a separate, manually labelled, de-identified corpus from records whose owners explicitly consented to this evaluation. Keep it local/private; never commit original result images or identifying details.
4. Split by document/student before tuning: training/development samples may guide parser changes; a held-out test split must remain untouched until final measurement.
5. Report exact-match accuracy separately for course code, grade and semester, course-code CER, missing-field rate, and results stratified by regulation, scan/photo quality and source format.

## Privacy and inclusion rules

- Publicly accessible does not mean permission to repurpose student academic records.
- Do not scrape or download identifiable student marksheets from college NAAC/AQAR reports for model training.
- Do not include names, register numbers, dates of birth, QR codes, signatures, phone numbers or student identifiers in the evaluation labels.
- A result image may be retained only with explicit permission from the record owner and a documented purpose. Redact identifiers before processing where feasible.
- Never infer a missing grade, course code, credit, semester or regulation from a similar record.

## Current evaluation status

The repository evaluator reports per-field exact-match accuracy, missing predictions and course-code character error rate. The new tests use synthetic labelled rows only. There is still no real Anna University result-sheet evaluation corpus, so no real-world accuracy percentage is claimed.
