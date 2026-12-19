# Stage 8 — External validation and production control runbook

**Purpose:** Close the remaining non-code release gates without pretending that source changes can replace production infrastructure, independent academic approval, representative student documents or physical-device testing.

**Current release posture:** Not approved for public production. Official GPA/CGPA calculation remains locked. This document is a deployment handover specification, not evidence that any external control has been provisioned.

## 1. Gateway rate limits and request timeouts

The application has a 50 MiB request-body ceiling and a 12 MiB per-file ceiling. Batch extraction accepts at most eight files and 48 MiB combined. The production ingress must reject oversized requests before they reach application workers.

The following Nginx example is a starting template only. It must be adapted to the chosen host, TLS termination, DNS, upstream port and operational traffic profile. Do not paste it into production without review.

Place the rate-limit zones inside the Nginx `http` context:

```nginx
# Example only: tune after observing legitimate traffic.
limit_req_zone $binary_remote_addr zone=api_general:10m rate=30r/m;
limit_req_zone $binary_remote_addr zone=ocr_extract:10m rate=3r/m;
limit_conn_zone $binary_remote_addr zone=per_ip_conn:10m;
```

Within the relevant TLS `server` block:

```nginx
client_max_body_size 50m;
client_body_timeout 30s;
send_timeout 30s;
keepalive_timeout 15s;

location = /api/v1/extract {
    limit_req zone=ocr_extract burst=2 nodelay;
    limit_conn per_ip_conn 4;
    proxy_connect_timeout 5s;
    proxy_send_timeout 30s;
    proxy_read_timeout 120s;
    proxy_request_buffering on;
    proxy_pass http://anna_cgpa_upstream;
}

location = /api/v1/extract/batch {
    limit_req zone=ocr_extract burst=1 nodelay;
    limit_conn per_ip_conn 2;
    proxy_connect_timeout 5s;
    proxy_send_timeout 30s;
    proxy_read_timeout 180s;
    proxy_request_buffering on;
    proxy_pass http://anna_cgpa_upstream;
}

location /api/ {
    limit_req zone=api_general burst=10 nodelay;
    limit_conn per_ip_conn 8;
    proxy_connect_timeout 5s;
    proxy_send_timeout 15s;
    proxy_read_timeout 30s;
    proxy_pass http://anna_cgpa_upstream;
}
```

Required deployment checks:
- Configure TLS 1.2+ and redirect HTTP to HTTPS.
- Configure trusted proxy headers only from known ingress addresses; do not trust arbitrary client-supplied forwarded IP headers.
- Keep multipart request buffering bounded and temporary storage ephemeral; monitor ingress disk and memory.
- Align body size limits with the API's 50 MiB request cap and the 12 MiB single-file cap.
- Return HTTP 429 for rate-limit rejections and 413 for oversized bodies.
- Test legitimate single-file and batch requests against the selected timeout profile before release.
- Tune rates using measured traffic and abuse signals. The sample rates above are not validated capacity limits.

## 2. Application worker and container limits

Implemented in the repository:
- OCR extraction is dispatched to Starlette's worker thread pool rather than running synchronously on the ASGI event loop.
- A process-local bounded semaphore allows at most two document extractions concurrently per worker process.
- Uvicorn has a default concurrency limit of 32 active connections/tasks per process, configurable with `UVICORN_LIMIT_CONCURRENCY`.
- The container runs as UID/GID 10001 and includes a health check.
- CI starts the container with 1 GiB memory, two CPUs and 128 PIDs.

Example hardened local runtime shape (adapt paths/ports to the approved platform):

```sh
docker run --rm --init \\
  --read-only \\
  --tmpfs /tmp:rw,noexec,nosuid,size=128m \\
  --memory=1g --cpus=2 --pids-limit=128 \\
  --cap-drop=ALL --security-opt no-new-privileges:true \\
  -p 8000:8000 anna-cgpa:release
```

This is a local hardening example, not a validated production sizing recommendation. Confirm OCR libraries work with the read-only root and bounded temporary mount before adopting it.

Production requirements:
- Set container memory/CPU/PID limits at the orchestrator level; Dockerfile defaults do not enforce host-level quotas.
- Start with one application worker until representative load tests establish safe per-worker memory and CPU. Each worker has its own two-document OCR semaphore.
- Set `UVICORN_LIMIT_CONCURRENCY` deliberately; do not multiply workers and concurrency without calculating total memory.
- Use a bounded ephemeral `/tmp` mount and a read-only root filesystem where supported.
- Set restart policy, graceful termination period, readiness/liveness probes and deployment rollback procedure.
- Run sustained and burst load tests with mixed text PDFs, scanned PDFs and images at the maximum permitted sizes. Measure p50/p95/p99 latency, peak RSS, CPU, queueing, 429/503/413 rates and worker restarts.
- Stop testing if memory grows without stabilizing, workers restart, or OCR backlog grows continuously.

No production load test has been performed. CI's 1 GiB/2 CPU container smoke test is a startup and routing check, not a capacity benchmark.

## 3. Monitoring, alerts and privacy-safe telemetry

Minimum telemetry:
- Request count and status code by route; do not use filenames or user-provided values as metric labels.
- Request duration histograms by route and response class.
- OCR in-flight count, semaphore wait duration, OCR processing duration and timeout/error counts.
- Process/container CPU, RSS memory, restarts, disk use and temporary-storage use.
- Health endpoint availability and deployment revision.
- Gateway 429, 413, 5xx and connection-timeout counts.

Initial alert candidates (tune after baseline collection):
- Any sustained health-check failure or repeated container restart.
- 5xx rate above 2% over five minutes with a minimum request volume.
- OCR p95 duration above the agreed service budget for ten minutes.
- Memory above 80% of the container limit or temporary disk above 75%.
- Sustained 429 spike, suspicious request bursts or repeated oversized uploads.

Privacy rules:
- Never log request bodies, uploaded file bytes, OCR raw text, candidate names, register numbers, course/grade fields, access tokens or full multipart metadata.
- Do not include filenames in metric labels or routine logs.
- Use random request IDs; avoid identifiers that can be linked back to a student.
- Keep operational logs access-controlled with a documented retention period.
- Verify host, gateway, APM, error-reporting and crash-dump settings independently; source-level inspection cannot prove third-party platform behavior.
- Do not send student content to external telemetry, analytics or LLM services.

## 4. Academic regulation approval gate

No engineer-only test can approve official university policy. Before enabling any calculation ruleset, obtain a documented independent review by a qualified academic/regulation reviewer.

The reviewer must verify:
1. Which regulation applies to each admission cohort and institution type, including University Departments, affiliated non-autonomous colleges and excluded autonomous-college cases.
2. Official amendment/revision applicability, transition provisions and cohort mapping.
3. AI & DS curriculum and exact course/credit catalogue provenance for the relevant institution and curriculum year.
4. Grade-point mapping, pass/fail treatment, GPA/CGPA inclusion and exclusion rules, arrears, withdrawal, revaluation and readmission handling.
5. Project, honours/minor, NCC, value-added and other special-case treatment.
6. Rounding, decimal precision, semester eligibility and cumulative-credit aggregation.
7. Every unresolved ambiguity and the exact official circular or written clarification that resolves it.

Required evidence: reviewer identity/role, review date, exact official document versions and page/section citations, signed decision record, test vectors and explicit approval for each ruleset/catalogue version.

Until this evidence exists, keep all rulesets disabled and calculation endpoints locked. Do not infer a general policy from an exception circular or from a catalogue that is merely extracted.

## 5. Representative OCR evaluation gate

The existing OCR regression suite is synthetic. It does not establish accuracy on real Anna University result sheets.

Evaluation corpus requirements:
- Obtain documents through a lawful, consented process with permission for evaluation.
- De-identify names, register numbers, QR codes and other personal identifiers before annotation where feasible.
- Include representative layouts, years, scan qualities, languages, photocopies, skew, stamps and image/PDF variants.
- Keep a strict separation between development and held-out evaluation documents.
- Have two independent annotators label ground-truth course code, grade, semester and relevant table association; adjudicate disagreements.
- Do not upload student documents to public repositories or issue trackers.

Report separately:
- Exact-match precision, recall and F1 for course codes and grades.
- Semester accuracy and row-association accuracy.
- Character error rate and word error rate for raw OCR text.
- False acceptance rate for incorrect fields and manual-review rate.
- Metrics by document/layout subgroup, not only one aggregate score.
- Confidence calibration and error rates by confidence band.

Acceptance thresholds must be approved before looking at held-out results. No threshold is claimed in this repository until a representative corpus and evaluation report exist. OCR output remains a candidate requiring manual review regardless.

## 6. Physical Android browser validation

Automated Chromium tests do not replace physical Android validation.

On at least one supported Android handset, test:
- Current Chrome and one additional supported browser if the target audience requires it.
- Portrait and landscape at common viewport sizes; browser zoom and system font scaling.
- Touch target size, keyboard focus, scrolling, modal behavior and screen-reader labels.
- File picker selection for PDF, JPG and PNG; cancellation, unsupported type and oversized file errors.
- Single upload and multi-file upload, slow mobile network, retry and interrupted connection behavior.
- Clear indication that extracted fields are unverified and must be reviewed.
- No accidental exposure of personal data in browser history, URL, notifications or screenshots.
- Accessibility contrast, focus order and readable error messages.

Record handset model, Android version, browser version, viewport, test date, screenshots with all personal data removed, and pass/fail outcomes. This gate remains open until a physical handset is tested.

## 7. Deployment and cost approval

Before provisioning, document:
- Hosting provider, region, data residency and processor/subprocessor terms.
- Instance size, minimum and maximum replicas, CPU/memory quotas and storage.
- Expected monthly cost, usage-based charges, bandwidth, log retention and backup charges.
- TLS, domain, DNS, secrets management and incident response ownership.
- Data retention/deletion procedure and support access controls.
- Backup/restore approach and recovery objectives.
- Rollback owner and stop conditions.

No paid service, public deployment, domain purchase or production data migration is authorized by this runbook. Obtain explicit user approval for the exact provider, region, plan and estimated recurring cost.

## 8. Release sign-off checklist

A release may proceed only when all of these are evidenced:
- [ ] Exact release commit has a successful full CI run.
- [ ] Gateway rate limits, request-size limits and timeouts are configured and tested.
- [ ] Worker/container quotas and representative OCR load tests pass.
- [ ] Privacy, logging, retention and infrastructure reviews are approved.
- [ ] Monitoring and alert routing are operational.
- [ ] Academic ruleset and catalogue approval is signed and version-specific.
- [ ] Representative OCR evaluation report meets pre-approved thresholds.
- [ ] Physical Android validation passes.
- [ ] Hosting target and recurring cost are approved.
- [ ] User explicitly authorizes production provisioning/deployment.

**Hard stop:** If any academic or privacy gate is unresolved, official calculation stays disabled and student records must not be used for production processing.
