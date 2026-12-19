# Release gate tracker — evidence-based closure

**Snapshot:** 2026-12-20  
**Release posture:** BLOCKED — latest OCR preprocessing and parser changes require exact-commit CI; external operational, academic, privacy, OCR and physical-device evidence is also not yet available.  
**Latest repository candidate:** `feature/stage-6-mobile-first-ui` includes low-contrast OCR preprocessing, an aspect-ratio-aware resize test correction, and ambiguity-only course-code OCR suggestions. Exact-commit CI for the newest candidate is pending.  
**Hard safety rule:** Keep all official calculation rulesets/catalogues disabled. Do not process real student records in production, provision paid infrastructure, publish a service, or merge the draft PR without the required approvals.

This tracker is deliberately evidence-driven. A gate changes to PASS only when the named evidence is attached or referenced and independently checked. A template, synthetic test, source-code inspection or plan is not proof of external completion.

## Gate summary

| ID | Gate | Current state | Closure authority / evidence |
|---|---|---|---|
| G1 | Exact-commit CI | PENDING — latest candidate | GitHub Actions run #314 is testing the resize-test correction; later parser commits also require a fresh exact-head run |
| G2 | Production gateway and abuse controls | BLOCKED — not provisioned | Hosting/operator evidence, config review and live 413/429/timeout tests |
| G3 | Production resource isolation and OCR load | BLOCKED — not run | Approved environment, reproducible load report and resource telemetry |
| G4 | Privacy, logging, retention and processor review | BLOCKED — source review only | Infrastructure configuration review and signed data-protection decision |
| G5 | Monitoring and alert routing | BLOCKED — not provisioned | Dashboard/alert screenshots or exported config plus a test notification |
| G6 | Independent academic regulation approval | BLOCKED — no signed review | Qualified reviewer decision with source/page references and approved test vectors |
| G7 | Representative OCR evaluation | BLOCKED — no eligible corpus | Consent/de-identification record, annotation protocol and held-out evaluation report |
| G8 | Physical Android validation | BLOCKED — no handset evidence | Completed test record from an actual supported handset/browser |
| G9 | Hosting, region and recurring-cost approval | BLOCKED — no target selected | Explicit written approval for provider, region, plan, cost and data terms |
| G10 | Production deployment authorization | BLOCKED — not authorized | Explicit user approval after G1–G9; separate deployment change record |

## G1 — exact-commit CI (PENDING)

- Commit: `b0e5be6779656dbaefc65e96b6b910473a5ca38a` (documentation-only release-gate evidence update; application code unchanged)
- Workflow run: [#305](https://github.com/Mohamedharriszz/anna-university-cgpa-calculator/actions/runs/50545427532)
- Result: successful.
- Backend: 220 passed, one non-blocking Starlette/httpx deprecation warning.
- Chromium: 7 passed.
- Python compilation and frontend JavaScript validation: passed.
- Docker build, security-default verification and runtime smoke test: passed.
- This is CI evidence only, not a production security or capacity certification.

Run #313 failed because a test expected a fixed 1600×900 output even though the preprocessing code intentionally scales the shorter edge to 1600 while preserving aspect ratio (actual 2844×1600). The assertion was corrected in commit `45a63b77ca92d4d6ac75f6c341a2b7d1ce5a918b`. The parser now flags possible OCR character confusions as suggestions without silently rewriting course codes (commits `3a06920e70d02a3bf054db05f430d6076f1e8b86` and `aa4a46c3fe462db926f10ba7f427b7f01a17aabb`). The PDF fallback now retries pages whose native text contains only ambiguous course-code candidates (commits `166bfc3e085f2ce18c55c9b2c6cc55fed3d65168` and `070782a136884fc3dbf753c08afa67996296bd2a`). Run #314 was cancelled by the newer PR update before tests started. No successful workflow run is yet confirmed for the newest branch head. A successful full CI run on the exact latest branch head is required before G1 can return to PASS.

## G2 — gateway controls (BLOCKED)

Required evidence from the selected hosting environment:
- TLS 1.2+ and HTTP-to-HTTPS redirect.
- Trusted proxy headers restricted to known ingress addresses.
- Body-size limits at ingress no greater than the documented API limits.
- Route-specific rate limits for single and batch OCR, per-IP connection controls, and 413/429 behavior.
- Request-body, connection, upstream, read and total processing timeout behavior.
- Multipart buffering and temporary storage bounded and ephemeral.
- Tests showing legitimate uploads succeed and oversized/rate-limited/slow requests are rejected safely.

Use the Nginx example in `STAGE_8_EXTERNAL_VALIDATION_RUNBOOK.md` only as a starting point. Do not claim it is active until the actual host configuration is reviewed and tested.

**Evidence to record:** provider/region, gateway version, redacted config revision, test date, test commands or request cases, observed status codes/latencies, reviewer and exceptions.

## G3 — resource isolation and OCR load (BLOCKED)

Run only in an approved non-production or staging environment using synthetic or properly authorized documents. Start with one worker. Cover:
- Text-based PDF, scanned PDF, image, mixed batch and malformed/unsupported inputs.
- Maximum permitted file sizes and page counts.
- Sustained traffic and controlled bursts, including requests beyond the OCR semaphore and Uvicorn concurrency limit.
- Client disconnects, timeouts and worker restart/recovery.

Record p50/p95/p99 latency, throughput, peak RSS, CPU, temporary disk, in-flight OCR, semaphore wait, 413/429/5xx counts, timeouts, restarts and backlog. Stop if memory does not stabilize, restart loops occur, or queue depth grows continuously. Do not infer production capacity from the CI smoke test.

## G4 — privacy, logging, retention and processor review (BLOCKED)

The current source-level review found no intentional application logging of OCR content and no application-managed persistence of uploaded result files. This does not cover the hosting platform, gateway, APM, crash dumps, swap, backups or operator access.

Before closure, inspect and record:
- Request/response body capture disabled at gateway, platform and APM layers.
- Filenames, OCR text, candidate identifiers, grades and tokens excluded from logs, traces and metric labels.
- Temporary file lifecycle, cleanup on success/error/disconnect and bounded ephemeral storage.
- Core-dump, swap, backup, retention and deletion behavior.
- Access control, encryption, processor/subprocessor terms, data location and incident-response ownership.
- No student content forwarded to analytics, telemetry or LLM services.

**Evidence to record:** redacted configuration exports, retention settings, processor terms review, test evidence, reviewer/date and documented residual risks. Do not attach actual student records.

## G5 — monitoring and alert routing (BLOCKED)

Minimum signals: route/status counts, latency histograms, OCR in-flight/wait/processing duration, process/container CPU/RSS/restarts, temporary disk, health checks and gateway 413/429/5xx/timeouts. Use bounded-cardinality labels only.

Closure requires:
- Dashboard provisioned in the approved environment.
- Alerts configured for health failures/restarts, sustained 5xx, OCR latency, memory/disk pressure and abuse/rate-limit spikes.
- A test alert delivered to the designated operator and acknowledged.
- Retention and access controls reviewed for telemetry.

No provider is selected or provisioned by this repository work.

## G6 — independent academic regulation approval (BLOCKED)

A qualified reviewer must approve each specific regulation/catalogue version, institution scope and admission/transition cohort. The review must cover:
- Official regulations, revisions, amendments and transition provisions.
- AI & DS curriculum version, credits and institution-specific course offerings.
- Grade-point mapping, GPA/CGPA inclusion/exclusion, pass/fail and rounding.
- Arrears/repeat, revaluation, withdrawal, readmission, project, honours/minor, NCC, value-added and other exceptional cases.
- Source provenance and every unresolved ambiguity.

Required signed decision record:
1. Reviewer name, role/qualification and institution.
2. Review date and exact regulation/catalogue version.
3. Official source URL, page/section and interpretation for each policy rule.
4. Approved cohort/institution scope and exclusions.
5. Test vectors with expected results and reviewer sign-off.
6. Explicit decision: approved, rejected or clarification required.

Do not ask an engineer to self-approve. Do not enable calculation based on a verbal assumption or the existence of extracted catalogue rows. All rulesets remain disabled until approval is complete and the corresponding code/config change is separately reviewed and tested.

## G7 — representative OCR evaluation (BLOCKED)

Do not use public student data, unconsented documents, or upload marksheets to public repositories/issues. Do not substitute FUNSD, CORU or SROIE for an Anna University result-sheet corpus.

Closure requires lawful consent and documented purpose, de-identification, a representative layout/quality sample, two independent ground-truth annotators, adjudication, development/held-out separation, pre-registered acceptance thresholds and a reproducible report.

Report exact-match precision/recall/F1 for course codes and grades, semester accuracy, row-association accuracy, CER/WER, false acceptance, manual-review rate, subgroup results and confidence calibration. Keep OCR review-only regardless of aggregate metrics unless the separate academic and product safety gates authorize otherwise.

## G8 — physical Android validation (BLOCKED)

Record actual handset model, Android version, browser/version, date, viewport and system font scale. Test portrait/landscape, touch targets, keyboard/focus, screen-reader labels, PDF/JPG/PNG picker, cancellation, unsupported/oversized files, single/multiple uploads, slow/interrupted network, retries, errors and privacy exposure.

Attach redacted screenshots or a signed pass/fail report. Chromium emulation is not a substitute for this gate. Do not mark PASS without an actual handset run.

## G9 — hosting and cost approval (BLOCKED)

Before provisioning, present exact provider, region, instance/plan, CPU/RAM, replica policy, storage, egress, logging/backup charges, expected monthly range, data residency and processor terms. Include rollback, retention and deletion ownership.

No service, domain, paid resource or production data migration may be created until the user explicitly approves the exact proposal.

## G10 — deployment authorization (BLOCKED)

Deployment is a separate, explicit decision after G1–G9 are evidenced. Approval must identify the exact commit, environment, region, estimated cost, data handling and rollback plan. A green CI run or draft PR is not deployment permission.

## Current non-negotiable invariants

- Official calculation rulesets and catalogues stay disabled.
- OCR fields remain untrusted drafts and require human review.
- Credits are not accepted from OCR as trusted calculation input.
- Exceptional academic cases remain manual-review-only.
- No real student records are stored as application records.
- No production deployment, paid provisioning or PR merge has been authorized.

## Evidence log

| Date | Gate | Evidence reference | Reviewer | Decision |
|---|---|---|---|---|
| 2026-12-20 | G1 | CI #313 failed on aspect-ratio test expectation; #314 cancelled by newer updates; OCR parser/fallback commits added after #314; exact-head CI not yet confirmed | Automated CI | PENDING |
| — | G2–G10 | Not yet supplied | — | BLOCKED |
