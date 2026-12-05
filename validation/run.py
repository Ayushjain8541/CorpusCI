"""Run the CorpusCI research pilot without connecting to a production RAG stack."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
from statistics import median
from time import perf_counter

from validation import corpora
from validation.evidence import (
    BM25, DenseReranker, Span, best_set_counts, covers, lexical_spans, merge, score,
)
from validation.selector import HTTPModel, LocalModel, MODEL, MODEL_REVISION, PROMPT, select

DEPTHS = (5, 10, 20)
METHODS = ("question", "question_answer")


def candidate_metrics(candidate_spans, sets):
    stitched = merge(candidate_spans)
    found, required = best_set_counts(sets, lambda target: any(covers(span, target) for span in stitched))
    all_gold = set(span for option in sets for span in option)
    positive = sum(any(covers(span, target) for target in all_gold) for span in candidate_spans)
    doc_hit = any(span.path in {gold.path for gold in all_gold} for span in candidate_spans)
    return found, required, positive, len(candidate_spans), doc_hit


def rankings(index, cases, labels):
    retrieval = {method: {depth: Counter() for depth in DEPTHS} for method in METHODS}
    ranked = {}
    for case in cases:
        question = case["question"]
        expected = case["expected_answer"]
        sets = labels[case["id"]]
        ranked[case["id"]] = {}
        for method, query in zip(METHODS, (question, question + "\n" + expected), strict=True):
            start = perf_counter()
            candidates = index.retrieve(query, max(DEPTHS))
            elapsed = perf_counter() - start
            ranked[case["id"]][method] = candidates
            if not sets:
                continue
            for depth in DEPTHS:
                spans = [chunk.span for chunk in candidates[:depth]]
                found, needed, positive, count, doc_hit = candidate_metrics(spans, sets)
                c = retrieval[method][depth]
                c.update({"found_spans": found, "required_spans": needed, "relevant_chunks": positive,
                          "retrieved_chunks": count, "complete_cases": int(found == needed),
                          "document_hits": int(doc_hit), "supported_cases": 1,
                          "ranking_seconds_at_max_depth": elapsed})
    return ranked, retrieval


def choose_depth(dev):
    answer_aware = dev["question_answer"]
    return max(DEPTHS, key=lambda k: (answer_aware[k]["complete_cases"], answer_aware[k]["found_spans"], -k))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def serialize(span, docs, why=None):
    result = asdict(span)
    result["quote"] = docs[span.path][span.start:span.end]
    if why is not None:
        result["why"] = why
    return result


def summarize(rows):
    metrics = Counter()
    by_type = defaultdict(Counter)
    for row in rows:
        c = Counter({"cases": 1, "model_calls": 1, "invalid_references_or_outputs": row["usage"]["invalid"],
                     "prompt_tokens": row["usage"].get("prompt_tokens") or 0,
                     "completion_tokens": row["usage"].get("completion_tokens") or 0})
        outcome = row["outcome"]
        c[outcome.lower()] += 1
        valid, predicted, found, required = row["evidence_counts"]
        lex_valid, lex_predicted, lex_found, lex_required = row["lexical_counts"]
        present = row["candidate_complete"]
        if required:
            complete = found == required
            c.update({"supported_cases": 1, "valid_spans": valid, "predicted_spans": predicted,
                      "found_spans": found, "required_spans": required, "complete_cases": int(complete),
                      "lex_valid_spans": lex_valid, "lex_predicted_spans": lex_predicted,
                      "lex_found_spans": lex_found, "lex_required_spans": lex_required,
                      "lex_complete_cases": int(lex_found == lex_required),
                      "retrieval_complete_cases": int(present),
                      "selector_complete_when_retrieved": int(present and complete),
                      "retrieval_misses": int(not present),
                      "selector_misses_with_complete_retrieval": int(present and not complete)})
            if outcome == "PROPOSED":
                c.update({"proposed_valid_spans": valid, "proposed_predicted_spans": predicted,
                          "complete_proposed_cases": int(complete and valid == predicted)})
            flagged = not complete or valid != predicted
        else:
            c["unsupported_cases"] += 1
            declared_full = row["model_status"] == "full"
            c["unsupported_full_claims"] += declared_full
            c["unsupported_non_full"] += row["model_status"] in {"none", "partial"}
            c["unsupported_auto_mappings"] += outcome == "PROPOSED"
            flagged = declared_full
        c["misleading_proposals"] += outcome == "PROPOSED" and flagged
        c["manual_review_including_untracked_and_hidden_errors"] += outcome != "PROPOSED" or flagged
        metrics.update(c)
        by_type[row["type"]].update(c)
    times = [row["usage"]["seconds"] for row in rows]
    return {"counts": metrics, "per_type": by_type, "latency_seconds_median": median(times),
            "latency_seconds_total": sum(times)}


def run(dataset, args, model):
    started = perf_counter()
    docs, cases, gold, corpus_meta = getattr(corpora, dataset)(args.cache)
    labels = {}
    for case_id, label in gold.items():
        labels[case_id] = []
        for option in label["acceptable_evidence_sets"]:
            spans = []
            for item in option:
                span = Span.from_gold(item)
                if docs[span.path][span.start:span.end] != item["quote"]:
                    raise ValueError(f"Gold offset mismatch for {case_id}")
                spans.append(span)
            labels[case_id].append(spans)
    index = BM25(docs)
    if args.embedding_model:
        index = DenseReranker(index, docs, args.embedding_model, args.cache / "embeddings")
    index_seconds = perf_counter() - started
    development = [case for case in cases if case["split"] == "dev"]
    holdout = [case for case in cases if case["split"] == "held_out"]
    _, dev_retrieval = rankings(index, development, labels)
    depth = choose_depth(dev_retrieval)
    print(f"{dataset}: {len(docs)} documents, {len(index.chunks)} chunks, locked development depth {depth}",
          flush=True)
    selected_cases = development if args.dev_only else holdout
    rank, held_retrieval = rankings(index, selected_cases, labels)
    output = args.output / dataset
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "case_ids.json", {split: [case["id"] for case in cases if case["split"] == split]
                                         for split in ("dev", "held_out")})
    retrieval_meta = {"dataset": dataset, "corpus": corpus_meta, "document_count": len(docs),
                      "chunk_count": len(index.chunks), "index_seconds_including_load": index_seconds,
                      "depth_locked_from_dev": depth, "split": "dev" if args.dev_only else "held_out",
                      "dev_retrieval": dev_retrieval, "evaluated_split_retrieval": held_retrieval}
    if args.embedding_model:
        retrieval_meta["embedding_reranker"] = {
            "model": args.embedding_model, "library": version("fastembed"), "bm25_pool": 40,
        }
    if args.retrieval_only:
        write_json(output / "metrics.json", retrieval_meta)
        return
    rows = []
    with (output / "predictions.jsonl").open("w", encoding="utf-8") as stream:
        for case in selected_cases:
            case_id = case["id"]
            case_gold = gold[case_id]
            sets = labels[case_id]
            chunks = rank[case_id]["question_answer"][:depth]
            spans = [chunk.span for chunk in chunks]
            retrieved, needed, *_ = candidate_metrics(spans, sets)
            outcome, model_status, picked, usage, raw = select(
                model, docs, chunks, case["question"], case["expected_answer"])
            returned = [span for span, _ in picked]
            row = {"id": case_id, "type": case_gold["type"], "support": case_gold["support"],
                   "outcome": outcome, "model_status": model_status, "usage": usage,
                   "evidence": [serialize(span, docs, why) for span, why in picked],
                   "candidate_complete": bool(needed and retrieved == needed),
                   "candidates": [asdict(span) for span in spans],
                   "evidence_counts": score(returned, sets),
                   "lexical_counts": score(lexical_spans(docs, spans, case["expected_answer"]), sets),
                   "raw_response": raw}
            rows.append(row)
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            print(f"{dataset} {len(rows)}/{len(selected_cases)} {case_id}: {outcome}", flush=True)
    report = summarize(rows)
    report.update(retrieval_meta)
    report["settings"] = {"model": args.model, "model_revision": args.revision if not args.endpoint else None,
                          "backend": "compatible_http" if args.endpoint else "mlx",
                          "temperature": 0, "prompt_sha256": sha256(PROMPT.encode()).hexdigest(),
                          "python": platform.python_version(), "hardware": platform.machine(),
                          "mlx_lm": version("mlx-lm") if not args.endpoint else None,
                          "no_thinking": args.no_thinking}
    write_json(output / "metrics.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("validation/.cache"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dataset", choices=("fastapi", "techqa"), action="append")
    parser.add_argument("--dev-only", action="store_true")
    parser.add_argument("--retrieval-only", action="store_true")
    parser.add_argument("--embedding-model", help="Optional FastEmbed model to rerank BM25 candidates")
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--revision", default=MODEL_REVISION)
    parser.add_argument("--model-path", help="Local MLX model directory for the recorded revision")
    parser.add_argument("--no-thinking", action="store_true", help="Disable thinking in the local chat template")
    parser.add_argument("--endpoint", help="Optional compatible API base URL, including /v1")
    args = parser.parse_args()
    if args.no_thinking and args.endpoint:
        parser.error("--no-thinking is configured on the server when using --endpoint")
    args.cache.mkdir(parents=True, exist_ok=True)
    model = None
    if not args.retrieval_only:
        model = (HTTPModel(args.endpoint, args.model) if args.endpoint
                 else LocalModel(args.model_path or args.model, args.revision, no_thinking=args.no_thinking))
    for dataset in args.dataset or ("fastapi", "techqa"):
        run(dataset, args, model)


if __name__ == "__main__":
    main()
