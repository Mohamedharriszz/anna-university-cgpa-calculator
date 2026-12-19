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

## Deployment blockers — do not bypass

| Gate | Status | Required action |
|---|---|---|
| Production gateway rate limiting | Not configured | Configure gateway/reverse-proxy rate limits and abuse thresholds |
| Request/connection timeouts | Partially addressed in app server | Set bounded gateway, upstream and connection timeouts |
| Monitoring and alerting | Not configured | Add health, latency, error, resource and abuse monitoring |
| Log privacy review | Required | Confirm request bodies, OCR text and student data are never logged |
| OCR resource isolation | Partially addressed in CI only | Establish production worker concurrency, CPU/memory quotas and worst-case PDF/OCR load tests |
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
