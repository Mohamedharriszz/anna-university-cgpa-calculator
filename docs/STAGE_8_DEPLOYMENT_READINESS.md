# Stage 8 — Deployment readiness and final handover

**Status:** Deployment preparation started. Public deployment is intentionally blocked pending explicit user approval and mandatory pre-production controls.

## Current deployment assets

- Container definition: `backend/Dockerfile`.
- Runtime: Python 3.12 slim with Tesseract OCR and the FastAPI application.
- Frontend: static AURA HTML copied into the backend image and served by FastAPI.
- Health probe: `GET /health`.
- CI: GitHub Actions compiles Python, validates frontend JavaScript, runs Chromium browser tests and runs the backend regression suite.
- Current Stage 7 CI evidence: run #277 passed (7 Chromium tests; 218 backend tests).

## Deployment blockers — do not bypass

| Gate | Status | Required action |
|---|---|---|
| Production gateway rate limiting | Not configured | Configure gateway/reverse-proxy rate limits and abuse thresholds |
| Request/connection timeouts | Not configured | Set bounded request, upstream and connection timeouts |
| Monitoring and alerting | Not configured | Add health, latency, error, resource and abuse monitoring |
| Log privacy review | Required | Confirm request bodies, OCR text and student data are never logged |
| OCR resource isolation | Required | Bound worker concurrency, memory and CPU; test worst-case PDF/OCR load |
| Independent academic regulation audit | Outstanding | Verify regulation interpretation, transitions, grade mappings, GPA exclusions and special cases |
| Representative labelled OCR evaluation | Outstanding | Evaluate on a consented, representative grade-sheet corpus; report field-level accuracy and error rates |
| Data protection and retention review | Required | Confirm upload lifecycle, temporary file cleanup, storage, access and retention behavior |
| Physical Android validation | Outstanding | Test actual handset browser, file picker, touch interactions and responsive rendering |
| Deployment target and cost approval | Not supplied | Confirm hosting target, region, plan and any recurring cost before provisioning |

## Safe pre-deployment checks

1. Build the image from repository root using `docker build -f backend/Dockerfile -t anna-cgpa .`.
2. Start locally and verify `GET /health` and the AURA frontend route.
3. Run synthetic PDF extraction and unsupported-file rejection tests.
4. Confirm uploads are not persisted and temporary resources are closed.
5. Run the full CI suite on the exact release commit.
6. Perform a security review of public exposure, CORS, gateway controls, logs and resource limits.
7. Obtain explicit approval before creating or deploying any public service.

## Academic calculation prohibition

Every official ruleset and catalogue remains disabled. The service must not present GPA/CGPA values as official or enable calculation until independent regulation and catalogue approval is complete. Source-verified course rows, OCR output, cohort resolution and synthetic tests are not substitutes for that approval.

## Handover state

- Stage 7 automated engineering acceptance: passed.
- Container build recipe: present; an actual image build/runtime smoke test is still required.
- Public service: not deployed.
- Production gateway: not configured.
- Official CGPA calculation: locked.
- PR #2: draft and unmerged.

Stage 8 can progress through local container verification and deployment planning without public exposure. Production provisioning or deployment requires explicit approval and completion of the mandatory blockers above.

## Container and CI verification (2026-12-20)

- Added a Docker image build step to GitHub Actions.
- Backend CI run #281 (50542412973) passed on commit 4e1a06c2f3f5044355ad828367ec744bfa73ed60.
- Container image build: passed (image built in CI only; not published).
- Chromium browser suite: 7 passed.
- Backend suite: 218 passed, 1 non-blocking Starlette/httpx deprecation warning.
- Python compilation and frontend JavaScript validation: passed.
- This confirms the Dockerfile builds; it does not establish production runtime load, security, gateway or OCR resource readiness.


## Container runtime verification

- Fixed the Docker image's frontend copy location to match the FastAPI frontend path inside the container.
- Added a CI runtime smoke test that starts the built image, retries transient socket-startup errors, checks GET /health, and fetches the AURA frontend route.
- Backend CI run #286 (50542885303) passed on commit d57c293b7d87526748272c8e47b2075f0da7aa1e.
- Container build: passed. Container runtime /health and frontend route: passed. Chromium: 7 passed. Backend: 218 passed with one non-blocking deprecation warning.
- This verifies basic startup and routing only; it is not a load, penetration, resource-exhaustion or production gateway test.
