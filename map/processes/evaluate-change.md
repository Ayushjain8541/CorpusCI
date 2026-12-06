---
type: process
universe: live
status: verified
verified_at: 2026-12-06
verified_revision: 9ec5392
consumes: [../objects/evaluation/snapshot.md, ../objects/delivery/staging-answer.md]
produces: [../objects/delivery/report.md]
---

# Evaluate a change — `corpusci check`

CorpusCI turns two committed revisions and a staged answer endpoint into a reviewable verdict for the candidate.

## Input → Movement → Output

Supply the repository, base and candidate commits, judge and staging configuration, and a new output directory. The gate finds affected cases, reviews source evidence, then checks eligible staging answers. The output is a [run report](../objects/delivery/report.md) and a CLI exit status.

## Why this shape

Source review must happen before answer comparison: a correct answer to newly changed docs can still look like a regression against an outdated expectation.

## Steps

1. Load both [snapshots](../objects/evaluation/snapshot.md) and construct the service clients in [`__main__.py:40–63`](../../corpusci/__main__.py#L40-L63).
2. Select [cases and evidence](../objects/evaluation/evidence.md), obtain [source decisions](../objects/evaluation/review-decision.md), then check [staging](../objects/delivery/staging-answer.md) where source review permits. See [`gate.py:37–93`](../../corpusci/gate.py#L37-L93).
3. Write both reports and return the mapped result in [`__main__.py:65–72`](../../corpusci/__main__.py#L65-L72).

## If you change this

- **Hits:** The [refund walkthrough](../../tests/test_cli.py#L117-L135) and the [GitHub wrapper](../../corpusci/github.py#L167-L171), which invokes the same CLI.
- **Does not hit:** The `source-id` subcommand does not call the gate or require either service; see [`__main__.py:75–84`](../../corpusci/__main__.py#L75-L84).

## Surfaces

A maintainer runs the CLI directly; the trusted GitHub wrapper also invokes it after preparing the inputs.

## See

[CLI implementation](../../corpusci/__main__.py)
