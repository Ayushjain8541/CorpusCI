---
type: object
cluster: delivery
universe: live
status: verified
verified_at: 2026-12-06
verified_revision: 9ec5392
entity: ../../../corpusci/github.py
description: Exact-head status, report compatibility, and workflow contexts.
---

# PR commit status — `Pull` and `publish_if_current`

The GitHub integration publishes the report's result on the exact eligible PR head.

## Why this shape

A previous head's success must not become success for a new head. Runner code and publisher credentials belong to the trusted workflow, not the candidate revision.

## Shape

- The adoption workflow uses `corpusci/mvp`; the synthetic pilot uses `corpusci/pilot`. See [`github.py:21–27`](../../../corpusci/github.py#L21-L27) and [`pilot/run.py:18–22`](../../../pilot/run.py#L18-L22).
- Publication checks report schema, revisions and PR freshness. The runner prepares Git objects without running candidate code, and maps the report result to a commit status. See [`github.py:111–154`](../../../corpusci/github.py#L111-L154) and [`github.py:205–232`](../../../corpusci/github.py#L205-L232).

## Connected to

Consumes a [run report](report.md); produced by [GitHub dispatch](../../processes/publish-pr-result.md).

## If you change this

- **Hits:** The [adoption workflow](../../../examples/github/corpusci.yml), the [synthetic workflow](../../../.github/workflows/corpusci-pilot.yml), [GitHub tests](../../../tests/test_github.py), and adopters' required status configurations if the check name changes.
- **Does not hit:** A status-context rename does not affect [local verdicts or exit codes](../../../corpusci/__main__.py#L65-L72).

## Surfaces

A workflow maintainer dispatches the check. A dedicated GitHub App publishes the status. GitHub branch protection independently applies human-review requirements.

## See

[GitHub runner and publisher](../../../corpusci/github.py)
