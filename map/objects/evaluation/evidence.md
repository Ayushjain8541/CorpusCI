---
type: object
cluster: evaluation
universe: live
status: verified
verified_at: 2026-12-15
verified_revision: 655a160273
entity: ../../../corpusci/impact.py
description: Why a case is selected and which candidate passages the judge sees.
---

# Case impact and evidence — `Impact` and `Evidence`

An impact records why a case needs checking and ties the candidate excerpts to source paths and lines.

## Why this shape

Candidate and base retrieval can differ even if the evaluation case does not. Searching changed documents separately can surface edits outside the main retrieved results.

## Shape

- `find_impacts` tracks case changes, compares retrieved evidence, and looks at the changed-document indexes; removed cases are recorded but not judged. The outgoing excerpts come from the candidate, not the base. See [`impact.py:64–105`](../../../corpusci/impact.py#L64-L105).
- Evidence records a stable document ID, line range and text. Only Git commit checks can link to immutable GitHub lines; saved captures display the checked excerpts without linking to mutable sources. See [`report.py:84–91`](../../../corpusci/report.py#L84-L91) and [`report.py:167–175`](../../../corpusci/report.py#L167-L175).

## Connected to

Consumes [knowledge snapshots](snapshot.md); supplies the excerpts behind [source review](review-decision.md) and the [run report](../delivery/report.md).

## If you change this

- **Hits:** Changes to impact rules affect the cases reaching the [gate](../../../corpusci/gate.py#L44-L54) and [impact tests](../../../tests/test_impact.py). Changes in shared [retrieval](../../../corpusci/retrieval.py) also reach the benchmark's [evidence adapter](../../../validation/evidence.py#L3) and [stale benchmark](../../../validation/stale.py#L9).
- **Does not hit:** A change confined to `find_impacts` does not change the synthetic staging app's [SQLite index](../../../pilot/staging.py#L17-L40).

## Surfaces

The local check runs selection. Reviewers read evidence and skip reasons in the report.

## See

[Impact source](../../../corpusci/impact.py)
