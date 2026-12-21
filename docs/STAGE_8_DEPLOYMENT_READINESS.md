# Stage 8 — Deployment readiness and final handover

**Status:** Deployment preparation only. Public deployment remains blocked pending explicit user approval and mandatory pre-production controls.

## Container hardening completed

- Python 3.12 slim runtime with Tesseract OCR and required native libraries.
- Dedicated unprivileged runtime identity: UID/GID 10001; application process does not run as root.
- Application code and installed dependencies are not writable by the runtime identity.
- Apt package lists are removed after installation; pip cache is disabled.
- Uvicorn uses bounded keep-alive and graceful-shutdown timeouts.
- Image includes a Docker health check against `GET /health`.
- Temporary processing uses `/tmp`; a production runtime should mount a bounded, ephemeral writable tmpfs there when using a read-only root filesystem.
- CI starts the image with explicit memory, CPU and PID limits and verifies the configured non-root identity and health check.
- These are safer container defaults, not a substitute for production orchestration, isolation, threat modelling or load testing.

## Static upload privacy and request-path audit

- The current extraction path reads uploads into bounded in-memory byte buffers; the extractor uses in-memory BytesIO/PyMuPDF streams and does not create application-managed upload files or persist student documents to a database.
- The single-file and batch endpoints close each UploadFile in finally; the PDF reader stream and PyMuPDF document are closed in the extractor cleanup path.
- The inspected OCR and extraction modules do not explicitly log request bodies, OCR text, names, grades or candidate fields.
- This is a source-level review of the current application path, not a deployed-runtime or infrastructure audit. Reverse proxies, platform request logs, crash dumps, swap, backups and host-level telemetry remain outside this repository-level guarantee.
- The API currently has no CORS middleware. Keep frontend/API same-origin unless a narrowly scoped origin allowlist is designed and reviewed; do not enable wildcard credentialed CORS.
- The API still accepts up to 50 MiB request bodies and 12 MiB per file; production ingress must enforce equivalent or stricter limits before buffering, and must configure request-body, idle, upstream and total processing timeouts.
- Upload bytes and OCR output necessarily remain in process memory while a request is being processed. Production deployment must use ephemeral bounded storage if any dependency writes temporary data, disable core dumps where feasible, and define a documented retention/incident policy.

## Deployment blockers — do not bypass

| Gate | Status | Required action |
|---|---|---|
| Production gateway rate limiting | Template documented; not provisioned | Apply and validate the reviewed gateway configuration in the approved hosting environment |
| Request/connection timeouts | App-server defaults and gateway template documented | Apply and validate gateway/upstream timeouts in the selected environment |
| Monitoring and alerting | Requirements and alert candidates documented; not provisioned | Select monitoring provider, configure dashboards and alert routing after hosting approval |
| Log privacy review | Required | Confirm request bodies, OCR text and student data are never logged |
| OCR resource isolation | Application concurrency and request limits implemented; production quotas/load tests outstanding | Configure orchestrator CPU/memory/PID limits and run representative worst-case load tests |
| Independent academic regulation audit | Outstanding | Verify regulation interpretation, transitions, grade mappings, GPA exclusions and special cases |
| Representative labelled OCR evaluation | Outstanding | Evaluate on a consented, representative grade-sheet corpus; report field-level accuracy and error rates |
| Data protection and retention review | Required | Confirm upload lifecycle, temporary file cleanup, storage, access and retention behavior |
| Physical Android validation | Outstanding | Test actual handset browser, file picker, touch interactions and responsive rendering |
| Deployment target and cost approval | Not supplied | Confirm hosting target, region, plan and any recurring cost before provisioning |

## Safe pre-deployment checks

1. Build from repository root: `docker build -f backend/Dockerfile -t anna-cgpa .`.
2. Verify image runs as UID/GID 10001 and has a health check.
3. Start with explicit memory, CPU and PID limits; verify `GET /health` and the AURA frontend route.
4. Confirm OCR requests execute in the thread pool with a per-process concurrency cap of two; size the number of server workers against total memory and CPU.
5. Run synthetic PDF extraction and unsupported-file rejection tests.
6. Confirm uploads are not persisted and temporary resources are closed.
7. Run the full CI suite on the exact release commit.
8. Review public exposure, CORS, gateway controls, logs, dependency updates and resource limits.
9. Obtain explicit approval before creating or deploying any public service.

## Academic calculation prohibition

Every official ruleset and catalogue remains disabled. The service must not present GPA/CGPA values as official or enable calculation until independent regulation and catalogue approval is complete. Source-verified course rows, OCR output, cohort resolution and synthetic tests are not substitutes for that approval.

## Handover state

- Stage 7 automated engineering acceptance: passed.
- Container build/runtime smoke test: passed in CI on the previously verified code commit.
- Non-root container and health-check configuration: verified by CI on the latest hardening commit.
- OCR admission control and event-loop isolation: implemented; synthetic regression tests pending CI.
- Public service: not deployed.
- Production gateway: not configured.
- Official CGPA calculation: locked.
- PR #2: draft and unmerged.


## Final repository-side CI verification — 2026-12-20

The earlier handover bullets above that describe OCR regression tests as pending are superseded by the completed CI run below.

- GitHub Actions run #301 (`50544124168`) passed on `160655f95b7d3a873be73843f8f956c008b56fd6`.
- Backend regression suite: **220 passed**, one non-blocking Starlette/httpx deprecation warning.
- Chromium browser suite: **7 passed**.
- Python compilation and frontend JavaScript validation: passed.
- Docker image build, security-default verification and runtime smoke test: passed.
- CI verified the configurable Uvicorn concurrency setting and non-root container defaults.

This closes the repository-side CI verification for that exact commit only. It does not close any external deployment gate. The evidence-based checklist and required closure artifacts are now tracked in [`RELEASE_GATE_TRACKER.md`](RELEASE_GATE_TRACKER.md). G2–G10 remain blocked until actual hosting, independent review, authorized evaluation data and physical-device evidence are supplied. Calculation remains disabled; no production deployment or paid resource has been provisioned.


### Documentation candidate re-verification — 2026-12-20

The release-gate tracker update was also verified by GitHub Actions run #303 (`50545201125`) on commit `dc5e245c50b9680c2571395c6f1cb56946afa6f5`. The run passed: **220 backend tests**, **7 Chromium tests**, Python/JavaScript validation, Docker build, container security checks and runtime smoke test. This is the latest verified candidate before this documentation-only follow-up. The tracker records the verified commit and evidence. Any further commit must receive its own successful full CI run before it can be treated as a verified candidate.


### Latest exact-candidate CI verification — 2026-12-20

- GitHub Actions run #305 (`50545427532`) passed on `b0e5be6779656dbaefc65e96b6b910473a5ca38a`.
- Backend regression suite: **220 passed**, with one non-blocking Starlette/httpx deprecation warning.
- Chromium browser suite: **7 passed**.
- Python compilation and frontend JavaScript validation: passed.
- Docker build, container security-default verification and runtime smoke test: passed.
- This supersedes the earlier #301/#303 evidence as the latest exact-candidate verification. It does not close external gates G2–G10.
