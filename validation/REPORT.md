# CorpusCI evidence-linking pilot

Answer-aware retrieval found complete supporting context for 25/26 supported FastAPI cases and 28/30 TechQA cases. Passage selection was the main bottleneck. The LLM linked complete evidence for 11/26 FastAPI cases and 13/30 TechQA cases. Exact matching linked 28/30 TechQA cases where the published answers were verbatim, and 0/26 FastAPI cases. These results support using retrieval to help a reviewer find evidence. This selector fell short of the pilot's 90% precision and 80% complete-coverage targets for automatic linking.

## Held-out results

| Retrieval configuration | FastAPI complete support | TechQA complete support |
| --- | ---: | ---: |
| Question only · k=5 | 22/26 (84.6%) | 15/30 (50.0%) |
| Question + expected answer · k=5 | 24/26 (92.3%) | 28/30 (93.3%) |
| Question only · k=10 | 24/26 (92.3%) | 16/30 (53.3%) |
| Question + expected answer · k=10 | 25/26 (96.2%) | 28/30 (93.3%) |
| Question only · k=20 | 25/26 (96.2%) | 18/30 (60.0%) |
| Question + expected answer · k=20 | 26/26 (100.0%) | 28/30 (93.3%) |

The LLM received answer-aware candidates at the locked depths of **10 for FastAPI** and **5 for TechQA**.

| At the locked depth | FastAPI | TechQA |
| --- | ---: | ---: |
| Question only · candidate span recall | 31/33 (93.9%) | 15/30 (50.0%) |
| Question only · candidate chunk precision | 48/260 (18.5%) | 15/150 (10.0%) |
| Question only · cases with a labelled document retrieved | 25/26 (96.2%) | 18/30 (60.0%) |
| Question + expected answer · candidate span recall | 33/34 (97.1%) | 28/30 (93.3%) |
| Question + expected answer · candidate chunk precision | 54/260 (20.8%) | 32/150 (21.3%) |
| Question + expected answer · cases with a labelled document retrieved | 26/26 (100.0%) | 28/30 (93.3%) |

| Evidence selection | FastAPI | TechQA |
| --- | ---: | ---: |
| Exact-match baseline complete evidence | 0/26 (0.0%) | 28/30 (93.3%) |
| LLM complete evidence | 11/26 (42.3%) | 13/30 (43.3%) |
| LLM complete evidence when all gold was retrieved | 11/25 (44.0%) | 13/28 (46.4%) |
| LLM evidence precision | 14/24 (58.3%) | 13/26 (50.0%) |
| LLM evidence recall | 14/32 (43.8%) | 13/30 (43.3%) |
| Precision within automatic proposals on supported cases | 2/3 (66.7%) | — |
| Automatic proposals | 3/30 (10.0%) | 0/30 (0.0%) |
| Misleading proposals under frozen scoring | 1/3 (33.3%) | — |
| Cases requiring review including untracked and hidden errors | 28/30 (93.3%) | 30/30 (100.0%) |
| Correct abstention on partial or unsupported cases | 2/4 (50.0%) | — |

| Operational counts | FastAPI | TechQA |
| --- | ---: | ---: |
| Cases where retrieval omitted some necessary evidence | 1 | 2 |
| Cases where the selector missed despite complete retrieval | 14 | 15 |
| Cases with any invalid output or source reference | 9 | 8 |
| Model calls | 30 | 30 |
| Input tokens | 121,584 | 73,212 |
| Output tokens | 1,194 | 1,709 |
| Median model time per case | 13.3 s | 8.3 s |
| Total model time | 389.8 s | 261.7 s |
| Index and corpus load wall time | 0.2 s | 5.0 s |

| FastAPI case type | Supported | Complete evidence | Selected-span precision |
| --- | ---: | ---: | ---: |
| single passage | 10 | 6/10 (60.0%) | 6/9 (66.7%) |
| paraphrased | 6 | 4/6 (66.7%) | 4/5 (80.0%) |
| multi passage | 6 | 0/6 (0.0%) | 3/6 (50.0%) |
| similar evidence | 4 | 1/4 (25.0%) | 1/4 (25.0%) |

[FastAPI metrics](results/fastapi/metrics.json) · [TechQA metrics](results/techqa/metrics.json) · [FastAPI review queue](results/fastapi/review_queue.jsonl) · [TechQA review queue](results/techqa/review_queue.jsonl)

## Design

The two held-out sets contain 30 cases each. FastAPI contributes 26 supported cases and four with missing or partial support. Its 159-file Markdown snapshot and evidence labels were previously audited by GPT‑6.2 Astra. These labels remain provisional. TechQA contributes 30 answerable cases from NVIDIA's repackaging of IBM's technical support benchmark. Its offsets were reconstructed by locating the published reference answer in the source file. The run indexed all 28,481 TechQA files. The public dataset provides whole documents, one per answerable row. The sample excludes 300 rows whose expected answer is a placeholder and nine answerable rows whose answer has no verbatim source substring. Each sampled TechQA case has a distinct labelled document within and across splits.

BM25 used Unicode case-folded alphanumeric tokens, unique query terms, `k1=1.2` and `b=0.75`. Source chunks contain up to 1,500 characters in numbered units of up to 260 characters, with up to 330 characters of overlap. Retrieval compared the question against the question plus expected answer at depths 5, 10 and 20. Each dataset's depth for passage selection was chosen from its development results by maximum complete-case retrieval, then by required spans found, then by lower depth.

Only the question, expected answer and source chunks went to the selector. The model selected numbered ranges and returned a support status. Every accepted range resolves to exact source text through character offsets. The literal baseline searched for the verbatim expected answer across the same answer-aware candidates. Candidate recall lets adjoining chunks jointly cover a labelled span. Candidate precision counts chunks containing at least one whole labelled span. The two units differ from selected-span precision.

The frozen passage scorer requires the prediction to contain the complete labelled substring and caps extra context at the larger of 160 characters and the labelled span length, bounded at 600 extra characters. The best complete alternative evidence set determines each supported case's recall. Duplicate predictions for the same evidence receive one credit. Additional plausible passages outside the frozen labels need adjudication. Counts therefore describe agreement with the available evidence sets. The held-out run used greedy decoding and a 320-token generation cap on Qwen2.5 7B Instruct 4-bit through MLX. All selector calls ran on an Apple M4 Pro with zero billed API cost. This was a single measured run.

Sources and setup. [FastAPI corpus manifest](corpus_manifest.json) · [NVIDIA TechQA pinned release](https://huggingface.co/datasets/nvidia/TechQA-RAG-Eval/tree/0b5bbc84b7f07d6d09d063130e90b716d8d4a32a) · [IBM TechQA annotation method](https://aclanthology.org/2020.acl-main.117/) · [Qwen model snapshot](https://huggingface.co/mlx-community/Qwen2.5-7B-Instruct-4bit/tree/c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed)

## Reading the errors

| Case | Observed result |
| --- | --- |
| FAPI-03 | Correct automatic mapping. The selected passage explains clearing dependency overrides by assigning an empty dictionary. [Pinned passage](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/testing-dependencies.md#L43-L48) |
| FAPI-05 | The selected passage established the default raw schema URL. The model still returned partial support and routed the case to review. [Pinned passage](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/first-steps.md#L117-L120) |
| FAPI-28 | The retrieved context lacked a complete evidence set for the distinction between a directly returned response and an injected response parameter. The selector also cited an irrelevant paragraph about adding headers to a directly returned response. [Selected source](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-headers.md#L19-L24) |
| FAPI-35 | The automatic proposal selected a passage that establishes cookie transfer and response-model filtering. The quote exceeded the frozen extra-context cap, so the scoring flagged it. A qualitative source check confirms the claim was supported. [Selected source](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-cookies.md#L9-L16) |
| FAPI-38 | The model declined full support but cited prose about generic router options as partial support for an undocumented per-client rate-limit parameter. [Selected source](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/release-notes.md#L6831-L6834) |
| DEV_Q225 | TechQA retrieval contained the reference evidence and the literal baseline linked it. The selector returned invalid range references, so no passage was accepted. |
| DEV_Q187 | A different IBM product bulletin contained the verbatim answer wording. The published source document was absent from the selected context. The alternate bulletin remains a review item because it covers a different product package. |

Two FastAPI unsupported or partially supported cases received an explicit non-full status. The other two produced invalid outputs and were still routed to review. No unsupported FastAPI case was automatically promoted. The review workload counts cases a reviewer would need to handle and flagged automatic proposals. It does not measure reviewer time.

## Development comparison

An exploratory cosine reranker used FastEmbed 0.9.1 and the `BAAI/bge-small-en-v1.5` embedding model over each 40-chunk BM25 shortlist. The resolved Qdrant ONNX package revision was `aa8f8b060edb00e03bfdd08813a2949946c8ba55`. At depth 20 its answer-aware retrieval covered 8/9 supported FastAPI development cases and 8/10 TechQA development cases. Plain answer-aware BM25 covered 8/9 and 10/10 by its locked depths. The held-out selection results use the plain BM25 run. [FastAPI development reranker](results/development-reranker/fastapi.json) · [TechQA development reranker](results/development-reranker/techqa.json)


## Decision

Carry forward answer-aware retrieval and an exact-match baseline for extractive answers. For paraphrases and multi-passage expectations, use the selected spans as review suggestions. On FastAPI, only two of 30 cases passed the strict automatic proposal check, and none of the six supported multi-passage cases had a complete mapping. Even when every required span was retrieved, the model often selected insufficient evidence or returned a partial status despite a sufficient quote. A follow-up selector test would need to check both quote selection and support-status calibration against a fresh holdout.

These are small, curated samples from two fixed corpora. TechQA's near-verbatim labels favor exact matching and its answerable sample gives no abstention estimate. FastAPI's AI-audited labels, the frozen quote-width cap, and alternative passages outside the answer key affect the reported scores. The pilot measures evidence linking on fixed corpora. Detecting stale expectations after source changes remains a separate experiment.
