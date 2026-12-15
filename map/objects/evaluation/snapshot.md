---
type: object
cluster: evaluation
universe: live
status: verified
verified_at: 2026-12-15
verified_revision: 25f3073ddc
entity: ../../../corpusci/snapshot.py
description: Git or captured documents, cases, review records, and their digests.
---

# Knowledge snapshot — `Snapshot`, `Capture`, `Case`, and `Retention`

A snapshot binds source and evaluation inputs to the exact corpus being checked. Git reads a commit; PostgreSQL and S3 save release text before the check.

## Why this shape

Source and evaluation identities are separate: correcting an expected answer can invalidate a retention decision without requiring a new document index.

## Shape

- Adapters read stable document IDs and exact text. Git reads committed Markdown; capture mode persists a versioned document map with a verified source digest. See [`sources/git.py:64–95`](../../../corpusci/sources/git.py#L64-L95) and [`capture.py:67–132`](../../../corpusci/capture.py#L67-L132).
- Cases live separately from captures and in the same revision as the documents for legacy Git checks. Cases and optional retention records have stable case IDs and separate byte digests. See [`snapshot.py:81–111`](../../../corpusci/snapshot.py#L81-L111).

## Connected to

The source digest is consumed by the [staging answer contract](../delivery/staging-answer.md). Case IDs join base and candidate [evidence selection](evidence.md); source and case digests scope [review decisions](review-decision.md).

## If you change this

- **Hits:** The [CLI](../../../corpusci/__main__.py#L118-L181), the [pilot's index metadata](../../../pilot/staging.py#L18-L21), and the [Git snapshot](../../../tests/test_snapshot.py), [capture](../../../tests/test_capture.py) and [CLI](../../../tests/test_cli.py) tests.
- **Does not hit:** The benchmark's separate [frozen snapshot schema](../validation/benchmark.md).

## Surfaces

Maintainers run against commits or capture proposed knowledge from Git, PostgreSQL, or a published S3 prefix. Snapshot-mode staging and CorpusCI both consume the saved text instead of rereading the source.

## See

[Snapshot source](../../../corpusci/snapshot.py)
