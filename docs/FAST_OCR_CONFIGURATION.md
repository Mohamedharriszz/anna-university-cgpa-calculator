# Fast OCR configuration

## Provider order

- If `GEMINI_API_KEY` is configured and `OCR_PROVIDER` is not `local`, the API tries Gemini first.
- Gemini transcription is deliberately assigned zero OCR confidence because the model does not return calibrated word-level OCR confidence or bounding boxes. Every extracted field remains subject to human review.
- If Gemini times out, is rate-limited, returns an error, or is unavailable, the service logs only the exception class and falls back to the cached local PaddleOCR engine, then cached Tesseract.
- Without a Gemini key, local OCR is used directly.

## Render environment variables

Set these on the existing Render web service (do not commit secrets):

| Variable | Value | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | Secret from Google AI Studio | Enables Gemini OCR |
| `GEMINI_OCR_MODEL` | `gemini-3.5-flash-lite` | Configurable multimodal model |
| `GEMINI_OCR_TIMEOUT_MS` | `25000` | Per-request cloud OCR timeout |
| `OCR_PROVIDER` | `gemini` | Gemini-first; set to `local` to disable cloud OCR |

Never put the key in frontend JavaScript, GitHub source, notebook output, or a public issue. Set it only in Render's Environment page.

## PDF path

The extractor reads embedded PDF text first and rasterizes only pages that need OCR. Rasterization is bounded by the configured page and pixel limits. Each OCR page uses the same provider selection and fallback path.

## Speed measurement

Record upload time, server processing time, page count, selected provider, and candidate count. Do not log document contents or API keys. Compare Gemini and local OCR on the same consented sample set; choose a default only after checking both latency and field-level accuracy.

## Limitations

Gemini API quotas and free-tier access vary by account, model and region. The project does not assume unlimited free use. If Gemini is not configured or its quota is exhausted, local OCR remains available. OCR output is not an academic record and must be checked against the original marksheet.
