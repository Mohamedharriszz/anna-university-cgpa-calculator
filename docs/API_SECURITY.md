# Backend/API security and reliability review

**Stage:** 5 — engineering hardening  
**Status:** Complete for the current application scope; production deployment controls remain separate.

## Enforced controls

- Request-body middleware rejects POST, PUT and PATCH bodies larger than 50 MiB. It checks declared Content-Length and also counts streamed ASGI body chunks when the header is absent.
- Single-document extraction accepts at most 12 MiB; batch extraction accepts at most 8 files and 48 MiB combined.
- PDF extraction is limited to 30 pages. PDF page dimensions and rendered raster dimensions are bounded before OCR processing.
- Image extraction is limited to 30 megapixels and 12 MiB.
- Password-protected, corrupt and unsupported documents are rejected with controlled client errors.
- Uploaded file handles are closed on success, failure and early batch termination. PDF renderer and reader streams are closed after extraction.
- Batch extraction isolates per-file parsing failures while enforcing the overall batch limit.
- API request models reject unknown fields, non-finite or non-numeric credit values, invalid semester values and oversized course lists. Course codes and grades are trimmed and normalised; whitespace-only values are rejected.
- Calculation requests require explicit academic-case confirmation, unique course codes, catalogue matching, exact credit/semester checks and all regulation/catalogue readiness gates.
- OCR output remains review-only. No uploaded student result is stored by the application.

## Error contract

- 400: unsupported, corrupt, empty or password-protected document; malformed request metadata.
- 413: request or batch exceeds its byte limit.
- 422: invalid request schema, failed academic verification or calculation readiness gate.
- 404: unknown regulation, catalogue or course lookup.
- 503: OCR engines unavailable.

Validation errors are returned as JSON with HTTP 422. Non-finite validation values are converted to JSON-safe strings so the error handler itself does not fail serialisation.

## Deliberate boundaries

- No in-process rate limiter is enabled: per-process limits are not reliable across multiple workers or replicas. Before public production exposure, configure rate limiting, request timeouts and connection limits at the hosting gateway/reverse proxy, plus monitoring and abuse alerts.
- The application does not persist student result uploads. Operators must keep access logs free of request bodies and avoid logging OCR text or personal data.
- File and body limits reduce resource exposure but do not guarantee that every malicious PDF or image is harmless. Keep Python, PDF, image and OCR dependencies patched and run the service with least privilege.
- Regulation and catalogue readiness remain disabled. Stage 5 does not authorise CGPA calculation or deployment.

## Regression coverage

The API hardening test suite covers mixed valid/invalid batches, per-file size rejection, strict nested request schemas, course/grade normalisation, whitespace-only fields, declared and streamed request-size limits, and encrypted-PDF rejection. The complete backend suite is run by GitHub Actions.
