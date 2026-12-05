# CorpusCI public documentation pilot

**Status — PROVISIONAL with independent AI review.** GPT‑6.2 Astra audited all 40 labels. The retrieval and selection benchmark has yet to run.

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
