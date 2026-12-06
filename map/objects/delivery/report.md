---
type: object
cluster: delivery
universe: live
status: verified
verified_at: 2026-12-06
verified_revision: 9ec5392
entity: ../../../corpusci/report.py
description: Structured results, human evidence, and exit status.
---

# Run report — `RunReport` and `RunError`

A local check emits machine-readable JSON and Markdown for the same checked revisions and outcome.

## Why this shape

The caller needs a durable decision and enough evidence to distinguish a skipped case from an incomplete or failing check.

## Shape

- Aggregation prioritizes incomplete checks over mismatches over unresolved expectation reviews. See [`gate.py:71–93`](../../../corpusci/gate.py#L71-L93) and the [exit code mapping](../../../corpusci/report.py#L14).
- The renderer includes case details, coverage and revision identifiers. An input/configuration `RunError` produces an incomplete report rather than fabricated case results. See [`report.py:34–113`](../../../corpusci/report.py#L34-L113) and [`report.py:128–136`](../../../corpusci/report.py#L128-L136).

## Connected to

Joins [evidence](../evaluation/evidence.md), [source decisions](../evaluation/review-decision.md), and [staging answers](staging-answer.md). The [PR status publisher](pr-status.md) consumes the report, not the judge output directly.

## If you change this

- **Hits:** JSON schema, status or exit-code changes reach [GitHub report validation](../../../corpusci/github.py#L111-L127) and [CLI](../../../tests/test_cli.py) and [GitHub tests](../../../tests/test_github.py). Markdown-only changes reach the job summary and its size limit.
- **Does not hit:** Markdown layout alone does not change [gate precedence](../../../corpusci/gate.py#L71-L78) or the output of `source-id`.

## Surfaces

CLI automation reads JSON and exit codes; reviewers read Markdown or the GitHub job summary.

## See

[Report renderer](../../../corpusci/report.py)
