# Reviewer approval security design

**Status:** Design and release-gate decision. Not an implementation or authorization to enable calculation.

## 1. Current-state finding

The current extraction endpoints process uploaded documents in memory and return OCR candidates. The frontend review controls are browser-local. The backend has no reviewer identity provider, no authenticated reviewer role, no durable approval store, and no server-side binding between a reviewed record set and a later calculation request.

A checkbox, browser state, exported JSON file, or client-supplied `reviewed=true` value is not an approval credential. A browser session cannot be treated as an auditable approval record.

The current no-persistence policy is deliberate: student uploads and OCR output are not stored by the application. This design must not quietly introduce storage of raw marksheets, OCR text, names, grades, or course rows.

## 2. Security decision

Do not implement a home-grown password, shared reviewer secret, unsigned approval flag, or process-local approval dictionary. Do not use Render's ephemeral filesystem as a durable audit store. Do not accept reviewer identity from request fields or trust a user-supplied email address.

A durable approval feature is blocked until both of these infrastructure dependencies are explicitly provisioned and configured:

1. A managed identity provider that supports OIDC/OAuth 2.0, verified server-side tokens, reviewer role assignment, account revocation, and MFA policy.
2. A durable transactional datastore with restricted service credentials, backups/retention controls, and an append-only approval-event model.

Provider selection, environment secrets, and data-retention configuration must be approved before implementation. No student content should be persisted as part of this feature.

## 3. Proposed data-minimised approval record

Persist only metadata necessary to prove what was approved:

- opaque random submission identifier;
- cryptographic digest of the canonical reviewed candidate set (SHA-256);
- digest/version of the applicable catalogue and ruleset snapshot;
- reviewer subject identifier from the verified identity token (not a client-provided name);
- decision: approve or reject;
- server-generated UTC timestamp;
- approval policy version;
- idempotency key / event identifier;
- optional short reviewer rationale, with a strict length limit and instruction not to enter student personal data.

Do not persist uploaded files, OCR text, student names, registration numbers, grades, course rows, or image data in this approval store. The digest must be computed server-side over a canonical serialization with deterministic field ordering and unambiguous encoding.

A digest is not anonymisation and may still be linkable. Restrict access, define retention, and avoid exposing digests in public responses or logs.

## 4. Required trust flow

1. The client obtains an identity-provider session; the backend independently verifies token signature, issuer, audience, expiry, not-before, and allowed algorithm.
2. The backend derives reviewer identity and role only from verified claims. Only an explicitly assigned reviewer role may approve.
3. OCR output remains review-only. The server creates an opaque submission handle and canonical digest for the exact candidate set under review. Any edit creates a new digest/version and invalidates prior approval.
4. The reviewer submits an explicit approve/reject decision against the opaque handle and digest. The backend rechecks ownership/scope, role, expiry, CSRF/origin protections, and idempotency.
5. The backend appends a metadata-only approval event. Updates and deletions must not rewrite historical decisions; corrections are new events.
6. Any future calculation endpoint must independently load and validate the approval record and compare the exact submission digest, catalogue digest, ruleset, reviewer policy, and approval state. Client booleans are never authoritative.
7. A change to any course row, grade normalization, credit, semester, attempt selection, catalogue version, or ruleset invalidates the approval and requires a new review.

## 5. Mandatory abuse and integrity tests

Before production use, add tests for:

- missing, malformed, expired, wrong-issuer, wrong-audience, and invalid-signature tokens;
- non-reviewer and revoked reviewer identities;
- client-supplied identity spoofing;
- approval replay and duplicate idempotency keys;
- cross-submission and cross-user approval access;
- digest mismatch after any row or catalogue change;
- approval expiry and revocation;
- concurrent approvals and append-only event ordering;
- datastore outage / timeout (fail closed);
- CSRF and disallowed-origin requests;
- logs and error responses containing no student content or credentials;
- restart / multi-worker persistence verification.

All negative cases must fail closed. A datastore or identity-provider outage must never fall back to browser state or an in-memory approval.

## 6. Calculation boundary

The current calculation release gate remains authoritative. Even a valid reviewer approval must not enable calculation while the regulation, complete programme catalogue, academic-case handling, and independent academic verification gates remain closed.

The calculation endpoint must continue rejecting requests while `calculation_api_ready` is false or the ruleset/catalogue is not approved. Reviewer approval is an additional control, not a substitute for academic approval.

## 7. Implementation prerequisites

- [ ] Select and approve the identity provider and reviewer provisioning model.
- [ ] Select and approve the durable datastore and retention/deletion policy.
- [ ] Configure production secrets outside source control.
- [ ] Define reviewer role ownership, revocation, and MFA requirements.
- [ ] Threat-model submission handles, digest canonicalisation, approval replay, and privacy.
- [ ] Implement backend verification and append-only metadata records.
- [ ] Add unit, integration, concurrency, and browser tests.
- [ ] Verify restart and multi-instance durability in the actual hosting environment.
- [ ] Complete privacy/log review before enabling the feature.

**Release decision:** reviewer approval remains unavailable and calculation remains locked until the prerequisites and tests above are satisfied.
