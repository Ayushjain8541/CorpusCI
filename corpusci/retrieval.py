"""Offset-preserving chunks and deterministic lexical retrieval."""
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
    if chunk_chars <= 0:
        raise ValueError("chunk_chars must be positive")
    max_unit_chars = min(260, chunk_chars)
    for path, text in docs.items():
        pieces = list(units(text, max_chars=max_unit_chars))
        first, last = 0, 0
        while first < len(pieces):
            while last < len(pieces) and pieces[last][1] - pieces[first][0] <= chunk_chars:
                last += 1
            yield Chunk(path, tuple(pieces[first:last]))
            if last == len(pieces):
                break
            end = pieces[last - 1][1]
            max_overlap = min(overlap_chars, chunk_chars - (pieces[last][1] - end))
            next_first = last
            while next_first > first + 1 and end - pieces[next_first - 1][0] <= max_overlap:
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
        self.average = sum(lengths) / len(lengths) if lengths else 0.0
        self.norm = [
            1.2 * (0.25 + 0.75 * length / self.average) for length in lengths
        ] if self.average else []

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


def fused_retrieve(index, question, answer, branch_depth, top_k):
    scores = defaultdict(float)
    branches = {
        "question": index.retrieve(question, branch_depth),
        "question_and_expectation": index.retrieve(question + "\n" + answer, branch_depth),
    }
    for chunks in branches.values():
        for rank, chunk in enumerate(chunks, 1):
            scores[chunk] += 1 / (60 + rank)
    ranked = sorted(scores, key=lambda chunk: (-scores[chunk], chunk.path, chunk.span.start))
    return ranked[:top_k], branches
