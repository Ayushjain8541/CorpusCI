"""Read the documentation and evaluation inputs from immutable Git objects."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from typing import Mapping


COMMIT_ID = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")
CASE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
REGULAR_MODES = {"100644", "100755"}


class SnapshotError(ValueError):
    """A Git input is unavailable or fails its format requirements."""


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
    commit: str
    docs: dict[str, str]
    cases: dict[str, Case]
    retentions: dict[str, Retention]
    source_sha256: str
    cases_sha256: str
    retentions_sha256: str


def _git(repo: Path, *args: str) -> bytes:
    try:
        return subprocess.run(
            ["git", "--no-replace-objects", "-C", str(repo), *args],
            check=True,
            capture_output=True,
            timeout=30,
        ).stdout
    except (OSError, subprocess.SubprocessError) as error:
        raise SnapshotError(f"Cannot read Git objects ({args[0]}).") from error


def _relative_path(path: str) -> None:
    if "\\" in path or "\0" in path or any(part in {"", ".", ".."} for part in path.split("/")):
        raise SnapshotError(f"Expected a canonical repository-relative path: {path!r}.")


def _tree(repo: Path, commit: str) -> dict[str, tuple[str, str]]:
    if not COMMIT_ID.fullmatch(commit) or _git(repo, "cat-file", "-t", commit) != b"commit\n":
        raise SnapshotError("Expected the full lowercase SHA of a Git commit.")
    entries = {}
    for entry in _git(repo, "ls-tree", "-r", "-z", commit).split(b"\0"):
        if entry:
            metadata, raw_path = entry.split(b"\t", 1)
            mode, _, oid = metadata.decode("ascii").split()
            entries[raw_path.decode("utf-8", errors="surrogateescape")] = (mode, oid)
    return entries


def _blob(repo: Path, path: str, entry: tuple[str, str]) -> bytes:
    mode, oid = entry
    if mode not in REGULAR_MODES:
        raise SnapshotError(f"{path!r} must be a regular Git blob.")
    return _git(repo, "cat-file", "blob", oid)


def _utf8(blob: bytes, path: str) -> str:
    try:
        return blob.decode("utf-8")
    except UnicodeDecodeError as error:
        raise SnapshotError(f"{path!r} must be UTF-8.") from error


def _docs(repo: Path, docs_dir: str, entries: dict[str, tuple[str, str]]) -> dict[str, str]:
    _relative_path(docs_dir)
    for path, entry in entries.items():
        if path == docs_dir or docs_dir.startswith(path + "/"):
            if entry[0] not in REGULAR_MODES:
                raise SnapshotError(f"{path!r} must be a regular Git blob.")
    docs = {}
    for path, entry in sorted(entries.items()):
        if not path.startswith(docs_dir + "/"):
            continue
        if entry[0] not in REGULAR_MODES:
            raise SnapshotError(f"{path!r} must be a regular Git blob.")
        if path.endswith(".md"):
            try:
                path.encode("utf-8")
            except UnicodeEncodeError as error:
                raise SnapshotError("Markdown paths must be UTF-8.") from error
            docs[path] = _utf8(_blob(repo, path, entry), path)
    if not docs:
        raise SnapshotError(f"{docs_dir!r} must contain at least one Markdown file.")
    return docs


def read_docs(repo: Path, commit: str, docs_dir: str = "docs") -> dict[str, str]:
    return _docs(repo, docs_dir, _tree(repo, commit))


def canonical_digest(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(payload.encode("utf-8")).hexdigest()


def source_digest(docs: Mapping[str, str]) -> str:
    return canonical_digest({
        path: sha256(text.encode("utf-8")).hexdigest() for path, text in docs.items()
    })


def _json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def _records(blob: bytes, path: str, fields: set[str]):
    for number, line in enumerate(_utf8(blob, path).split("\n"), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line, object_pairs_hook=_json_object)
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


def read_snapshot(
    repo: Path,
    commit: str,
    docs_dir: str = "docs",
    cases_path: str = "corpusci/cases.jsonl",
    reviews_path: str = "corpusci/reviews.jsonl",
) -> Snapshot:
    for path in (docs_dir, cases_path, reviews_path):
        _relative_path(path)
    entries = _tree(repo, commit)
    docs = _docs(repo, docs_dir, entries)
    if cases_path not in entries:
        raise SnapshotError(f"Missing evaluation file: {cases_path}")
    cases_blob = _blob(repo, cases_path, entries[cases_path])
    reviews_blob = _blob(repo, reviews_path, entries[reviews_path]) if reviews_path in entries else b""

    cases = {}
    for number, row in _records(cases_blob, cases_path, {"id", "question", "expected_answer"}):
        case = Case(**row)
        if case.id in cases:
            raise SnapshotError(f"{cases_path}:{number}: duplicate case id {case.id!r}")
        cases[case.id] = case
    if not cases:
        raise SnapshotError(f"{cases_path} must contain at least one case.")

    retentions = {}
    for number, row in _records(reviews_blob, reviews_path, {"id", "review_key", "reason"}):
        retention = Retention(**row)
        if retention.id in retentions or not SHA256.fullmatch(retention.review_key):
            raise SnapshotError(f"{reviews_path}:{number}: duplicate id or invalid review key")
        retentions[retention.id] = retention

    return Snapshot(
        commit, docs, cases, retentions, source_digest(docs),
        sha256(cases_blob).hexdigest(), sha256(reviews_blob).hexdigest(),
    )
