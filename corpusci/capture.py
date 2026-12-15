"""Persist and verify immutable inputs from knowledge-source adapters."""
from contextlib import suppress
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from typing import Protocol

from corpusci.json_data import load_json
from corpusci.snapshot import CASE_ID, SnapshotError, source_digest


_SCHEMA_VERSION = 1
_FIELDS = {"schema_version", "corpus", "adapter", "source_sha256", "documents"}
_ADAPTERS = {"git", "postgresql", "s3"}
_INVALID_ID_CHAR = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")


class SourceAdapter(Protocol):
    name: str

    def read_documents(self) -> dict[str, str]:
        """Return documents or raise SnapshotError with a payload-free diagnostic."""
        ...


@dataclass(frozen=True)
class Capture:
    corpus: str
    adapter: str
    source_sha256: str
    documents: dict[str, str]


def _validate_corpus(corpus: object) -> None:
    if not isinstance(corpus, str) or not CASE_ID.fullmatch(corpus):
        raise SnapshotError("Invalid capture corpus name.")


def _validate_adapter(adapter: object) -> None:
    if not isinstance(adapter, str) or adapter not in _ADAPTERS:
        raise SnapshotError("Unsupported capture adapter.")


def _validate_documents(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        raise SnapshotError("Capture documents must be an object.")
    for doc_id, text in value.items():
        if not isinstance(doc_id, str) or not doc_id or _INVALID_ID_CHAR.search(doc_id):
            raise SnapshotError("Capture document IDs must be nonempty and single-line, without control characters.")
        if not isinstance(text, str):
            raise SnapshotError("Capture documents must contain text values.")
    return value


def _digest(documents: dict[str, str]) -> str:
    try:
        return source_digest(documents)
    except UnicodeEncodeError:
        raise SnapshotError("Capture document IDs and text must be UTF-8.") from None


def capture_source(
    source: SourceAdapter, *, corpus: str, output: Path, allow_empty: bool = False,
) -> Capture:
    _validate_corpus(corpus)
    try:
        adapter = source.name
    except Exception:
        raise SnapshotError("Cannot read capture source adapter name.") from None
    _validate_adapter(adapter)
    try:
        raw_documents = source.read_documents()
    except SnapshotError:
        raise
    except Exception:
        raise SnapshotError(f"Cannot read documents from the {adapter} source.") from None
    documents = _validate_documents(raw_documents)
    if not documents and not allow_empty:
        raise SnapshotError("Empty capture requires explicit opt-in.")
    digest = _digest(documents)
    payload = {
        "schema_version": _SCHEMA_VERSION,
        "corpus": corpus,
        "adapter": adapter,
        "source_sha256": digest,
        "documents": documents,
    }
    try:
        temp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False)
        try:
            with temp:
                json.dump(payload, temp, ensure_ascii=False)
                temp.write("\n")
            # Link only the complete file; an occupied destination is never replaced.
            os.link(temp.name, output)
        finally:
            # Cleanup cannot change the publication result; the temp file is private.
            with suppress(OSError):
                os.unlink(temp.name)
    except FileExistsError:
        raise SnapshotError("Capture output already exists.") from None
    except OSError:
        raise SnapshotError("Cannot write capture artifact.") from None
    except (TypeError, ValueError, RecursionError):
        raise SnapshotError("Cannot serialize capture artifact.") from None
    return Capture(corpus, adapter, digest, documents)


def read_capture(path: Path) -> Capture:
    try:
        payload = load_json(path.read_text(encoding="utf-8"))
    except OSError:
        raise SnapshotError("Cannot read capture artifact.") from None
    except (ValueError, RecursionError):
        raise SnapshotError("Capture artifact must contain unambiguous UTF-8 JSON.") from None
    if not isinstance(payload, dict) or payload.keys() != _FIELDS:
        raise SnapshotError("Invalid capture artifact schema.")
    version = payload["schema_version"]
    if type(version) is not int or version != _SCHEMA_VERSION:
        raise SnapshotError("Unsupported capture artifact schema version.")
    corpus = payload["corpus"]
    adapter = payload["adapter"]
    _validate_corpus(corpus)
    _validate_adapter(adapter)
    documents = _validate_documents(payload["documents"])
    digest = _digest(documents)
    if digest != payload["source_sha256"]:
        raise SnapshotError("Capture source digest mismatch.")
    return Capture(corpus, adapter, digest, documents)
