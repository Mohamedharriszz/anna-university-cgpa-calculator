# Real OCR benchmark runbook

## Dataset

- Fixture: `backend/tests/fixtures/anna_real_results_ground_truth.json`
- Dataset ID: `anna-au-result-screenshots-6-v1`
- Labels: 61 expected rows from six user-supplied result screenshots.
- Original image files are not committed to GitHub. The private Colab benchmark reads redacted copies from Google Drive.

## Execution

Open `notebooks/Anna_Real_Result_OCR_Benchmark.ipynb` in Google Colab. It mounts Drive and expects six redacted screenshots under:

`MyDrive/Anna_University_CGPA_OCR_Benchmarks/source_images/`

The notebook compares:
1. Tesseract on the original image.
2. Tesseract after the project's conservative `preprocess_image` transform.
3. The deployed AURA API (Gemini-first, with configured local fallback).

The AURA run sends the six redacted images to the Render API. Do not run it on unredacted records. The notebook does not save source images or raw OCR text; only aggregate metrics are written to `real_ocr_benchmark_metrics.json` in the private Drive folder.

## Scoring

- Exact-match accuracy for course code, grade, result and semester.
- Exact-row accuracy.
- Course-code character error rate (CER).
- Percentage-point improvement of AURA API over each Tesseract baseline.
- Duplicate rows are preserved through one-to-one assignment; repeated attempts are not deduplicated.

One course-code label in the fixture, `SB8015` (April/May 2026, Semester 6), conflicts with an earlier transcription `SBB015`. That single code label is excluded from course-code accuracy and CER until the original image is visually rechecked. The other fields for that row remain scored.

## Interpretation

The existing parser regression test constructs text from the expected labels. It proves parser behavior, not OCR accuracy. A real accuracy claim may be made only after this notebook has processed the six original redacted images and the metrics file has been inspected. This notebook is evaluation only; it does not fine-tune Gemini or another model.
