---
type: process
universe: live
status: verified
verified_at: 2026-12-06
verified_revision: 9ec5392
consumes: [../objects/evaluation/snapshot.md, ../objects/delivery/report.md]
produces: [../objects/delivery/pr-status.md]
---

# Publish a PR result — GitHub manual dispatch

The trusted runner turns an eligible PR and evaluated head into a job summary and commit status.

## Input → Movement → Output

Dispatch from protected `main` with the number of an open same-repository PR targeting `main`. The wrapper binds the base and head, runs [local evaluation](evaluate-change.md) on those Git objects, and checks that the PR has not moved before publishing. The workflow produces a job summary and, when enabled, a [commit status](../objects/delivery/pr-status.md).

## Why this shape

Repository objects under review are input data, not runner code. Binding the report and final publication to the checked revisions limits stale success.

## Steps

1. Check the workflow branch, obtain the publisher token, and dispatch the trusted runner. See the [adoption workflow](../../examples/github/corpusci.yml#L19-L48). The [synthetic pilot](../../pilot/run.py#L9-L22) supplies a local staging service and can opt out of status publication.
2. Validate the PR and prepare the exact commits in a temporary bare repository, then run the CLI; see [`github.py:139–174`](../../corpusci/github.py#L139-L174) and [`github.py:209–226`](../../corpusci/github.py#L209-L226).
3. Write the report summary (or an incomplete summary if it is too large), then revalidate before publishing; see [`github.py:175–194`](../../corpusci/github.py#L175-L194) and [`github.py:111–127`](../../corpusci/github.py#L111-L127).

## If you change this

- **Hits:** The [adoption template](../../examples/github/corpusci.yml), [hosted pilot](../../.github/workflows/corpusci-pilot.yml), and [GitHub tests](../../tests/test_github.py) for revision validation, report consistency, and status publication.
- **Does not hit:** Changes confined to publisher eligibility do not alter [source judging](../objects/evaluation/review-decision.md) or local CLI results.

## Surfaces

A maintainer dispatches the run. Reviewers read the GitHub summary; GitHub consumes the status for branch protection when configured.

## See

[GitHub runner](../../corpusci/github.py)
