# Stage 2 — Machine-readable reference registry and integrity tests

## Deliverables

- `backend/app/data/reference_registry/registry.schema.json`: JSON Schema Draft 2020-12 contract.
- `backend/app/data/reference_registry/registry.json`: versioned manifest for the four existing AI & DS catalogue versions.
- `backend/app/services/reference_registry.py`: fail-closed validator for the manifest and existing catalogue row format.
- `backend/tests/test_reference_registry.py`: integrity regression tests.

## Migration approach

The manifest references existing catalogue files instead of copying or rewriting their academic rows. This preserves the current source-backed data and lets programmes migrate one at a time. Each entry has an immutable programme + regulation + revision + curriculum identity. A later regulation amendment must receive a new catalogue ID and curriculum version; it must not overwrite a prior version.

## Enforced invariants

- The supported institution scope is exactly `affiliated_non_autonomous`.
- Autonomous and University Department scopes are explicit exclusions.
- Every catalogue row has an HTTPS source URL, source section/clause and positive 1-based PDF page.
- Course codes are unique within their semester in a catalogue.
- Credits are finite decimals in the supported range.
- Verified non-credit rows must be zero-credit and GPA-ineligible.
- A provisional median cannot be stored as a verified catalogue credit.
- Manifest catalogue IDs, programme/regulation/revision/curriculum identities are unique.
- Manifest and catalogue regulation IDs must agree.
- Stage 2 does not enable calculations or change the existing API resolver.

## Running locally

From `backend/`:

```bash
pytest -q tests/test_reference_registry.py
pytest -q
```

The manifest is an incremental registry foundation, not evidence that all Anna University departments have been collected or verified. Current entries are AI & DS only and retain their existing coverage statuses.
