---
type: object
cluster: delivery
universe: live
status: verified
verified_at: 2026-12-15
verified_revision: 25f3073ddc
entity: ../../../corpusci/report.py
description: Structured results, human evidence, and exit status.
---

# Run report — `RunReport` and `RunError`

A local check emits machine-readable JSON and Markdown for the same checked revisions and outcome.

## Why this shape

The caller needs a durable decision and enough evidence to distinguish a skipped case from an incomplete or failing check.

## Shape

- Aggregation prioritizes incomplete checks over mismatches over unresolved expectation reviews. See [`gate.py:69–91`](../../../corpusci/gate.py#L69-L91) and the [exit code mapping](../../../corpusci/report.py#L14).
- Git reports retain schema v1 and real commit IDs. Saved-capture reports use schema v2 with corpus, adapter names and the verified source digests. Input/configuration errors produce an incomplete report rather than fabricated case results. See [`report.py:92–149`](../../../corpusci/report.py#L92-L149) and [`report.py:164–190`](../../../corpusci/report.py#L164-L190).

## Connected to

Joins [evidence](../evaluation/evidence.md), [source decisions](../evaluation/review-decision.md), and [staging answers](staging-answer.md). The [PR status publisher](pr-status.md) consumes Git reports only, not saved-capture reports or judge output.

## If you change this

- **Hits:** JSON schema, status or exit-code changes reach [GitHub report validation](../../../corpusci/github.py#L111-L127) and [CLI](../../../tests/test_cli.py) and [GitHub tests](../../../tests/test_github.py). Markdown-only changes reach the job summary and its size limit.
- **Does not hit:** Markdown layout alone does not change [gate precedence](../../../corpusci/gate.py#L69-L76) or the output of `source-id`.

## Surfaces

CLI automation reads JSON and exit codes; reviewers read Markdown or the GitHub job summary.

## See

[Report renderer](../../../corpusci/report.py)
