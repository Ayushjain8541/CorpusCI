# CorpusCI public documentation pilot

**Status — PROVISIONAL with independent AI review.** GPT‑6.2 Astra audited all 40 labels. See the pilot report for the held-out benchmark and the [paired selector comparison](SELECTOR_COMPARISON.md) for the Qwen3-14B rerun or the [SoCLaaS benchmark](SOCLAAS_COMPARISON.md) for the hosted models.

The separate [stale-expectation validation](FOLLOWUP_VALIDATION.md) compares revalidation triggers across documentation edits using a fresh set of provisional labels.

## Review packet

- [Evidence audit](data/annotation_review.md) contains the questions, expected answers, audited evidence, and exact source links.
- [Case inputs](data/cases.jsonl) contain only case ID, question, expected answer, and split. Retrieval and selection should receive the question and expected answer according to the method under test.
- [Audited labels](data/gold.jsonl) contain case category, support status, sufficient evidence sets, and separate partial evidence and review context. These fields are for scoring and human review. Every label is provisional.
- [Corpus manifest](corpus_manifest.json) lists each source path and its SHA-256. [Upstream license](LICENSE.fastapi).

| Case category | Development | Held-out |
| --- | ---: | ---: |
| Direct single-passage | 4 | 10 |
| Paraphrase | 2 | 6 |
| Multi-passage | 2 | 6 |
| Similar or alternative evidence | 1 | 4 |
| Unsupported or partially supported | 1 | 4 |
| **Total** | **10** | **30** |

## Corpus and evidence

The corpus is the full set of 159 English Markdown files under `docs/en/docs/` in FastAPI at commit `0ff563d328525a8e963d2ecc50e0e63ad737af06`. Extract that directory from the source archive specified in the manifest and verify the listed hashes. This uses raw Markdown. Python examples included by reference, generated API signatures, linked external pages, and translations are outside the corpus. [Pinned FastAPI source](https://github.com/fastapi/fastapi/tree/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs).

Each annotated quote has zero-based, half-open Unicode character offsets in the UTF-8 source text and one-based, inclusive line numbers for GitHub. A fully supported case has one or more acceptable sets. Every passage within any single set is needed together, and any complete set is sufficient. Partial evidence supports a proper subset of the expected answer. Several partial passages may establish the same claim independently. Review context may show near matches and contradictions and is excluded from positive evidence.

## Independent audit

GPT‑6.2 Astra checked all 40 cases against the pinned corpus and agreed with all support statuses. There are 35 fully supported cases, two partially supported cases, and three unsupported cases. The updated labels include 84 complete evidence sets, up from 42, and clearer supporting quotes where the original excerpt relied on nearby context.

For FAPI-33, the current guides agree that `scope="function"` moves cleanup before the response. An older release-note bullet gives the opposite scope, so it is included as conflicting context. Before tuning, FAPI-31 and FAPI-32 exchanged splits to keep the shared response passage used in FAPI-31 and FAPI-35 entirely within the held-out split. No annotated positive span now overlaps across the two splits.

The cases were drafted from the documentation. Any resulting scores will describe this curated pilot and use model-audited labels. There are four abstention cases in the held-out split, so report their counts alongside any rate.


## Run the evidence-linking pilot

From the repository root with Python 3.12:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r validation/requirements.txt
.venv/bin/python -m unittest discover -s validation/tests
.venv/bin/python -m validation.run --output validation/runs/pilot
```

The default selector downloads the pinned 4-bit Qwen2.5 7B model and runs it on Apple silicon using MLX. Give `--model-path` a local copy of the recorded revision if it was downloaded separately. For a compatible model server, use `--endpoint https://host/v1 --model MODEL_NAME`. The optional `CORPUSCI_MODEL_API_KEY` environment variable supplies a bearer token for that endpoint. Compatible API runs can use standard-library Python. Use `--dataset fastapi` or `--dataset techqa` to run a single dataset. `--retrieval-only` skips loading a selector and `--dev-only` restricts the evaluated split to development cases.

The runner verifies the FastAPI file hashes and both TechQA distribution hashes. It caches the archives under `validation/.cache/`. TechQA uses the 28,481-file NVIDIA archive as its search corpus. The [TechQA manifest](data/techqa_manifest.json) fixes the revision and the hash seed. The sample uses 10 distinct-document answerable cases from the original training IDs and 30 from the original development IDs. Details of the retrieval settings, scoring and outcomes are in [the pilot report](REPORT.md).

Results from a new run contain case IDs, retrieval counts, per-case status, source offsets and exact source quotes. Git-tracked results store passage offsets so a quote can be reproduced from the pinned source. The full-run output stays under the ignored `validation/runs/` directory.


For the optional cosine reranker, install `fastembed==0.9.1` and run the command with `--embedding-model BAAI/bge-small-en-v1.5`. This reranks a 40-chunk BM25 pool before taking the requested depth. You can combine it with `--retrieval-only --dev-only` to reproduce the exploratory development comparison. The main reported held-out run used BM25.
