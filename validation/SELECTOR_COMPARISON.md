# Passage selection with Qwen3-14B

Qwen3-14B found complete evidence more often on both datasets. Its FastAPI multi-passage coverage rose from **0/6 to 1/6** under the frozen scoring rules, with full support declared on all six. Across both datasets the 14B model emitted more passages and had lower selected-span precision. On FastAPI, it also proposed two expected answers whose evidence was missing or incomplete. These results support using its output as evidence suggestions for review.

## Held-out results

### FastAPI

| Measure | Qwen2.5-7B | Qwen3-14B |
| --- | ---: | ---: |
| Complete evidence | 11/26 | 15/26 |
| Complete evidence with all required evidence retrieved | 11/25 | 15/25 |
| Selected-span precision | 14/24 | 23/47 |
| Evidence-span recall | 14/32 | 20/33 |
| Automatic proposals | 3/30 | 27/30 |
| Proposals passing the automatic check | 2/30 | 9/30 |
| Automatic proposals flagged by frozen scoring | 1/3 | 18/27 |
| Cases requiring review, including flagged proposals | 28/30 | 21/30 |
| Explicit abstention on unsupported or partially supported cases | 2/4 | 2/4 |
| Automatically proposed unsupported cases | 0/4 | 2/4 |
| Median selector latency | 13.3 s | 25.0 s |

Paired complete-evidence outcomes on supported cases. Both models completed 9 cases. Only Qwen2.5-7B completed 2 and only Qwen3-14B completed 6. Neither completed 9.

### TechQA

| Measure | Qwen2.5-7B | Qwen3-14B |
| --- | ---: | ---: |
| Complete evidence | 13/30 | 15/30 |
| Complete evidence with all required evidence retrieved | 13/28 | 15/28 |
| Selected-span precision | 13/26 | 15/74 |
| Evidence-span recall | 13/30 | 15/30 |
| Automatic proposals | 0/30 | 28/30 |
| Proposals passing the automatic check | 0/30 | 6/30 |
| Automatic proposals flagged by frozen scoring | — | 22/28 |
| Cases requiring review, including flagged proposals | 30/30 | 24/30 |
| Median selector latency | 8.3 s | 16.0 s |

Paired complete-evidence outcomes on supported cases. Both models completed 7 cases. Only Qwen2.5-7B completed 6 and only Qwen3-14B completed 8. Neither completed 9.

The unchanged TechQA exact-match baseline completed 28/30. The unchanged FastAPI exact-match baseline completed 0/26.

## FastAPI multi-passage cases

All required evidence was in the shortlist for 5/6 cases. Each model cell shows required spans found, required spans in its best-matching evidence set, and the resulting review status.

| Case | Complete context retrieved? | Qwen2.5-7B | Qwen3-14B |
| --- | --- | --- | --- |
| FAPI-24 · Injected response header and CORS exposure | Yes | 0/2 · `NEEDS_REVIEW` | 2/2 · `PROPOSED` |
| FAPI-25 · Mounted app OpenAPI and lifespan behavior | Yes | 0/2 · `NEEDS_REVIEW` | 1/2 · `PROPOSED` |
| FAPI-27 · Async test client and lifespan handling | Yes | 1/2 · `NEEDS_REVIEW` | 1/2 · `PROPOSED` |
| FAPI-28 · Direct return vs. injected response | No | 0/2 · `NEEDS_REVIEW` | 0/2 · `PROPOSED` |
| FAPI-29 · Multipart body and async file reads | Yes | 1/2 · `NEEDS_REVIEW` | 1/2 · `PROPOSED` |
| FAPI-30 · SSE and JSON Lines media types | Yes | 1/2 · `NEEDS_REVIEW` | 0/2 · `PROPOSED` |

[FastAPI paired results](results/qwen3-14b/fastapi/paired_comparison.json) · [TechQA paired results](results/qwen3-14b/techqa/paired_comparison.json)

## Comparison setup

Both selectors received the same 30 held-out FastAPI cases and 30 held-out TechQA cases. The ordered source ranges matched the archived baseline for every case. FastAPI included six supported multi-passage expectations. Five of those six had a full evidence set in the retrieved context.

The baseline was Qwen2.5-7B-Instruct 4-bit. The challenger was the official Qwen3-14B 4-bit MLX checkpoint at revision `ba63a5141812f9870287df53341123a71ba41433`. Qwen3 used its non-thinking chat template. The selector instruction, candidate order, output parsing, greedy decoding, 320-token output cap and frozen scoring were held fixed. The baseline was already measured. One challenger run per case was used for this comparison. [Qwen3 model card](https://huggingface.co/Qwen/Qwen3-14B-MLX-4bit/blob/ba63a5141812f9870287df53341123a71ba41433/README.md) · [Original pilot](REPORT.md)

A case has **complete evidence** when the prediction covers every required span in any accepted set. A proposal passes the **automatic check** when the selector declares full support, the output is valid, all necessary spans match, and the emitted evidence contains no unmatched spans under frozen scoring. FastAPI labels remain provisional after their independent AI audit.

## Where the 14B model helped and where it overclaimed

- **FAPI-24 recovered both claims.** The 14B model cited the injected response behavior and the CORS exposure setting. The 7B model returned invalid references. [Response headers](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-headers.md#L13-L16) · [CORS](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/cors.md#L64-L66)
- **FAPI-25, FAPI-27 and FAPI-29 still missed a claim.** The 14B model returned a heading for the mounted-app lifespan behavior, two variants of async-client evidence for FAPI-27, and a code-block opener before the file read for FAPI-29. All three proposals declared full support.
- **FAPI-28 still had an evidence gap in retrieval.** The 14B model declared full support anyway. The older model sent it to review. [Selected response-headers source](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/response-headers.md#L13-L30)
- **FAPI-30 exposed the scorer's context requirement.** The 14B selections named the two correct media types in their respective docs. Both trimmed ranges omit the opening sentence of the pre-registered quote, so neither received frozen credit. This case is worth a reviewer look. The original score is preserved. [SSE passage](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/server-sent-events.md#L5-L6) · [JSON Lines passage](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/stream-json-lines.md#L41-L42)

The 14B model automatically proposed both **FAPI-39** and **FAPI-40**. For FAPI-39, its citation established the 600-second default but supplied no support for the claimed Authorization exception. For FAPI-40, it cited an example router's 100 MiB limit as a universal default. These are substantive errors in addition to any flags caused by the strict quote-width rule. [CORS source](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/cors.md#L64-L73) · [Request body limits](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/request-body-limits.md#L9-L27)

## Reproduce

From the repository root with the validation dependencies installed:

```sh
.venv/bin/python -m validation.run \
  --model Qwen/Qwen3-14B-MLX-4bit \
  --revision ba63a5141812f9870287df53341123a71ba41433 \
  --no-thinking --output validation/runs/qwen3-14b

.venv/bin/python -m validation.compare_selectors \
  validation/results/fastapi validation/runs/qwen3-14b/fastapi
.venv/bin/python -m validation.compare_selectors \
  validation/results/techqa validation/runs/qwen3-14b/techqa
```
