# AURA validation and release gate register

Updated: 2026-12-25

This register separates engineering work that can be completed in-repository from evidence that must come from independent people or official sources.

## 1. Low-contrast OCR investigation

The synthetic low-contrast fixture produced 13 course-code candidates but no usable grade, semester, or result values. The OCR provider was Gemini. The parser's whitespace-row path requires semester, course code, grade, and result together on a line; if the provider omits the faint first column or shifts cells, the parser intentionally leaves those fields unresolved.

Existing preprocessing already converts to grayscale, expands contrast, and sharpens. Therefore this failure cannot be attributed to a missing autocontrast operation alone. The prompt has been tightened to require column-by-column transcription, repeated semester values, one row per line, and explicit [unclear] placeholders rather than omission or column shifting.

Do not report the prompt change as a proven accuracy improvement until the production ten-image benchmark is rerun and the low-contrast case passes.

## 2. Low-contrast regression

backend/tests/test_ocr_release_gates.py checks contrast expansion, the column-aware transcription contract, parser output, and review gating. Run the full backend suite and deployed ten-image benchmark after merge. Compare every fixture, not only the low-contrast image, to detect regressions.

## 3. Manual-review and calculation safety

All parsed candidates must remain marked requires_manual_review; the document remains review_required. OCR confidence thresholds are heuristic, not calibrated probabilities. Gemini currently supplies no word-level confidence, so its confidence remains zero. OCR must never supply credits used for calculation. Ambiguous grade normalization (including raw 0 to candidate O) remains auditable and pending visual verification.

The calculation API must remain disabled until the full UI-to-calculation path rejects missing, ambiguous, duplicate-conflicting, unsupported-regulation, and unverified-credit rows. A clean OCR upload audit is not proof of academic completeness.

## 4. Independent OCR validation protocol

A truly independent validation set must be sourced separately from the six screenshots used to create the existing 61-row fixture and from synthetic images derived from those labels. Use consented, de-identified student result documents, with a human annotator independently recording semester, course code, grade, and result. Freeze labels before running OCR. Keep source images private; publish only aggregate metrics.

Split by document/student, never by crop or row, to prevent leakage. Keep a held-out test partition untouched during prompt/preprocessing iteration. Report per-field exact accuracy, full-row accuracy, missing-field rate, course-code CER, and results by scan-quality category. Do not recalibrate thresholds on the held-out partition. The repository evaluator now includes result status alongside course code, grade, and semester.

No independent held-out images or human annotations are included in this repository. This gate is therefore not complete and must not be represented as a passing validation result.

## 5. Academic catalogue and CGPA approval

The current catalogue registry is a source inventory, not an official endorsement of every student's regulation, programme, admission year, readmission path, or course registration. Before enabling calculation:
- Verify exact regulation, programme, mode, campus/college category, admission cohort, and transition/readmission status.
- Match every course to an authoritative catalogue with source URL and PDF page provenance; do not use median-credit fallback for verified results.
- Verify grade-point mapping, credit eligibility, RA/U/absent/withheld treatment, non-credit courses, repeated attempts, exemptions, and semester/year aggregation against official regulations.
- Independently reproduce known official worked examples and boundary cases.
- Obtain review by a qualified academic authority or the university's published official rule source; record source and date.
- Keep unsupported combinations fail-closed and visibly provisional.

The app is an independent student project, not an official Anna University service. No official approval is implied by automated tests.

## Release decision

The application may continue to offer OCR extraction and a review workspace. Do not enable verified CGPA calculation until independent OCR validation, academic rule verification, and end-to-end manual-review blocking all pass.
