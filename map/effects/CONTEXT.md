# Change-impact routes — what to open before editing

| If changing… | Start with | Then open if relevant |
| --- | --- | --- |
| Knowledge adapter, capture format, case schema, or source digest | [Knowledge snapshot](../objects/evaluation/snapshot.md) | [Staging answer](../objects/delivery/staging-answer.md) for digest compatibility; [expectation review](../objects/evaluation/review-decision.md) for review-key compatibility |
| Chunking, retrieval, case selection, or evidence links | [Case impact and evidence](../objects/evaluation/evidence.md) | [Benchmark artifacts](../objects/validation/benchmark.md) for shared retrieval; [run report](../objects/delivery/report.md) for evidence display |
| Judge verdicts, citations, or retention records | [Expectation review](../objects/evaluation/review-decision.md) | [Local evaluation](../processes/evaluate-change.md) for routing after source review |
| Staging JSON, index provenance, or answer comparison | [Staging answer](../objects/delivery/staging-answer.md) | [Local evaluation](../processes/evaluate-change.md) for app gating |
| Report fields, outcome precedence, or exit codes | [Run report](../objects/delivery/report.md) | [PR commit status](../objects/delivery/pr-status.md) for consumer compatibility |
| PR eligibility, credentials, status context, or freshness | [GitHub dispatch](../processes/publish-pr-result.md) | [PR commit status](../objects/delivery/pr-status.md) for publisher and branch-protection consumers |
| Pinned datasets, annotations, or recorded results | [Benchmark artifacts](../objects/validation/benchmark.md) | [Case impact and evidence](../objects/evaluation/evidence.md) only when shared retrieval changes |
