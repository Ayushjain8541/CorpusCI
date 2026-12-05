# Frozen stale-expectation protocol

This benchmark uses a fixed set of 45 question–expectation pairs across 16 candidate snapshots. Each case belongs to one development or held-out snapshot. Every expected answer is supported by its baseline reference evidence. The label is a judgement of the expectation under the complete candidate corpus. Deleted evidence is OUTDATED when the candidate documentation withdraws the rule. Conflicting guidance without clear authority is UNCLEAR. These author-checked reference labels and links are provisional and need independent human verification for a confirmed result.

## Inputs and triggers

- Baseline and candidate retrieval run independent BM25 searches for the question and the question plus old expectation. The runner combines six candidates from each branch by reciprocal rank fusion with constant 60, deduplicates identical source ranges, and keeps eight. Ties use path and start offset.
- Evidence identity uses file path, enclosing Markdown heading ancestry, and whitespace-normalized chunk text. The ordered identity list is compared. Content additions, removals, heading changes, edits, and order changes trigger revalidation. Offsets by themselves are ignored. Whole-corpus chunking and reranking can still make harmless edits appear material.
- The reference linker tracks the text of every annotated alternative. A unique quote that moves within the same file and heading retains its link. Missing, modified, duplicated, or differently scoped anchors route to review. The single-alternative variant is diagnostic only. Document-level linking uses the same anchors' file paths and flags any file byte change.
- The automatic-link variant records complete model proposals with source-checked ranges as offline stand-ins for approved links. Partial suggestions remain in the output for inspection and use hybrid fallback. No automatic approval is implied.

## Judging and replay

- Seed each case once with a real baseline verdict. A valid SUPPORTED verdict permits reuse. Failed, partial, or missing prior results force a judge call in the retrieval and hybrid policies. Baseline generation and automatic link creation are one-time setup calls and are reported separately.
- For each held-out pair, make exactly one fresh model call per repeat on the candidate excerpts. Replay the same result for each policy that would call the judge. A direct suspect flag, an uncertain/outdated judgment, and a failed judgment go to review. An untracked standalone link is recorded and counts as a miss when the case is outdated.
- Judge payloads contain the question, expected answer, and candidate excerpts. Gold statuses, supporting spans, links, and edit notes are scoring inputs only. The frozen prompt, model settings and ordered messages determine the verdict-cache key. Successful parsed verdicts are cached. Warm replay reuses matching entries and records cold-required misses, including invalid results that cannot be reused.
- Call counts measure policy-level candidate inference. The recorded uncached judge latency and token counts are summed only for cases that a method judges. They are simulated serial burdens, since the shared API execution may be concurrent.

## Decision

The protocol JSON records the thresholds. A route must surface every outdated case found by the full judge in each repeat, have at least 90% absolute outdated review recall, save at least 50% of full's candidate calls, and add at most two valid-case reviews per repeat. Compare the actual review counts and stale-case IDs. If retrieval-only qualifies and linking has no meaningful additional recovery within the review limit, prefer retrieval-only. If no candidate satisfies the gate, report the comparison as inadequate for deployment. Setup and manual-review time are excluded from the inference-savings threshold and reported separately when observed.

[Cases](cases.jsonl) · [Provisional labels](gold.jsonl) · [Snapshots](snapshots.json) · [Source diffs](source_diffs.patch) · [Review packet](review_packet.md)
