"""CLI for capturing knowledge and checking staged RAG answers."""
import argparse
import os
from pathlib import Path
import sys
from typing import Sequence

from corpusci.app import AppError, HttpApp
from corpusci.capture import Capture, SourceAdapter, capture_source, read_capture
from corpusci.gate import run
from corpusci.judge import JudgeClient, JudgeError
from corpusci.report import (
    EXIT_CODES, CaptureIdentity, CaptureRevisions, GitRevisions, RunError, valid_web_repo, write_report,
)
from corpusci.snapshot import Snapshot, SnapshotError, build_snapshot, source_digest
from corpusci.sources.git import GitSource
from corpusci.sources.postgresql import PostgreSQLSource
from corpusci.sources.s3 import S3Source


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="corpusci")
    commands = parser.add_subparsers(dest="command", required=True)
    source_id = commands.add_parser("source-id", help="Fingerprint a Git revision or saved capture.")
    source_id.add_argument("--commit")
    source_id.add_argument("--snapshot", type=Path)
    check = commands.add_parser("check", help="Check expectations and staged answers for a knowledge change.")
    check.add_argument("--base")
    check.add_argument("--head")
    check.add_argument("--out", type=Path, required=True, help="New directory for report.json and report.md.")
    check.add_argument("--cases-path")
    check.add_argument("--reviews-path")
    check.add_argument("--base-snapshot", type=Path)
    check.add_argument("--head-snapshot", type=Path)
    check.add_argument("--base-cases", type=Path)
    check.add_argument("--head-cases", type=Path)
    check.add_argument("--head-reviews", type=Path)
    check.add_argument("--web-repo", metavar="OWNER/REPO", help="Include immutable GitHub evidence links.")
    for command in (source_id, check):
        command.add_argument("--repo", type=Path)
        command.add_argument("--docs-dir")

    capture = commands.add_parser("capture", help="Save release documents to a new snapshot file.")
    adapters = capture.add_subparsers(dest="adapter", required=True)
    git = adapters.add_parser("git", help="Read Markdown files from a Git commit.")
    git.add_argument("--repo", type=Path, required=True)
    git.add_argument("--commit", required=True)
    git.add_argument("--docs-dir", default="docs")
    git.set_defaults(allow_empty=False)
    postgres = adapters.add_parser("postgresql", help="Run a read-only PostgreSQL query.")
    postgres.add_argument("--query-file", type=Path, required=True)
    s3 = adapters.add_parser("s3", help="Read text objects from a published S3 release prefix.")
    s3.add_argument("--bucket", required=True)
    s3.add_argument("--prefix", required=True)
    for adapter in (git, postgres, s3):
        adapter.add_argument("--corpus", required=True, help="Stable name for this logical knowledge base.")
        adapter.add_argument("--out", type=Path, required=True, help="Path to a new snapshot file.")
    for adapter in (postgres, s3):
        adapter.add_argument("--allow-empty", action="store_true", help="Allow an intentionally empty corpus.")
    return parser


def _check_flags(
    parser: argparse.ArgumentParser, args: argparse.Namespace, required: tuple[str, ...],
    disallowed: tuple[str, ...] = (),
) -> None:
    for names, missing, message in ((disallowed, False, "cannot be used in this mode"),
                                    (required, True, "required in this mode")):
        flags = [f"--{name.replace('_', '-')}" for name in names if (getattr(args, name) is None) == missing]
        if flags:
            parser.error(f"{', '.join(flags)}: {message}")


def _snapshot_mode(parser: argparse.ArgumentParser, args: argparse.Namespace) -> bool:
    if args.command == "source-id":
        if args.snapshot is not None:
            _check_flags(parser, args, (), ("repo", "commit", "docs_dir"))
            return True
        _check_flags(parser, args, ("repo", "commit"))
        return False

    saved = ("base_snapshot", "head_snapshot", "base_cases", "head_cases")
    if any(getattr(args, name) is not None for name in (*saved, "head_reviews")):
        _check_flags(parser, args, saved, ("repo", "base", "head", "docs_dir", "cases_path", "reviews_path",
                                          "web_repo"))
        return True
    _check_flags(parser, args, ("repo", "base", "head"))
    return False


def _read_eval(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError:
        raise SnapshotError(f"Cannot read evaluation file: {str(path)!r}.") from None


def _assemble(capture: Capture, cases: Path, reviews: Path | None = None) -> Snapshot:
    return build_snapshot(
        capture.documents, _read_eval(cases), str(cases),
        _read_eval(reviews) if reviews is not None else b"", str(reviews),
        source_sha256=capture.source_sha256,
    )


def _try_capture(path: Path) -> Capture | SnapshotError:
    try:
        return read_capture(path)
    except SnapshotError as error:
        return error


def _identity(capture: Capture | SnapshotError) -> CaptureIdentity | None:
    if isinstance(capture, Capture):
        return CaptureIdentity(capture.corpus, capture.adapter, capture.source_sha256)
    return None


def _snapshot_inputs(
    args: argparse.Namespace, base: Capture | SnapshotError, head: Capture | SnapshotError,
) -> tuple[Snapshot, Snapshot]:
    if isinstance(base, SnapshotError):
        raise SnapshotError(f"Base snapshot: {base}")
    if isinstance(head, SnapshotError):
        raise SnapshotError(f"Candidate snapshot: {head}")
    if base.corpus != head.corpus:
        raise SnapshotError("Base and candidate snapshots must name the same corpus.")
    return _assemble(base, args.base_cases), _assemble(head, args.head_cases, args.head_reviews)


def _require_config(name: str) -> str:
    value = os.environ.get(name, "")
    if not value.strip():
        raise SnapshotError(f"Set {name}.")
    return value


def _run_check(args: argparse.Namespace, app_url: str | None, *, snapshot_mode: bool) -> int:
    try:
        args.out.mkdir(parents=True)
    except OSError:
        print("CorpusCI needs a new, writable report directory.", file=sys.stderr)
        return EXIT_CODES["INCOMPLETE"]

    web_repo = args.web_repo
    revisions: GitRevisions | CaptureRevisions
    try:
        if snapshot_mode:
            base = _try_capture(args.base_snapshot)
            head = _try_capture(args.head_snapshot)
            revisions = CaptureRevisions(_identity(base), _identity(head))
            before, after = _snapshot_inputs(args, base, head)
        else:
            revisions = GitRevisions(args.base, args.head)
            if web_repo is not None and not valid_web_repo(web_repo):
                web_repo = None
                raise SnapshotError("Expected --web-repo as OWNER/REPO.")
            docs_dir = args.docs_dir if args.docs_dir is not None else "docs"
            cases_path = args.cases_path if args.cases_path is not None else "corpusci/cases.jsonl"
            reviews_path = args.reviews_path if args.reviews_path is not None else "corpusci/reviews.jsonl"
            before, after = (
                GitSource(args.repo, commit, docs_dir).read_check_input(cases_path, reviews_path)
                for commit in (args.base, args.head)
            )
        judge = JudgeClient(
            _require_config("CORPUSCI_JUDGE_URL"), _require_config("CORPUSCI_JUDGE_MODEL"),
            os.environ.get("CORPUSCI_JUDGE_TOKEN"),
        )
        app = HttpApp(app_url or _require_config("CORPUSCI_APP_URL"), os.environ.get("CORPUSCI_APP_TOKEN"))
        report = run(before, after, judge.complete, app.answer)
    except (SnapshotError, JudgeError, AppError) as error:
        report = RunError(str(error).encode("utf-8", errors="backslashreplace").decode("utf-8"))

    try:
        write_report(report, args.out, revisions, web_repo)
    except OSError:
        print("CorpusCI could not write its report.", file=sys.stderr)
        return EXIT_CODES["INCOMPLETE"]
    status = "INCOMPLETE" if isinstance(report, RunError) else report.status
    print(status)
    return EXIT_CODES[status]


def _capture(args: argparse.Namespace) -> str:
    source: SourceAdapter
    if args.adapter == "git":
        source = GitSource(args.repo, args.commit, args.docs_dir)
    elif args.adapter == "postgresql":
        source = PostgreSQLSource(_require_config("CORPUSCI_POSTGRES_DSN"), args.query_file)
    else:
        source = S3Source(args.bucket, args.prefix)
    return capture_source(source, corpus=args.corpus, output=args.out, allow_empty=args.allow_empty).source_sha256


def main(argv: Sequence[str] | None = None, *, app_url: str | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    snapshot_mode = args.command != "capture" and _snapshot_mode(parser, args)
    if args.command == "check":
        return _run_check(args, app_url, snapshot_mode=snapshot_mode)
    try:
        if args.command == "capture":
            digest = _capture(args)
        elif snapshot_mode:
            digest = read_capture(args.snapshot).source_sha256
        else:
            docs_dir = args.docs_dir if args.docs_dir is not None else "docs"
            digest = source_digest(GitSource(args.repo, args.commit, docs_dir).read_documents())
        print(digest)
    except SnapshotError as error:
        print(error, file=sys.stderr)
        return EXIT_CODES["INCOMPLETE"]
    return EXIT_CODES["PASS"]


if __name__ == "__main__":
    raise SystemExit(main())
