# SoCLaaS passage-selection benchmark

**Qwen 3.8 27B was the best overall selector in this screen.** Both hosted finalists completed 17/26 supported FastAPI cases and 4/6 FastAPI multi-passage cases. Qwen 3.8 had fewer flagged proposals and completed more TechQA cases. Both improved on the local Qwen3-14B for this benchmark. Neither reached the pilot targets of 90% selected-span precision and 80% complete evidence on FastAPI.

## Development screen

On 5 December 2026, four available chat models were screened on the same ten FastAPI development cases. The ranking prioritized complete multi-passage evidence, then complete evidence across supported cases, then clean proposals, abstention, precision and latency. The top two ran the same 30 held-out FastAPI cases and 30 held-out TechQA cases as the local selectors. The shortlist excluded experimental test aliases and specialist embeddings, reranking or coding models.

| SoCLaaS model | Multi-passage complete | Supported complete | Clean proposals | Outputs cut off | Selected |
| --- | ---: | ---: | ---: | ---: | --- |
| `qwen3.8:27b` | 2/2 | 5/9 | 4/10 | 1 | Yes |
| `qwen3.6:35b` | 1/2 | 5/9 | 5/10 | 0 | Yes |
| `qwen4:35b` | 0/2 | 4/9 | 4/10 | 3 |  |
| `gpt-oss-120b` | 0/2 | 3/9 | 3/10 | 6 |  |

## Held-out results

The case IDs, ordered source ranges, user and system prompts, parsing, and scoring match the paired local runs. The hosted calls requested temperature 0 and a 320-token output cap. Hosted models may count reasoning against that cap, and the gateway model IDs do not pin provider weights. The results are one run per model on these reused holdouts. FastAPI's evidence labels are provisional after independent AI review. TechQA's held-out sample contains answerable extractive cases.

### FastAPI

| Measure | Qwen2.5-7B | Qwen3-14B | qwen3.8:27b | qwen3.6:35b |
| --- | ---: | ---: | ---: | ---: |
| Complete evidence | 11/26 | 15/26 | 17/26 | 17/26 |
| Complete evidence given complete retrieval | 11/25 | 15/25 | 17/25 | 17/25 |
| Selected-span precision | 14/24 | 23/47 | 21/28 | 22/32 |
| Selected-span recall | 14/32 | 20/33 | 21/32 | 22/32 |
| Automatic proposals | 3/30 | 27/30 | 23/30 | 26/30 |
| Proposals passing the frozen check | 2/30 | 9/30 | 17/30 | 17/30 |
| Flagged automatic proposals | 1/3 | 18/27 | 6/23 | 9/26 |
| Cases requiring review including flagged proposals | 28/30 | 21/30 | 13/30 | 13/30 |
| Unsupported or partial cases automatically proposed | 0/4 | 2/4 | 0/4 | 0/4 |
| Explicit non-full status on unsupported or partial cases | 2/4 | 2/4 | 3/4 | 4/4 |
| Median wall time per selection | 13.30 s | 24.96 s | 0.94 s | 1.07 s |
| Outputs with invalid format or references | 9 | 1 | 4 | 0 |

Against local Qwen3-14B, `qwen3.8:27b` completed 6 additional cases and missed 4 cases the local model completed.

Against local Qwen3-14B, `qwen3.6:35b` completed 5 additional cases and missed 3 cases the local model completed.

### TechQA

| Measure | Qwen2.5-7B | Qwen3-14B | qwen3.8:27b | qwen3.6:35b |
| --- | ---: | ---: | ---: | ---: |
| Complete evidence | 13/30 | 15/30 | 23/30 | 21/30 |
| Complete evidence given complete retrieval | 13/28 | 15/28 | 23/28 | 21/28 |
| Selected-span precision | 13/26 | 15/74 | 23/28 | 21/34 |
| Selected-span recall | 13/30 | 15/30 | 23/30 | 21/30 |
| Automatic proposals | 0/30 | 28/30 | 27/30 | 28/30 |
| Proposals passing the frozen check | 0/30 | 6/30 | 22/30 | 20/30 |
| Flagged automatic proposals | — | 22/28 | 5/27 | 8/28 |
| Cases requiring review including flagged proposals | 30/30 | 24/30 | 8/30 | 10/30 |
| Median wall time per selection | 8.31 s | 15.96 s | 0.75 s | 1.08 s |
| Outputs with invalid format or references | 8 | 2 | 3 | 0 |

Against local Qwen3-14B, `qwen3.8:27b` completed 9 additional cases and missed one case the local model completed.

Against local Qwen3-14B, `qwen3.6:35b` completed 7 additional cases and missed one case the local model completed.

The unchanged exact-match baseline completed **0/26** supported FastAPI cases and **28/30** TechQA cases.

## FastAPI multi-passage cases

All required evidence was retrieved for five of the six cases. Each cell shows strict span coverage and the model's disposition.

| Case | Qwen2.5-7B | Qwen3-14B | qwen3.8:27b | qwen3.6:35b |
| --- | ---: | ---: | ---: | ---: |
| FAPI-24 · Response headers and CORS | 0/2 · `NEEDS_REVIEW` | 2/2 · `PROPOSED` | 2/2 · `PROPOSED` | 2/2 · `PROPOSED` |
| FAPI-25 · Mounted apps and lifespan | 0/2 · `NEEDS_REVIEW` | 1/2 · `PROPOSED` | 2/2 · `PROPOSED` | 2/2 · `PROPOSED` |
| FAPI-27 · Async tests and lifespan | 1/2 · `NEEDS_REVIEW` | 1/2 · `PROPOSED` | 2/2 · `PROPOSED` | 2/2 · `PROPOSED` |
| FAPI-28 · Direct vs. injected response | 0/2 · `NEEDS_REVIEW` | 0/2 · `PROPOSED` | 0/2 · `NEEDS_REVIEW` | 1/2 · `PROPOSED` |
| FAPI-29 · Multipart and async upload read | 1/2 · `NEEDS_REVIEW` | 1/2 · `PROPOSED` | 2/2 · `PROPOSED` | 2/2 · `PROPOSED` |
| FAPI-30 · SSE and JSON Lines formats | 1/2 · `NEEDS_REVIEW` | 0/2 · `PROPOSED` | 0/2 · `PROPOSED` | 0/2 · `PROPOSED` |

## What changed on the multi-passage cases

- **FAPI-25 recovered both pieces.** Both hosted models cited the mounted application's separate OpenAPI and the main-app-only lifespan rule. The local 14B selected the OpenAPI passage and only a heading for lifespan. [Sub-applications source](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/sub-applications.md#L3-L4) · [Lifespan source](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/advanced/events.md#L163-L165)
- **FAPI-28 still exposes a retrieval gap.** The required direct-response behavior was missing from the shortlist. Qwen 3.8 hit the token cap without a valid response, so the runner routed it to review. Qwen 3.6 declared full support after citing only one of the two required claims.
- **FAPI-30 is sensitive to the frozen quote boundaries.** Both hosted models named both correct media types, but their spans excluded the introductory lines required by the gold excerpts. Both remain misses under the frozen score. [SSE excerpt](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/server-sent-events.md#L3-L6) · [JSON Lines excerpt](https://github.com/fastapi/fastapi/blob/0ff563d328525a8e963d2ecc50e0e63ad737af06/docs/en/docs/tutorial/stream-json-lines.md#L39-L42)

Qwen 3.8 is the first candidate for assisted passage linking on this benchmark. Qwen 3.6 produced fewer malformed outputs, so its reliability may be useful when machine-readable formatting matters. Use literal matching when answers are verbatim, as in TechQA, and keep a human review step for multi-claim or unsupported cases. No human-reviewed label changes were made after inspecting the outputs.

## Reproduce

Load your personal SoCLaaS key as `SOCLAAS_API_KEY` in the terminal, then use an enabled model ID.

```sh
CORPUSCI_MODEL_API_KEY="$SOCLAAS_API_KEY" python3 -m validation.run \
  --endpoint https://soclaas-api.comp.nus.edu.sg/v1 --model "qwen3.8:27b" \
  --output validation/runs/soclaas/qwen3.8-27b
CORPUSCI_MODEL_API_KEY="$SOCLAAS_API_KEY" python3 -m validation.run \
  --endpoint https://soclaas-api.comp.nus.edu.sg/v1 --model "qwen3.6:35b" \
  --output validation/runs/soclaas/qwen3.6-35b
```

For the development screen, add `--dev-only --dataset fastapi` and use the four models listed above. The gateway reports reference costs for institutional quota accounting. This access is free to users. Hosted latency is wall time through the gateway. [SoCLaaS usage rules](https://dochub.comp.nus.edu.sg/cf/guides/soclaas/usage-limits) · [SoCLaaS API guide](https://soclaas.comp.nus.edu.sg/guides/api.html) · [Machine-readable development screen](results/soclaas/development_screen.json) · [Local-model comparison](SELECTOR_COMPARISON.md)
