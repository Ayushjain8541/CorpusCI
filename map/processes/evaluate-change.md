---
type: process
universe: live
status: verified
verified_at: 2026-12-15
verified_revision: 25f3073ddc
consumes: [../objects/evaluation/snapshot.md, ../objects/delivery/staging-answer.md]
produces: [../objects/delivery/report.md]
---

# Evaluate a change — `corpusci check`

CorpusCI turns two Git commits or two saved knowledge captures and a staged answer endpoint into a reviewable verdict for the candidate.

## Input → Movement → Output

Supply base and candidate inputs, judge and staging configuration, and a new output directory. Git mode reads evaluation inputs from the commits; saved-capture mode takes separate base/head cases and optional candidate reviews. The gate finds affected cases, reviews source evidence, then checks eligible staging answers. The output is a [run report](../objects/delivery/report.md) and a CLI exit status.

## Why this shape

Source review must happen before answer comparison: a correct answer to newly changed docs can still look like a regression against an outdated expectation.

## Steps

1. Load both [snapshots](../objects/evaluation/snapshot.md). For saved captures, check their digests and corpus names before opening the service clients. See [`__main__.py:118–171`](../../corpusci/__main__.py#L118-L171).
2. Select [cases and evidence](../objects/evaluation/evidence.md), obtain [source decisions](../objects/evaluation/review-decision.md), then check [staging](../objects/delivery/staging-answer.md) where source review permits. See [`gate.py:35–91`](../../corpusci/gate.py#L35-L91).
3. Write both reports and return the mapped result in [`__main__.py:174–181`](../../corpusci/__main__.py#L174-L181).

## If you change this

- **Hits:** The [Git and saved-capture walkthroughs](../../tests/test_cli.py) and the [GitHub wrapper](../../corpusci/github.py#L168-L173), which invokes Git mode.
- **Does not hit:** `capture` and `source-id` don't call the gate or require the judge or staging service. See [`__main__.py:184–213`](../../corpusci/__main__.py#L184-L213).

## Surfaces

A maintainer or release pipeline runs the CLI directly; the trusted GitHub wrapper invokes Git mode after preparing the inputs.

## See

[CLI implementation](../../corpusci/__main__.py)
