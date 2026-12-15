"""CLI for comparing Git snapshots and checking staged RAG answers."""
import argparse
import os
from pathlib import Path
import sys
from typing import Sequence

from corpusci.app import AppError, HttpApp
from corpusci.gate import run
from corpusci.judge import JudgeClient, JudgeError
from corpusci.report import EXIT_CODES, GitRevisions, RunError, valid_web_repo, write_report
from corpusci.snapshot import SnapshotError, source_digest
from corpusci.sources.git import GitSource


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="corpusci")
    commands = parser.add_subparsers(dest="command", required=True)
    source_id = commands.add_parser("source-id", help="Fingerprint the Markdown source at a Git commit.")
    source_id.add_argument("--commit", required=True)
    check = commands.add_parser("check", help="Check expectations and staged answers for a Git change.")
    check.add_argument("--base", required=True)
    check.add_argument("--head", required=True)
    check.add_argument("--out", type=Path, required=True, help="New directory for report.json and report.md.")
    check.add_argument("--cases-path", default="corpusci/cases.jsonl")
    check.add_argument("--reviews-path", default="corpusci/reviews.jsonl")
    check.add_argument("--web-repo", metavar="OWNER/REPO", help="Include immutable GitHub evidence links.")
    for command in (source_id, check):
        command.add_argument("--repo", type=Path, required=True)
        command.add_argument("--docs-dir", default="docs")
    return parser


def _require_config(name: str) -> str:
    value = os.environ.get(name, "")
    if not value.strip():
        raise SnapshotError(f"Set {name}.")
    return value


def _run_check(args: argparse.Namespace, app_url: str | None) -> int:
    try:
        args.out.mkdir(parents=True)
    except OSError:
        print("CorpusCI needs a new, writable report directory.", file=sys.stderr)
        return EXIT_CODES["INCOMPLETE"]

    web_repo = args.web_repo
    try:
        if web_repo is not None and not valid_web_repo(web_repo):
            web_repo = None
            raise SnapshotError("Expected --web-repo as OWNER/REPO.")
        snapshots = [
            GitSource(args.repo, commit, args.docs_dir).read_check_input(args.cases_path, args.reviews_path)
            for commit in (args.base, args.head)
        ]
        judge = JudgeClient(
            _require_config("CORPUSCI_JUDGE_URL"), _require_config("CORPUSCI_JUDGE_MODEL"),
            os.environ.get("CORPUSCI_JUDGE_TOKEN"),
        )
        app = HttpApp(app_url or _require_config("CORPUSCI_APP_URL"), os.environ.get("CORPUSCI_APP_TOKEN"))
        report = run(*snapshots, judge.complete, app.answer)
    except (SnapshotError, JudgeError, AppError) as error:
        report = RunError(str(error))

    try:
        write_report(report, args.out, GitRevisions(args.base, args.head), web_repo)
    except OSError:
        print("CorpusCI could not write its report.", file=sys.stderr)
        return EXIT_CODES["INCOMPLETE"]
    status = "INCOMPLETE" if isinstance(report, RunError) else report.status
    print(status)
    return EXIT_CODES[status]


def main(argv: Sequence[str] | None = None, *, app_url: str | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "check":
        return _run_check(args, app_url)
    try:
        print(source_digest(GitSource(args.repo, args.commit, args.docs_dir).read_documents()))
    except SnapshotError as error:
        print(error, file=sys.stderr)
        return EXIT_CODES["INCOMPLETE"]
    return EXIT_CODES["PASS"]


if __name__ == "__main__":
    raise SystemExit(main())
