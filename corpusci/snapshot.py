"""Build evaluator inputs from source text and evaluation records."""
from dataclasses import dataclass
from hashlib import sha256
import json
import re
from typing import Mapping

from corpusci.json_data import load_json


SHA256 = re.compile(r"[0-9a-f]{64}")
CASE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")


class SnapshotError(ValueError):
    """A source or evaluation input is unavailable or invalid."""


@dataclass(frozen=True)
class Case:
    id: str
    question: str
    expected_answer: str


@dataclass(frozen=True)
class Retention:
    id: str
    review_key: str
    reason: str


@dataclass(frozen=True)
class Snapshot:
    docs: dict[str, str]
    cases: dict[str, Case]
    retentions: dict[str, Retention]
    source_sha256: str
    cases_sha256: str
    retentions_sha256: str


def decode_utf8(blob: bytes, path: str) -> str:
    try:
        return blob.decode("utf-8")
    except UnicodeDecodeError as error:
        raise SnapshotError(f"{path!r} must be UTF-8.") from error


def canonical_digest(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(payload.encode("utf-8")).hexdigest()


def source_digest(docs: Mapping[str, str]) -> str:
    return canonical_digest({
        path: sha256(text.encode("utf-8")).hexdigest() for path, text in docs.items()
    })


def _records(blob: bytes, path: str, fields: set[str]):
    for number, line in enumerate(decode_utf8(blob, path).split("\n"), start=1):
        if not line.strip():
            continue
        try:
            row = load_json(line)
            if not isinstance(row, dict) or row.keys() != fields:
                raise ValueError("expected fields " + ", ".join(sorted(fields)))
            if any(not isinstance(value, str) or not value.strip() for value in row.values()):
                raise ValueError("expected non-empty strings")
            for value in row.values():
                value.encode("utf-8")
            if not CASE_ID.fullmatch(row["id"]):
                raise ValueError("invalid case id")
        except (ValueError, RecursionError) as error:
            message = "invalid UTF-8 string" if isinstance(error, UnicodeEncodeError) else str(error)
            raise SnapshotError(f"{path}:{number}: {message}") from error
        yield number, row


def build_snapshot(
    docs: dict[str, str],
    cases_blob: bytes,
    cases_label: str,
    reviews_blob: bytes,
    reviews_label: str,
    *,
    source_sha256: str | None = None,
) -> Snapshot:
    """Assemble a check input, reusing the digest of an already verified corpus."""

    cases = {}
    for number, row in _records(cases_blob, cases_label, {"id", "question", "expected_answer"}):
        case = Case(**row)
        if case.id in cases:
            raise SnapshotError(f"{cases_label}:{number}: duplicate case id {case.id!r}")
        cases[case.id] = case
    if not cases:
        raise SnapshotError(f"{cases_label} must contain at least one case.")

    retentions = {}
    for number, row in _records(reviews_blob, reviews_label, {"id", "review_key", "reason"}):
        retention = Retention(**row)
        if retention.id in retentions or not SHA256.fullmatch(retention.review_key):
            raise SnapshotError(f"{reviews_label}:{number}: duplicate id or invalid review key")
        retentions[retention.id] = retention

    return Snapshot(
        docs, cases, retentions, source_digest(docs) if source_sha256 is None else source_sha256,
        sha256(cases_blob).hexdigest(), sha256(reviews_blob).hexdigest(),
    )
