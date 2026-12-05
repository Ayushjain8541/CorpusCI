"""Run the frozen stale-expectation experiment and replay paired trigger policies."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import statistics
import tarfile
from time import perf_counter, sleep
from urllib.error import HTTPError, URLError

from validation.corpora import download, read_jsonl
from validation.evidence import BM25, Span, best_set_counts, covers, merge
from validation.selector import HTTPModel, MAX_TOKENS, PROMPT as SELECTOR_PROMPT, select
from validation.stale import (
    Anchor, apply_edits, cache_key, evidence_change, evidence_items, fingerprint,
    fused_retrieve, headings, judge_messages, outcome, parse_verdict, plan, section, track_anchor,
)

DATA = Path(__file__).resolve().parent / "data/stale"
JUDGE_PROMPT = Path(__file__).with_name("stale_judge_prompt.txt").read_text(encoding="utf-8").strip()
METHODS = {
    "full": ("full", None),
    "retrieval": ("retrieval", None),
    "passage_reference": ("passage", "reference"),
    "passage_single_alternative": ("passage", "single"),
    "passage_automatic": ("passage", "automatic"),
    "document_reference": ("document", "reference"),
    "document_automatic": ("document", "automatic"),
    "hybrid_reference": ("hybrid", "reference"),
    "hybrid_automatic": ("hybrid", "automatic"),
}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def archive_docs(revision, checksum, cache):
    prefix = f"fastapi-{revision}/"
    archive = download(f"https://codeload.github.com/fastapi/fastapi/tar.gz/{revision}",
                       cache / f"fastapi-{revision}.tar.gz", checksum)
    with tarfile.open(archive) as bundle:
        return dict(sorted((m.name[len(prefix):], bundle.extractfile(m).read().decode("utf-8")) for m in bundle
                           if m.isfile() and m.name.startswith(prefix + "docs/en/docs/")
                           and m.name.endswith(".md")))


def snapshot_hash(docs):
    return fingerprint({path: sha256(text.encode()).hexdigest() for path, text in docs.items()})


def verify_spans(docs, options):
    for option in options:
        for ref in option:
            text = docs[ref["path"]]
            start, end = ref["start_char"], ref["end_char"]
            if not 0 <= start < end <= len(text) or text[start:end] != ref["quote"]:
                raise ValueError(f"Source anchor mismatch: {ref['path']} at {start}")
            if tuple(ref["heading"]) != section(headings(text), start):
                raise ValueError(f"Source heading mismatch: {ref['path']} at {start}")


def transport(model, messages):
    for attempt in range(1, 4):
        try:
            raw, usage = model(messages)
            return raw, {**usage, "attempts": attempt}
        except HTTPError as error:
            if error.code not in {429, 500, 502, 503, 504}:
                raise
            last_error = f"http_{error.code}"
        except (TimeoutError, URLError) as error:
            last_error = type(error).__name__
        if attempt < 3:
            sleep(2 ** attempt)
    return "", {"attempts": attempt, "transport_error": last_error}


def live_judge(model, messages, available):
    started = perf_counter()
    raw, usage = transport(model, messages)
    verdict, citations, invalid = parse_verdict(raw, available)
    return {"verdict": verdict, "citations": citations, "error": usage.get("transport_error") or invalid,
            "usage": {**usage, "seconds": perf_counter() - started}, "raw": raw}


def prepare(manifest, protocol, cases, labels, cache):
    @lru_cache(maxsize=None)
    def load(revision):
        return archive_docs(revision, manifest["archive_sha256"][revision], cache)

    by_scene = defaultdict(list)
    for case in cases:
        by_scene[case["scenario"]].append(case)

    prepared = []
    for scenario in manifest["scenarios"]:
        if not by_scene[scenario["id"]]:
            continue
        base_rev, candidate_rev = scenario["base_revision"], scenario["candidate_revision"]
        old = apply_edits(load(base_rev), scenario["fixtures"])
        candidate = apply_edits(old if base_rev == candidate_rev else load(candidate_rev), scenario["edits"])
        if snapshot_hash(old) != scenario["base_hash"] or snapshot_hash(candidate) != scenario["candidate_hash"]:
            raise ValueError(f"Frozen snapshot changed: {scenario['id']}")
        base_index, candidate_index = BM25(old), BM25(candidate)
        base_scopes = {path: headings(text) for path, text in old.items()}
        new_scopes = {path: headings(text) for path, text in candidate.items()}
        for case in by_scene[scenario["id"]]:
            label = labels[case["id"]]
            verify_spans(old, label["reference_links"])
            verify_spans(candidate, label["candidate_evidence"])
            args = (case["question"], case["expected_answer"], protocol["branch_depth"], protocol["candidate_depth"])
            old_candidates, _ = fused_retrieve(base_index, *args)
            new_candidates, candidate_branches = fused_retrieve(candidate_index, *args)
            before = evidence_items(old, base_scopes, old_candidates)
            after = evidence_items(candidate, new_scopes, new_candidates)
            anchored = [[Span.from_gold(item) for item in option] for option in label["candidate_evidence"]]

            def coverage(chunks):
                stitched = merge([chunk.span for chunk in chunks])
                return best_set_counts(anchored, lambda target: any(covers(s, target) for s in stitched))
            # Keep only candidate documents for selection and changed anchor paths for replay.
            automatic_docs = {chunk.path for chunk in old_candidates}
            tracked_docs = {ref["path"] for option in label["reference_links"] for ref in option} | automatic_docs
            prepared.append({
                "case": case, "before": before, "after": after, "changed": evidence_change(
                    [fingerprint(item) for item in before], [fingerprint(item) for item in after]),
                "candidate_spans": [asdict(chunk.span) for chunk in new_candidates],
                "gold_retrieval": coverage(new_candidates),
                "branch_gold_retrieval": {name: coverage(chunks) for name, chunks in candidate_branches.items()},
                "old_candidates": old_candidates,
                "old": {p: old[p] for p in tracked_docs},
                "new": {p: candidate[p] for p in tracked_docs if p in candidate},
            })
    return prepared


def setup_case(row, label, model, config):
    case = row["case"]
    args = case["question"], case["expected_answer"]
    before = judge_messages(JUDGE_PROMPT, *args, row["before"])
    after = judge_messages(JUDGE_PROMPT, *args, row["after"])
    prior = live_judge(model, before, len(row["before"]))
    state, support, selected, usage, raw = select(
        lambda messages: transport(model, messages), row["old"], row["old_candidates"], *args,
    )
    ordered = []
    for span, _ in selected:
        doc = row["old"][span.path]
        ordered.append(Anchor(span.path, doc[span.start:span.end], section(headings(doc), span.start)))

    def refs(options):
        return list(dict.fromkeys(Anchor(ref["path"], ref["quote"], tuple(ref["heading"]))
                                  for option in options for ref in option))

    groups = {"reference": refs(label["reference_links"]), "single": refs(label["reference_links"][:1]),
              "automatic": ordered if state == "PROPOSED" else []}
    link_states = {kind: [track_anchor(a, row["old"], row["new"]) for a in anchors]
                   for kind, anchors in groups.items()}
    document_states = {kind: ["intact" if row["old"].get(p) == row["new"].get(p) else "file_changed"
                               for p in sorted({a.path for a in anchors})]
                       for kind, anchors in groups.items()}
    ok = bool(row["after"])
    decisions = {}
    for name, (method, links) in METHODS.items():
        states = (document_states if method == "document" else link_states).get(links, [])
        decisions[name] = plan(method, prior["verdict"], row["changed"], states, ok)

    return {
        "id": case["id"], "scenario": case["scenario"], "gold": label["status"],
        "candidate_material_change": row["changed"], "candidate_spans": row["candidate_spans"],
        "gold_retrieval": row["gold_retrieval"], "branch_gold_retrieval": row["branch_gold_retrieval"], "prior": prior,
        "baseline_key": cache_key(config, before), "candidate_key":cache_key(config, after),
        "link_proposal": {"status": state, "model_status": support, "usage": usage, "raw": raw,
                          "passages": [asdict(span) for span, _ in selected]},
        "reference_alternatives": len(label["reference_links"]), "link_states": link_states,
        "document_states": document_states, "actions": decisions, "messages": after,
    }


def summarize(rows, repeats):
    report = {}
    for method in METHODS:
        rounds = []
        for index in range(repeats):
            count = Counter()
            caught, missed, false = [], [], []
            grouped = defaultdict(Counter)
            times = []
            for row in rows:
                live = row["repeats"][index]
                action = row["actions"][method]
                decision = outcome(action, live["verdict"])
                status = row["gold"]
                count[status.lower()] += 1
                count[decision.lower()] += 1
                g = grouped[row["scenario"]]
                g["cases"] += 1
                if status == "OUTDATED":
                    (caught if decision == "REVIEW" else missed).append(row["id"])
                    if decision != "REVIEW":
                        if decision == "UNTRACKED":
                            count["miss_untracked"] += 1
                        elif decision in {"REUSE", "LINKS_INTACT"}:
                            count["miss_trigger"] += 1
                        elif row["gold_retrieval"][0] < row["gold_retrieval"][1]:
                            count["miss_retrieval_context_incomplete"] += 1
                        else:
                            count["miss_judge_with_complete_labelled_context"] += 1
                elif status == "VALID" and decision == "REVIEW":
                    false.append(row["id"])
                elif status == "UNCLEAR" and decision == "REVIEW":
                    count["unclear_reviewed"] += 1
                if decision == "REVIEW":
                    g["reviews"] += 1
                if action == "JUDGE":
                    g["judge_calls"] += 1
                    count["judge_calls"] += 1
                    count["judge_api_attempts"] += live["usage"].get("attempts", 0)
                    count["prompt_tokens"] += live["usage"].get("prompt_tokens") or 0
                    count["completion_tokens"] += live["usage"].get("completion_tokens") or 0
                    count["judge_invalid"] += live["verdict"] == "INVALID"
                    times.append(live["usage"]["seconds"])
            rounds.append({"counts": dict(count), "caught_outdated_ids": caught,
                           "missed_outdated_ids": missed, "valid_review_ids": false,
                           "by_scenario": dict(grouped), "judge_serial_seconds": sum(times),
                           "median_judge_seconds": statistics.median(times) if times else None})
        report[method] = rounds
    return report


def warm_replay(rows):
    cache = {row["candidate_key"]: row["repeats"][-1]["verdict"] for row in rows
             if row["repeats"][-1]["verdict"] != "INVALID"}
    warm = {}
    for method in METHODS:
        start = perf_counter()
        hits, misses = 0, 0
        for row in rows:
            if row["actions"][method] != "JUDGE":
                continue
            result = cache.get(row["candidate_key"])
            if result is None:
                misses += 1
            else:
                assert result == row["repeats"][-1]["verdict"], "Identical inputs had different recorded verdicts"
                hits += 1
        warm[method] = {"cache_hits": hits, "cache_misses_requiring_call": misses,
                        "lookup_seconds": perf_counter() - start}
    return warm


def assess(report, protocol):
    full = report["full"]
    gates = {}
    for method in ("retrieval", "hybrid_reference", "hybrid_automatic"):
        gates[method] = []
        for scores, baseline in zip(report[method], full, strict=True):
            caught, missed = scores["caught_outdated_ids"], scores["missed_outdated_ids"]
            calls, baseline_calls = scores["counts"].get("judge_calls", 0), baseline["counts"].get("judge_calls", 0)
            gates[method].append({
                "preserves_full_stale_ids": set(baseline["caught_outdated_ids"]) <= set(caught),
                "minimum_absolute_recall": len(caught) / (len(caught) + len(missed))
                >= protocol["minimum_outdated_review_recall"],
                "minimum_inference_savings": baseline_calls > 0 and (
                    1 - calls / baseline_calls >= protocol["minimum_inference_savings_vs_full"]),
                "valid_review_limit": len(scores["valid_review_ids"]) <= len(baseline["valid_review_ids"])
                + protocol["max_extra_valid_reviews_vs_full"],
            })
        ordered = report["retrieval"]
        if method.startswith("hybrid"):
            for flags, scores, retrieval in zip(gates[method], report[method], ordered, strict=True):
                flags["meaningful_gain_vs_retrieval"] = (
                    len(set(scores["caught_outdated_ids"]) - set(retrieval["caught_outdated_ids"]))
                    >= protocol["minimum_additional_outdated_caught_vs_retrieval"]
                    and set(retrieval["caught_outdated_ids"]) <= set(scores["caught_outdated_ids"])
                    and len(scores["valid_review_ids"]) <= len(retrieval["valid_review_ids"])
                    + protocol["max_extra_valid_reviews_vs_retrieval"])
    return gates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("validation/.cache/stale"))
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--split", choices=("dev", "held_out", "probe"), default="held_out")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if not os.getenv("CORPUSCI_MODEL_API_KEY"):
        parser.error("Set CORPUSCI_MODEL_API_KEY to your SoCLaaS key")
    args.cache.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    data = DATA / "probe" if args.split == "probe" else DATA
    protocol = read_json(DATA / "protocol.json")
    assert protocol["max_tokens"] == MAX_TOKENS and protocol["temperature"] == 0
    manifest = read_json(data / "snapshots.json")
    scenario_ids = {s["id"] for s in manifest["scenarios"] if s["split"] == args.split}
    cases = [case for case in read_jsonl(data / "cases.jsonl") if case["scenario"] in scenario_ids]
    labels = {row["id"]: row for row in read_jsonl(data / "gold.jsonl")}
    started = perf_counter()
    rows = prepare(manifest, protocol, cases, labels, args.cache)
    prepared_seconds = perf_counter() - started
    config = {key: protocol[key] for key in ("model", "endpoint", "temperature", "max_tokens")}
    config["judge_prompt_sha256"] = sha256(JUDGE_PROMPT.encode()).hexdigest()
    config["selector_prompt_sha256"] = sha256(SELECTOR_PROMPT.encode()).hexdigest()
    model = HTTPModel(protocol["endpoint"], protocol["model"])
    repeats = 1 if args.split == "dev" else protocol["uncached_repeats"]
    print(f"{args.split}: {len(rows)} prepared pairs", flush=True)
    live_started = perf_counter()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        setup = list(pool.map(lambda row: setup_case(row, labels[row["case"]["id"]], model, config), rows))
        print(f"Seeded {len(setup)} prior judgments and automatic mappings", flush=True)
        for row in setup:
            row["repeats"] = []
        for replicate in range(repeats):
            results = pool.map(lambda row: live_judge(model, row["messages"], len(row["candidate_spans"])), setup)
            for row, result in zip(setup, results, strict=True):
                row["repeats"].append(result)
            print(f"Finished paired repeat {replicate + 1}/{repeats}", flush=True)
    live_seconds = perf_counter() - live_started
    report = summarize(setup, repeats)
    seed = [row["prior"] for row in setup]
    auto = [row["link_proposal"] for row in setup]
    fixture_hashes = {name: sha256((data / name).read_bytes()).hexdigest()
                      for name in ("cases.jsonl", "gold.jsonl", "snapshots.json")}
    fixture_hashes["protocol.json"] = sha256((DATA / "protocol.json").read_bytes()).hexdigest()
    summary = {"split": args.split, "pairs": len(setup), "snapshots": len(scenario_ids),
               "repeats": repeats, "config": config, "methods": report,
               "decision_gate": {} if args.split == "probe" else assess(report, protocol),
               "warm_cache": warm_replay(setup),
               "setup": {"baseline_judge_calls": len(seed), "automatic_selector_calls": len(auto),
                         "valid_prior_judgments": sum(s["verdict"] == "SUPPORTED" for s in seed),
                         "automatic_link_coverage": sum(bool(r["link_states"]["automatic"]) for r in setup),
                         "any_automatic_passages": sum(bool(r["link_proposal"]["passages"]) for r in setup),
                         "setup_prompt_tokens": sum(x["usage"].get("prompt_tokens") or 0 for x in seed + auto),
                         "setup_completion_tokens": sum(x["usage"].get("completion_tokens") or 0 for x in seed + auto),
                         "retrieval_setup_wall_seconds": prepared_seconds,
                         "actual_shared_model_wall_seconds": live_seconds},
               "judge_variability": [row["id"] for row in setup
                                     if len({v["verdict"] for v in row["repeats"]}) > 1],
               "fixture_sha256": fixture_hashes}
    write_json(args.output / "metrics.json", summary)
    with (args.output / "predictions.jsonl").open("w", encoding="utf-8") as file:
        for row in setup:
            row.pop("messages")
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
