"""Compare two selector runs on the same cases and ordered retrieval candidates."""
import argparse
import json
from pathlib import Path

from validation.corpora import read_jsonl
from validation.run import summarize


def check_pair(baseline, challenger):
    for key in ("id", "type", "support", "candidates", "candidate_complete", "lexical_counts"):
        if baseline[key] != challenger[key]:
            raise ValueError(f"{key} mismatch for {baseline['id']}")


def complete(row):
    _, _, found, required = row["evidence_counts"]
    return required > 0 and found == required


def compare(baseline_path, challenger_path):
    baseline = read_jsonl(baseline_path / "predictions.jsonl")
    challenger = read_jsonl(challenger_path / "predictions.jsonl")
    reference = json.loads((baseline_path / "metrics.json").read_text())
    candidate = json.loads((challenger_path / "metrics.json").read_text())
    for key in ("dataset", "corpus", "split", "depth_locked_from_dev", "document_count", "chunk_count"):
        if reference[key] != candidate[key]:
            raise ValueError(f"Dataset configuration mismatch: {key}")
    for key in ("prompt_sha256", "temperature"):
        if reference["settings"][key] != candidate["settings"][key]:
            raise ValueError(f"Selector setting mismatch: {key}")
    if len(baseline) != len(challenger) or not baseline:
        raise ValueError("The comparison needs the same nonempty set of cases in both runs")

    paired = {"both": [], "baseline_only": [], "challenger_only": [], "neither": []}
    multi_passage = []
    for older, newer in zip(baseline, challenger, strict=True):
        check_pair(older, newer)
        if older["support"] != "full":
            continue
        # Separate selection changes from cases which lack a complete gold set in the shortlist.
        bucket = {
            (True, True): "both", (True, False): "baseline_only",
            (False, True): "challenger_only", (False, False): "neither",
        }[complete(older), complete(newer)]
        paired[bucket].append(older["id"])
        if older["type"] == "multi_passage":
            multi_passage.append({
                "id": older["id"],
                "candidate_complete": older["candidate_complete"],
                "baseline_evidence_counts": older["evidence_counts"],
                "challenger_evidence_counts": newer["evidence_counts"],
                "baseline_outcome": older["outcome"],
                "challenger_outcome": newer["outcome"],
            })
    return {
        "dataset": reference["dataset"],
        "cases_compared": len(baseline),
        "prompt_sha256": reference["settings"]["prompt_sha256"],
        "baseline": {"settings": reference["settings"], **summarize(baseline)},
        "challenger": {"settings": candidate["settings"], **summarize(challenger)},
        "paired_complete_evidence": paired,
        "multi_passage_cases": multi_passage,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="Dataset directory from the reference run")
    parser.add_argument("challenger", type=Path, help="Dataset directory from the new selector run")
    args = parser.parse_args()
    print(json.dumps(compare(args.baseline, args.challenger), indent=2))


if __name__ == "__main__":
    main()
