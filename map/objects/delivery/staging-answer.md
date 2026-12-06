---
type: object
cluster: delivery
universe: live
status: verified
verified_at: 2026-12-06
verified_revision: 9ec5392
entity: ../../../corpusci/app.py
description: Answer endpoint request, response, and reported index provenance.
---

# Staging answer — `AppResponse`

The adapter returns the app's answer and the digest of the index that actually answered the request.

## Why this shape

The requested index and the one the app used can differ. Even the correct index can accompany an obsolete answer, so index identity and answer meaning need separate checks.

## Shape

- The request carries `question` and `source_sha256`; the response carries `answer` and `indexed_source_sha256`. The adapter validates the answer and digest; see [`app.py:41–63`](../../../corpusci/app.py#L41-L63).
- The gate checks the reported digest before judging the answer. An index mismatch is incomplete regardless of the answer text; see [`gate.py:57–68`](../../../corpusci/gate.py#L57-L68).

## Connected to

The expected digest comes from the candidate [snapshot](../evaluation/snapshot.md); reported provenance and the answer outcome go into the [report](report.md).

## If you change this

- **Hits:** Adopter staging endpoints, the [synthetic pilot adapter](../../../pilot/staging.py#L60-L94), the [public HTTP example](../../../README.md#2-stage-the-candidate-index), and [gate](../../../tests/test_gate.py), [CLI](../../../tests/test_cli.py) and [pilot staging tests](../../../tests/test_pilot_staging.py).
- **Does not hit:** A change confined to app JSON parsing does not change how the [source judge](../evaluation/review-decision.md) decides whether an expectation is supported.

## Surfaces

CorpusCI sends the request; the adopter's staging app or synthetic pilot produces the response. CorpusCI checks reported provenance; it does not inspect index contents.

## See

[Staging adapter source](../../../corpusci/app.py)
