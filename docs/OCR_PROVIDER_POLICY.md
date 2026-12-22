# AURA OCR provider policy

**Status:** Adopted for the Stage 8 release-validation work  
**Decision:** Gemini-first extraction is the primary AURA OCR path. Tesseract is the local fallback.

## Evidence for the decision

The six-image real-result benchmark used a 61-row human-labelled fixture and the corrected one-to-one row matcher. The observed results were:

| Metric | Original Tesseract | Preprocessed Tesseract | AURA API (Gemini) |
|---|---:|---:|---:|
| Course-code exact accuracy | 31.67% (19/60) | 28.33% (17/60) | 100.00% (60/60) |
| Grade exact accuracy | 18.03% (11/61) | 18.03% (11/61) | 100.00% (61/61) |
| Result exact accuracy | 39.34% (24/61) | 37.70% (23/61) | 100.00% (61/61) |
| Semester exact accuracy | 11.48% (7/61) | 14.75% (9/61) | 100.00% (61/61) |
| Exact-row accuracy | 11.48% (7/61) | 14.75% (9/61) | 100.00% (61/61) |
| Course-code CER | 62.22% | 64.17% | 0.00% |

Gemini processed all six files successfully; the API reported Gemini as the provider for all six files. The batch took 53.82 seconds.

One ground-truth course-code label (Semester 6, April/May 2026: `SB8015`) was excluded from course-code accuracy and CER pending visual verification against the original screenshot. It remained eligible for grade, result and semester scoring. The reported 100% course-code accuracy is therefore 60/60 eligible labels, not 61/61.

## Operational policy

1. **Primary path — Gemini-first API.** The deployed AURA extraction API is the preferred OCR path when available and within configured quota and upload limits.
2. **Fallback — local Tesseract.** Tesseract remains available for degraded/offline operation or when the Gemini-backed provider cannot be used. A fallback result must retain its provider identity and must not be represented as Gemini output.
3. **No silent confidence upgrade.** Fallback output is still draft OCR. Do not raise confidence or mark a field verified merely because extraction completed.
4. **Human review remains mandatory.** Course code, grade, result and semester must be reviewable and correctable by the user. OCR must never supply or infer course credits.
5. **Fail closed for academic calculation.** OCR success does not approve a regulation, course catalogue, academic path, attempt type or CGPA calculation. Existing academic calculation gates remain unchanged.
6. **Provider and failure observability.** Record provider identity, per-file success/failure and elapsed time in operational metadata. Do not log raw transcript text, source images, student names or register numbers.
7. **Quota and outage handling.** Respect provider limits; use bounded retries for transient failures, avoid retry loops, and surface a clear fallback status. Do not claim Gemini processed a file when the fallback handled it.
8. **Privacy.** Source result images and raw OCR output remain private and must not be committed to the public repository. Aggregate benchmark metrics may be stored privately.

## Benchmark interpretation

The result demonstrates strong performance on this six-image, 61-row evaluation set. It does not establish universal 100% accuracy across Anna University result formats, image quality, departments, regulations or devices. The fixture is a limited evaluation set, not an independent external validation set. Stage 8 must add independently sourced, consented and appropriately de-identified samples before making broader accuracy claims.

## Stage 8 release gates

- [ ] Verify in code that Gemini is the configured primary provider and Tesseract is the explicit fallback.
- [ ] Test Gemini success, timeout, quota/rate-limit and provider-unavailable paths.
- [ ] Test that fallback provider metadata is accurate and visible to the client.
- [ ] Test malformed, oversized, low-quality and multi-page inputs.
- [ ] Confirm raw OCR text and image bytes are not persisted or logged.
- [ ] Confirm OCR output remains a draft and credits are never accepted from OCR.
- [ ] Confirm academic calculation remains blocked unless all existing regulation/catalogue/path gates pass.
- [ ] Resolve the `SB8015` / `SBB015` source-label ambiguity.
- [ ] Run the corrected scorer on an independent, consented validation set and retain only privacy-safe aggregate metrics.

## Scope boundary

This policy changes OCR provider preference only. It does not enable CGPA calculation, certify curriculum coverage, change regulation applicability, or approve special academic cases.
