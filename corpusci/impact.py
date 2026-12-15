"""Find candidate cases and evidence from the corpus and the document delta."""
from dataclasses import dataclass

from corpusci.retrieval import BM25, Chunk, fused_retrieve
from corpusci.snapshot import Case, Snapshot


@dataclass(frozen=True)
class Evidence:
    path: str
    start_line: int
    end_line: int
    text: str


@dataclass(frozen=True)
class SourceDelta:
    added: tuple[str, ...]
    modified: tuple[str, ...]
    deleted: tuple[str, ...]


@dataclass(frozen=True)
class Impact:
    case_id: str
    reasons: tuple[str, ...]
    candidate_evidence: tuple[Evidence, ...]


@dataclass(frozen=True)
class ImpactScan:
    delta: SourceDelta
    cases: dict[str, Impact]


def _search(index: BM25, case: Case, limit: int) -> list[Chunk]:
    return fused_retrieve(index, case.question, case.expected_answer, 6, limit)[0]


def _search_delta(index: BM25, case: Case) -> list[Chunk]:
    if len(index.chunks) <= 4:
        return index.chunks
    return _search(index, case, 4)


def _signature(docs: dict[str, str], chunks: list[Chunk]) -> list[tuple[str, str]]:
    return [(c.path, " ".join(docs[c.path][c.span.start:c.span.end].split())) for c in chunks]


def _source_evidence(chunk: Chunk, docs: dict[str, str]) -> Evidence:
    span = chunk.span
    doc = docs[span.path]
    end = span.end
    while end > span.start and doc[end - 1] == "\n":
        end -= 1
    # A CR paired with the LF at the boundary is a delimiter, not excerpt content.
    if span.start < end < len(doc) and doc[end - 1] == "\r" and doc[end] == "\n":
        end -= 1
    excerpt = doc[span.start:end]
    start_line = doc.count("\n", 0, span.start) + 1
    return Evidence(span.path, start_line, start_line + excerpt.count("\n"), excerpt)


def find_impacts(base: Snapshot, candidate: Snapshot) -> ImpactScan:
    old_paths = base.docs.keys()
    new_paths = candidate.docs.keys()
    delta = SourceDelta(
        tuple(sorted(new_paths - old_paths)),
        tuple(sorted(path for path in old_paths & new_paths if base.docs[path] != candidate.docs[path])),
        tuple(sorted(old_paths - new_paths)),
    )
    before_delta = BM25({path: base.docs[path] for path in sorted(delta.modified + delta.deleted)})
    after_delta = BM25({path: candidate.docs[path] for path in sorted(delta.modified + delta.added)})
    before = BM25(dict(sorted(base.docs.items())))
    after = BM25(dict(sorted(candidate.docs.items()))) if delta.added or delta.modified or delta.deleted else before

    impacts = {}
    for case_id in sorted(base.cases.keys() | candidate.cases.keys()):
        case = candidate.cases.get(case_id)
        if case is None:
            impacts[case_id] = Impact(case_id, ("CASE_REMOVED",), ())
            continue

        reasons = []
        if case_id not in base.cases:
            reasons.append("CASE_ADDED")
        elif base.cases[case_id] != case:
            reasons.append("CASE_CHANGED")

        current = _search(after, case, 8)
        if before is not after and _signature(base.docs, _search(before, case, 8)) != _signature(
            candidate.docs, current
        ):
            reasons.append("RETRIEVED_EVIDENCE_CHANGED")
        changed = _search_delta(after_delta, case)
        if changed or _search_delta(before_delta, case):
            reasons.append("CHANGED_DOCUMENT")

        positions = {}
        if reasons:
            positions = {chunk.span: chunk for chunk in [*changed, *current]}
        evidence = tuple(_source_evidence(c, candidate.docs) for c in list(positions.values())[:8])
        impacts[case_id] = Impact(case_id, tuple(reasons), evidence)

    return ImpactScan(delta, impacts)
