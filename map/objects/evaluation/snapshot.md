---
type: object
cluster: evaluation
universe: live
status: verified
verified_at: 2026-12-06
verified_revision: 9ec5392
entity: ../../../corpusci/snapshot.py
description: Committed Markdown, cases, review records, and their digests.
---

# Git snapshot — `Snapshot`, `Case`, and `Retention`

A snapshot binds the source and evaluation inputs to a base or candidate commit, not to the runner's working tree.

## Why this shape

Source and evaluation identities are separate: correcting an expected answer can invalidate a retention decision without requiring a new document index.

## Shape

- Markdown is read from Git blobs. The source digest is derived from sorted path-to-content hashes; see [`snapshot.py:91–126`](../../../corpusci/snapshot.py#L91-L126).
- Cases have stable unique IDs, questions, and expected answers. The optional retention file has case IDs, review keys, and reasons. Both have separate digests; see [`snapshot.py:149–189`](../../../corpusci/snapshot.py#L149-L189).

## Connected to

The source digest is consumed by the [staging answer contract](../delivery/staging-answer.md). Case IDs join base and candidate [evidence selection](evidence.md); source and case digests scope [review decisions](review-decision.md).

## If you change this

- **Hits:** The loaders and `source-id` in the [CLI](../../../corpusci/__main__.py#L40-L84), the [pilot's index metadata](../../../pilot/staging.py#L17-L19), and [snapshot](../../../tests/test_snapshot.py) and [CLI tests](../../../tests/test_cli.py).
- **Does not hit:** The benchmark's [frozen snapshot schema](../validation/benchmark.md); it is not loaded by `read_snapshot`.

## Surfaces

Maintainers write committed inputs; the CLI and GitHub runner read their serialized form.

## See

[Snapshot source](../../../corpusci/snapshot.py)
