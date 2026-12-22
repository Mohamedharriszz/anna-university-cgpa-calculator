# OCR evaluation and limitations

## Implemented pipeline
- OpenCV/Pillow preprocessing and image validation.
- Optional PaddleOCR 3.x `predict()` response parsing and PaddleOCR 2.x `ocr()` response parsing.
- Tesseract fallback when PaddleOCR is unavailable or cannot initialise/infer.
- PyMuPDF page rasterisation for scanned PDFs.
- Bounding-box-based reading-line reconstruction.
- Candidate parsing for course code, grade and semester.
- Per-field raw OCR confidence triage.

## Confidence thresholds
The current thresholds are heuristic review triggers, not statistically calibrated probabilities:
- Course code: 0.93
- Grade: 0.95
- Semester: 0.95
- Credit: 0.98 (credits are not accepted from OCR for calculation)

Every candidate remains marked for human review, even when the raw engine score exceeds its threshold. The output explicitly labels the method as `heuristic_threshold_not_empirically_calibrated`.

## Evaluation status
- Unit tests cover PaddleOCR v2/v3 response shapes, Tesseract token boxes, fallback selection, PDF page limits, scanned-PDF token propagation, field-specific thresholds and image-pixel limits.
- Synthetic Tesseract smoke testing demonstrated that a Roman numeral can be misread (for example, I as a vertical mark). The parser therefore leaves the semester unresolved rather than guessing.
- A human-labelled fixture from six user-supplied screenshots contains 61 expected course rows. The source image binaries are intentionally not stored in GitHub. The current `test_real_result_benchmark.py` synthesizes text from those labels and exercises the parser; it does **not** measure OCR-engine accuracy.
- No real OCR engine has yet been scored against the six source images. Real-image field accuracy, row accuracy and course-code CER remain unknown until the private Colab benchmark notebook is run on the redacted originals.
- PaddleOCR adapters are unit-tested with mocked API responses; a live PaddlePaddle/PaddleOCR model installation and real-image benchmark remain pending.
- Real student result samples must be supplied voluntarily and handled locally/with consent before any accuracy claim or threshold recalibration.

## Safety limits
- 12 MB maximum per file, 48 MB per batch, 8 files per batch, 30 PDF pages, 9 megapixels per rendered PDF page, 30 megapixels per uploaded image.
- Original images are processed in memory and are not stored by the application.
- Review corrections can be exported as a JSON file in the user's browser. There is no server-side result-record database in this stage.


## Reproducible labelled evaluation harness

A standard-library evaluator is available at `backend/tools/evaluate_ocr.py`; it reports per-field exact-match accuracy, missing predictions and course-code character error rate (CER). Dataset rows are JSON Lines with `expected` and `predicted` objects. The Colab runbook at `notebooks/Anna_Real_Result_OCR_Benchmark.ipynb` compares raw Tesseract, Tesseract with project preprocessing, and the deployed Gemini-first AURA API against the 61-row fixture. It reports field and row accuracy, course-code CER and percentage-point deltas, storing only aggregate metrics in the user's private Drive:

```json
{"expected":{"course_code":"MA3151","grade":"A+","semester":1},"predicted":{"course_code":"MA3151","grade":"A+","semester":1}}
```

Run it from the backend directory:

```bash
python -m tools.evaluate_ocr path/to/labelled-results.jsonl
```

The harness is tested using synthetic examples only. No real student-result corpus is bundled, and no real-world accuracy figure is claimed. Create a consented, de-identified dataset, manually label the expected fields, freeze a held-out test split, and report results separately by scan quality, image/PDF source, and regulation format before calibrating thresholds.

The evaluator normalizes only integer semesters and digit-only semester strings. It does not coerce booleans or floating-point values (including `1.0`) into valid semester labels, preventing false exact matches in the evaluation report.

A live Tesseract smoke test now generates a synthetic high-contrast result-like image in CI and checks recognition of a course code and grade token. This confirms the installed Tesseract runtime can process a controlled fixture; it is not a marksheet benchmark and does not establish real-world accuracy.

## Upload-set audit

The single-file and batch extraction APIs attach a conservative submission audit. It detects duplicate normalized course codes, missing semester numbers between the detected minimum and maximum, unresolved semester fields, rows without course codes, and empty extraction results. These are warnings for manual review only. A clean audit does not prove that all required courses, elective registrations or semester records are present; full completeness checking requires the student's actual institution-specific curriculum and registration.

The JSONL loader validates the annotation schema before scoring: expected labels must use supported fields, expected semesters must be integers or digit-only strings from 1 to 8, malformed prediction objects are rejected, and unexpected top-level metadata is rejected to reduce accidental inclusion of personal information. Missing predictions remain valid evaluation outcomes and are counted as misses.


## Label audit caveat

The current 61-row fixture contains one course-code label requiring source-image recheck: `SB8015` in the April/May 2026 Semester 6 group conflicts with an earlier OCR transcription that read `SBB015`. The Colab benchmark excludes that single course-code label from code accuracy and CER until the redacted original is visually checked. Its grade, result and semester labels remain eligible. No automatic correction is made.


## Conservative duplicate cleanup in the review UI

The review UI removes a candidate only when its source filename, source line number, semester, course code, grade and result all match another candidate. Candidates without a valid source line number are retained. Identical-looking rows on distinct source lines are retained because a transcript can legitimately contain repeated rows (the six-image fixture includes a repeated CCS335 entry). Different grades, results, semesters and source files are never collapsed. This is a conservative OCR-artifact cleanup, not a transcript-level deduplication rule.
