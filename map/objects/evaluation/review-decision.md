---
type: object
cluster: evaluation
universe: live
status: verified
verified_at: 2026-12-06
verified_revision: 9ec5392
entity: ../../../corpusci/review.py
description: Source-only findings, citation checks, and scoped retention decisions.
---

# Expectation review — `SourceDecision`

A source decision states whether the selected passages support an expected answer before staging is asked anything.

## Why this shape

A plausible staging answer cannot approve a stale expectation. A retention keeps a known finding only for the inputs and verdict that were reviewed.

## Shape

- The source judge returns a verdict and cited evidence IDs. Supported decisions need a citation; no evidence produces an uncertain decision without calling the judge. Invalid responses become errors, not retainable findings. See [`review.py:41–81`](../../../corpusci/review.py#L41-L81).
- The retention key covers the candidate source and case digests, the case record and the verdict; see [`review.py:32–38`](../../../corpusci/review.py#L32-L38).

## Connected to

Consumes [candidate evidence](evidence.md) and [snapshot](snapshot.md) identity; the [gate](../../../corpusci/gate.py#L50-L58) will only reach staging for supported or retained expectations.

## If you change this

- **Hits:** Source judge outcomes, which cases reach staging, and the interpretation of existing retention records. Start with [review tests](../../../tests/test_review.py) and [gate tests](../../../tests/test_gate.py).
- **Does not hit:** A change confined to retention keys does not change the [Markdown source digest](../../../corpusci/snapshot.py#L123-L126) used to identify the staging index.

## Surfaces

The judge proposes a verdict; the contributor writes a retention; the gate checks the exact key and the reviewer reads the report.

## See

[Source review implementation](../../../corpusci/review.py)
