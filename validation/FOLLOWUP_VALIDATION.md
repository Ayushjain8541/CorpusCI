# Stale-expectation validation

**Decision. Keep retrieval-triggered revalidation as the next benchmark baseline. Neither retrieval-only nor either hybrid passed the deployment gate.** All three caught the same 14 outdated expectations on the frozen holdout. Retrieval-only saved 2 of 37 candidate judge calls per run. The hybrids saved 21, while sending more valid expectations to review. Standalone links missed most unresolved conflicts in the holdout. The reference labels and passages are provisional.

## Design

We froze 45 fresh question–expectation pairs across 16 FastAPI documentation snapshot pairs at `69fc2c5`. The development set contained 8 cases across 3 pairs. The holdout contained 37 cases across 13 pairs, with 14 `OUTDATED`, 18 `VALID` and 5 `UNCLEAR`. Cases cover changed and withdrawn rules, multi-claim answers, rewording, moves, unchanged controls, alternative passages, and conflicting sources. Two held-out snapshots use real FastAPI commits and their exact parents. The remaining snapshots apply controlled edits to pinned FastAPI sources. The cases are distinct from the previous evidence-selection holdout. [Frozen protocol and data](data/stale/PROTOCOL.md) · [Sibling parameters revision](https://github.com/fastapi/fastapi/commit/91a335ce946c7a832da973f2acf69b8876594216) · [Checkbox defaults revision](https://github.com/fastapi/fastapi/commit/f02ef4900bacc28942a051b95b9719c5002a7858)

On each snapshot the runner retrieves six BM25 candidates for the question and six for the question plus the old expectation, then deduplicates and keeps eight using reciprocal rank fusion. Changes in the ordered list of paths, headings or normalized text trigger revalidation. A shift in character offsets alone leaves a result reusable. The judge was NUS SoCLaaS `qwen3.8:27b` at temperature 0 with a 320-token output budget. Each case had one shared candidate verdict per repeat. Three uncached repeats used the same judge inputs, and each policy replayed its own trigger against those verdicts. Review includes direct link flags, potentially outdated and uncertain judgments, and failed judgments. [Judge prompt](stale_judge_prompt.txt) · [Settings](data/stale/protocol.json)

## Frozen holdout

Slash-separated values are runs 1, 2 and 3. Standalone policies use no candidate judge and have the same counts on all repeats. Precision is measured on the 32 cases labeled `OUTDATED` or `VALID`. `UNCLEAR` cases are shown separately and count toward the total queue.

| Method | Outdated sent to review | Valid sent to review | Precision | Unclear sent to review | Total review items | Candidate judge calls | Untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full revalidation | 14/14 | 0 / 0 / 3 | 100% / 100% / 82% | 5/5 | 19 / 19 / 22 | 37 | — |
| Retrieval-triggered | 14/14 | 0 / 0 / 2 | 100% / 100% / 88% | 5/5 | 19 / 19 / 21 | 35 | — |
| Passage, reference | 14/14 | 4 | 78% | 1/5 | 19 | 0 | 0 |
| Passage, one alternative | 14/14 | 3 | 82% | 0/5 | 17 | 0 | 0 |
| Passage, automatic | 14/14 | 4 | 78% | 1/5 | 19 | 0 | 2 |
| Document, reference | 14/14 | 16 | 47% | 3/5 | 33 | 0 | 0 |
| Document, automatic | 14/14 | 13 | 52% | 3/5 | 30 | 0 | 2 |
| Hybrid, reference | 14/14 | 4 / 4 / 5 | 78% / 78% / 74% | 5/5 | 23 / 23 / 24 | 16 | — |
| Hybrid, automatic | 14/14 | 4 / 4 / 5 | 78% / 78% / 74% | 5/5 | 23 / 23 / 24 | 16 | — |

The same 14 case IDs went to review in every method and repeat. The IDs are `S01-1`, `S01-3`, `S02-1`, `S02-2`, `S03-1`, `S04-1`, `S05-3`, `S06-1`, `S06-2`, `S07-1`, `S10-1`, `S10-2`, `S10-3`, and `S11-1`. Each method's `by_scenario` field gives review items and judge calls per edit. For example, a meaning-preserving streaming rewrite and a changed input rule in `S05` produced one review under retrieval-triggered, two under the reference hybrid and three under the automatic hybrid. [Metrics by method and edit](results/stale_expectations/held_out/metrics.json) · [Per-case predictions](results/stale_expectations/held_out/predictions.jsonl)

The preregistered gate required preserving every outdated case found by full revalidation, reaching at least 90% absolute recall, saving at least 50% of candidate calls and adding at most two valid-case reviews per repeat. Retrieval-triggered met the detection and review requirements and saved 5.4% of calls. Both hybrids saved 56.8% of calls and added 4, 4 and 2 valid-case reviews versus full revalidation. Neither recovered an extra outdated case over retrieval-triggered, which was the separate requirement for adopting links. The standalone policies serve as diagnostic controls.

## What drove the results

- **Retrieval.** The question-only branch missed the labeled evidence for `S11-3` and one of the two passages for conflict `S13-1`. The question-plus-expectation branch and the fused list covered all 37 labeled evidence sets. The fused list changed on 35 cases, including 16 of 18 valid expectations. There was no order-only trigger in the holdout. The holdout could therefore show revalidation on harmless retrieval changes and had limited power to detect retrieval blind spots.
- **Passage links.** All 14 outdated holdout examples had a changed reference anchor, including `S07-1`, where the original words survived under a legacy heading. Exact passage changes also flagged valid expectations, such as the synchronous streaming wording change in `S05-2` and the byte-counting rule beside a changed response code in `S01-2`. Tracking one alternative missed the `S09-1` conflict because the other passage changed. Tracking all known alternatives caught that conflict and also flagged valid `S09-2`, where the two alternatives still agreed. The selector marked 35/37 proposals as full support with source-checked ranges, and the automatic variants used those proposals as offline stand-ins for approved links. `S02-3` and `S08-3` were untracked by the standalone variants and used retrieval fallback in the hybrid.
- **Judge and API failures.** All five ambiguous cases reached review through the judge in every repeat. The judge used `POTENTIALLY_OUTDATED` for those cases. Four case outputs varied across repeats. One malformed response for the outdated `S10-1` still routed to review. Three HTTP 429 failures exhausted retries in repeat 3 (`S11-2`, `S11-3`, `S12-1`), causing all three false reviews for full revalidation in that repeat. Retrieval reuse avoided the failed call on the no-change control `S12-1`.

[Case evidence and label rationale](data/stale/review_packet.md)

## Exploratory intact-link probes

The frozen holdout made both retrieval and passage tracking look unusually strong. We designed two additional cases after the holdout and froze their snapshots and provisional labels at `a831540` before running them. Both cases introduce a superseding document while leaving the original source file intact. They use the same settings and three shared uncached repeats. They are diagnostic and excluded from the deployment gate.

| Case | Fused evidence and cause | Outcome in all three repeats |
| --- | --- | --- |
| `P01-1` | The new WebSocket release policy explicitly names the old behavior and enters the retrieved list. | Full, retrieval-triggered, and both hybrids request review. Standalone passage and document links miss it with intact links. |
| `P02-1` | The new execution-order policy describes the rule in different words and links to the old guide. Both retrieval branches omit it, and the judge receives the same context as before. A malformed prior verdict forces the trigger-based methods to rejudge anyway. | The shared candidate judge returns `SUPPORTED` every time. Full, retrieval-triggered, and both hybrids miss it due to incomplete context. Standalone reference links stay intact, and the automatic variants are untracked. |

Before adding any link setup, test retrieval that searches added and changed documents directly, especially when an older passage still supports the expectation. This targets the missed update in `P02-1` and tests whether it can be recovered within the review budget. [Probe review packet](data/stale/probe/review_packet.md) · [Probe metrics](results/stale_expectations/probe/metrics.json) · [Probe predictions](results/stale_expectations/probe/predictions.jsonl)

## Inference and review workload

These are policy-level burdens replayed from the shared candidate calls. Token figures are sums of usage returned by the API. Serial times sum observed per-case latency, including retries. Live method-specific wall-clock times were not measured.

| Method | Prompt tokens per repeat | Completion tokens per repeat | Summed judge seconds per repeat | Warm cache hits / cold-required misses |
| --- | ---: | ---: | ---: | ---: |
| Full | 108,477 / 108,513 / 98,708 | 2,300 / 2,570 / 2,121 | 29.8 / 32.4 / 48.9 | 34 / 3 |
| Retrieval-triggered | 101,701 / 101,737 / 95,335 | 2,195 / 2,430 / 2,067 | 28.0 / 31.0 / 41.5 | 33 / 2 |
| Hybrid, reference | 44,628 / 44,628 / 41,253 | 923 / 936 / 876 | 12.0 / 12.2 / 21.9 | 15 / 1 |
| Hybrid, automatic | 44,074 / 44,074 / 40,699 | 929 / 942 / 882 | 11.9 / 12.4 / 21.8 | 15 / 1 |

One-time holdout setup ran 37 prior judgments and 37 automatic link proposals, totaling 226,861 prompt and 4,598 completion tokens. All 37 priors were valid. Setup and the 111 shared logical candidate judgments took 62.1 seconds at three workers. Failed cases increased repeat 3 from 37 logical judgments to 45 API attempts. Warm replay used the final repeat's cache and checked that identical fingerprints reused the recorded verdict. Failed judgments were ineligible for cache reuse. Human approval and time per review were unmeasured.

## Reproduce and inspect

Export `CORPUSCI_MODEL_API_KEY` with a SoCLaaS key. Run from the repository root with Python 3.12 or newer. The runner verifies snapshot and source fingerprints and stores unabridged responses and usage in the requested output directory. Git-tracked predictions retain verdicts, error reasons, source spans, cache keys and per-method actions.

```sh
python3 -m unittest discover -s validation/tests
python3 -m validation.stale_run --split dev --output validation/runs/stale-dev
python3 -m validation.stale_run --split held_out --output validation/runs/stale-held-out
python3 -m validation.stale_run --split probe --output validation/runs/stale-probe
```

[Development results](results/stale_expectations/dev/metrics.json) · [Frozen cases and source diffs](data/stale/PROTOCOL.md)
