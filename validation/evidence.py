"""Offset-preserving chunks, lexical retrieval, and exact source-backed scoring."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import log1p
import re


@dataclass(frozen=True, order=True)
class Span:
    path: str
    start: int
    end: int

    @classmethod
    def from_gold(cls, label):
        return cls(label["path"], label["start_char"], label["end_char"])


@dataclass(frozen=True)
class Chunk:
    path: str
    units: tuple

    @property
    def span(self):
        return Span(self.path, self.units[0][0], self.units[-1][1])


def units(text, max_chars=260):
    for match in re.finditer(r"[^\n]+\n*|\n+", text):
        start, end = match.span()
        while end - start > max_chars:
            stop = text.rfind(" ", start + max_chars // 2, start + max_chars)
            stop = start + max_chars if stop < 0 else stop + 1
            yield start, stop
            start = stop
        if end > start:
            yield start, end


def chunk_documents(docs, chunk_chars=1500, overlap_chars=330):
    for path, text in docs.items():
        pieces = list(units(text))
        first, last = 0, 0
        while first < len(pieces):
            while last < len(pieces) and pieces[last][1] - pieces[first][0] <= chunk_chars:
                last += 1
            yield Chunk(path, tuple(pieces[first:last]))
            if last == len(pieces):
                break
            end = pieces[last - 1][1]
            next_first = last
            while next_first > first + 1 and end - pieces[next_first - 1][0] <= overlap_chars:
                next_first -= 1
            first = next_first


def terms(value):
    return re.findall(r"[^\W_]+", value.casefold())


class BM25:
    def __init__(self, docs):
        self.chunks = list(chunk_documents(docs))
        self.postings = defaultdict(list)
        lengths = []
        for index, chunk in enumerate(self.chunks):
            span = chunk.span
            counts = Counter(terms(docs[span.path][span.start:span.end]))
            lengths.append(sum(counts.values()))
            for term, frequency in counts.items():
                self.postings[term].append((index, frequency))
        self.average = sum(lengths) / len(lengths)
        self.norm = [1.2 * (0.25 + 0.75 * length / self.average) for length in lengths]

    def retrieve(self, query, depth):
        scores = defaultdict(float)
        for term in dict.fromkeys(terms(query)):
            postings = self.postings.get(term, ())
            if not postings:
                continue
            weight = log1p((len(self.chunks) - len(postings) + 0.5) / (len(postings) + 0.5))
            for index, frequency in postings:
                scores[index] += weight * (frequency * 2.2 / (frequency + self.norm[index]))
        ranked = sorted(scores, key=lambda index: (-scores[index], index))[:depth]
        return [self.chunks[index] for index in ranked]


def merge(spans):
    result = []
    for span in sorted(set(spans)):
        if result and result[-1].path == span.path and result[-1].end >= span.start:
            prev = result.pop()
            span = Span(span.path, prev.start, max(prev.end, span.end))
        result.append(span)
    return result


def covers(outer, inner):
    return outer.path == inner.path and outer.start <= inner.start and outer.end >= inner.end


def contains(spans, gold):
    return any(covers(outer, gold) for outer in merge(spans))


def matches(predicted, gold):
    # Allow surrounding source context only when the entire labelled substring is covered.
    length = gold.end - gold.start
    return covers(predicted, gold) and predicted.end - predicted.start <= length + max(160, min(600, length))


def best_set_counts(sets, covered):
    return max(((sum(covered(span) for span in option), len(option)) for option in sets),
               key=lambda pair: (pair[0] / pair[1], pair[0]), default=(0, 0))


def score(predicted, sets):
    # Deduplicate overlapping predictions that can only credit the same gold span.
    unique = sorted(set(predicted), key=lambda span: (span.end - span.start, span))
    all_gold = set(span for option in sets for span in option)
    seen, valid, total = set(), 0, 0
    for span in unique:
        credited = {gold for gold in all_gold if matches(span, gold)}
        if credited and credited <= seen:
            continue
        valid += bool(credited)
        total += 1
        seen.update(credited)
    found, required = best_set_counts(sets, seen.__contains__)
    return valid, total, found, required


def lexical_spans(docs, candidates, answer):
    if not answer:
        return []
    results = set()
    for area in merge(candidates):
        for match in re.finditer(re.escape(answer), docs[area.path][area.start:area.end]):
            results.add(Span(area.path, area.start + match.start(), area.start + match.end()))
    return sorted(results)


def source_spans(chunks, selections):
    selected, invalid = {}, 0
    for choice in selections:
        if not isinstance(choice, dict):
            invalid += 1
            continue
        c, first, last = (choice.get(key) for key in ("c", "start", "end"))
        if (any(type(value) is not int for value in (c, first, last)) or not 1 <= c <= len(chunks)
                or not 1 <= first <= last <= len(chunks[c - 1].units)):
            invalid += 1
            continue
        chunk = chunks[c - 1]
        span = Span(chunk.path, chunk.units[first - 1][0], chunk.units[last - 1][1])
        why = choice.get("why")
        selected.setdefault(span, why if isinstance(why, str) else "")
    return list(selected.items()), invalid


class DenseReranker:
    """Optional cosine reranking within the top 40 BM25 candidates."""

    def __init__(self, index, docs, model_name, cache):
        from fastembed import TextEmbedding

        self.index = index
        self.docs = docs
        self.model = TextEmbedding(model_name=model_name, cache_dir=str(cache), threads=2)
        self.vectors = {}
        self.chunks = index.chunks

    def retrieve(self, query, depth):
        import numpy as np

        pool = self.index.retrieve(query, max(40, depth))
        if not pool:
            return []
        missing = [chunk for chunk in pool if chunk not in self.vectors]
        if missing:
            passages = [self.docs[span.path][span.start:span.end]
                        for span in (chunk.span for chunk in missing)]
            vectors = self.model.passage_embed(passages)
            self.vectors.update(zip(missing, vectors, strict=True))
        query_vec = next(self.model.query_embed(query))
        matrix = np.stack([self.vectors[chunk] for chunk in pool])
        denominators = np.linalg.norm(matrix, axis=1) * np.linalg.norm(query_vec)
        scores = (matrix @ query_vec) / np.maximum(denominators, 1e-12)
        return [pool[i] for i in np.argsort(-scores, kind="stable")[:depth]]
