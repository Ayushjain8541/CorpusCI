---
type: object
cluster: validation
universe: live
status: verified
verified_at: 2026-12-06
verified_revision: 9ec5392
entity: ../../../validation/README.md
description: Pinned inputs, provisional labels, and reproducible benchmark results.
---

# Validation benchmark — frozen inputs and results

The research harness measures evidence selection and stale-expectation review policies outside the production gate.

## Why this shape

Pinned sources and provisional labels make policy comparisons inspectable. Recorded predictions and metrics preserve what was measured without making experimental link tracking a live feature.

## Shape

- The [validation guide](../../../validation/README.md#review-packet) distinguishes case inputs, audited labels and manifests; it documents where new runs and recorded results live.
- The [stale-expectation protocol](../../../validation/data/stale/PROTOCOL.md) owns the frozen policy and scoring contract. The [follow-up report](../../../validation/FOLLOWUP_VALIDATION.md#reproduce-and-inspect) links reruns and the resulting metrics.

## Connected to

The research harness shares [retrieval primitives](../evaluation/evidence.md) with the product, not the product's [staging answer](../delivery/staging-answer.md) protocol.

## If you change this

- **Hits:** Dataset and protocol changes touch the appropriate [evidence runner](../../../validation/run.py) or [stale runner](../../../validation/stale_run.py), [validation tests](../../../validation/tests/), and the interpretation of tracked results. Preserve the provenance of historical runs.
- **Does not hit:** Editing a benchmark label or recorded prediction does not change the runtime [snapshot loader](../../../corpusci/snapshot.py#L149-L189) or PR check.

## Surfaces

Researchers maintain pinned data and run the benchmarks; contributors use the recorded results to inform, not define, product behavior.

## See

[Validation guide](../../../validation/README.md)
