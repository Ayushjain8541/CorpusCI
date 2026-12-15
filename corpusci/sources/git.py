"""Read knowledge and evaluation data from immutable Git objects."""
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess

from corpusci.snapshot import Snapshot, SnapshotError, build_snapshot, decode_utf8


COMMIT_ID = re.compile(r"[0-9a-f]{40}")
_REGULAR_MODES = {"100644", "100755"}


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


@dataclass(frozen=True)
class GitSource:
    repo: Path
    commit: str
    docs_dir: str = "docs"
    name = "git"

    def _tree(self) -> dict[str, tuple[str, str]]:
        if not COMMIT_ID.fullmatch(self.commit) or _git(self.repo, "cat-file", "-t", self.commit) != b"commit\n":
            raise SnapshotError("Expected the full lowercase SHA of a Git commit.")
        entries = {}
        for entry in _git(self.repo, "ls-tree", "-r", "-z", self.commit).split(b"\0"):
            if entry:
                metadata, raw_path = entry.split(b"\t", 1)
                mode, _, oid = metadata.decode("ascii").split()
                entries[raw_path.decode("utf-8", errors="surrogateescape")] = (mode, oid)
        return entries

    def _blob(self, path: str, entry: tuple[str, str]) -> bytes:
        mode, oid = entry
        if mode not in _REGULAR_MODES:
            raise SnapshotError(f"{path!r} must be a regular Git blob.")
        return _git(self.repo, "cat-file", "blob", oid)

    def _documents(self, entries: dict[str, tuple[str, str]]) -> dict[str, str]:
        _relative_path(self.docs_dir)
        for path, (mode, _) in entries.items():
            if (path == self.docs_dir or self.docs_dir.startswith(path + "/")) and mode not in _REGULAR_MODES:
                raise SnapshotError(f"{path!r} must be a regular Git blob.")
        docs = {}
        for path, entry in sorted(entries.items()):
            if not path.startswith(self.docs_dir + "/"):
                continue
            if entry[0] not in _REGULAR_MODES:
                raise SnapshotError(f"{path!r} must be a regular Git blob.")
            if path.endswith(".md"):
                try:
                    path.encode("utf-8")
                except UnicodeEncodeError as error:
                    raise SnapshotError("Markdown paths must be UTF-8.") from error
                docs[path] = decode_utf8(self._blob(path, entry), path)
        if not docs:
            raise SnapshotError(f"{self.docs_dir!r} must contain at least one Markdown file.")
        return docs

    def read_documents(self) -> dict[str, str]:
        return self._documents(self._tree())

    def read_check_input(
        self, cases_path: str = "corpusci/cases.jsonl", reviews_path: str = "corpusci/reviews.jsonl",
    ) -> Snapshot:
        for path in (self.docs_dir, cases_path, reviews_path):
            _relative_path(path)
        entries = self._tree()
        docs = self._documents(entries)
        if cases_path not in entries:
            raise SnapshotError(f"Missing evaluation file: {cases_path}")
        cases_blob = self._blob(cases_path, entries[cases_path])
        if reviews_path in entries:
            reviews_blob = self._blob(reviews_path, entries[reviews_path])
        elif any(path.startswith(reviews_path + "/") for path in entries):
            raise SnapshotError(f"{reviews_path!r} must be a regular Git blob.")
        else:
            reviews_blob = b""
        return build_snapshot(docs, cases_blob, cases_path, reviews_blob, reviews_path)
