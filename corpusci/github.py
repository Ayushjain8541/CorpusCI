"""Run the pilot check on trusted runner code and publish to the exact PR head."""
import argparse
from base64 import b64encode
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Callable, Mapping, Sequence
from urllib.parse import urlsplit

from corpusci.__main__ import main as corpusci_main
from corpusci.http import JsonHttpError, request_json
from corpusci.json_data import load_json
from corpusci.report import EXIT_CODES, valid_web_repo
from corpusci.snapshot import SHA256
from corpusci.sources.git import COMMIT_ID


STATUS_CONTEXT = "corpusci/mvp"
STATUS_STATES = {"PASS": "success", "FAIL": "failure", "REVIEW_REQUIRED": "failure", "INCOMPLETE": "error"}
REPORT_DIGESTS = (
    "base_source_sha256", "candidate_source_sha256", "base_cases_sha256",
    "candidate_cases_sha256", "candidate_retentions_sha256",
)
SUMMARY_LIMIT = 1024 * 1024


class GitHubError(Exception):
    """The PR check could not be prepared or published."""


@dataclass(frozen=True)
class Pull:
    number: int
    base: str
    head: str
    same_repo: bool
    base_branch: str
    is_open: bool


class GitHubClient:
    def __init__(
        self, repository: str, token: str, *, status_token: str | None, status_context: str = STATUS_CONTEXT,
    ):
        if not valid_web_repo(repository) or not token.strip():
            raise GitHubError("invalid_github_configuration")
        if status_token is not None and (not status_token.strip() or status_token == token):
            raise GitHubError("invalid_status_publisher")
        self.repository = repository
        self.status_context = status_context
        self.api = f"https://api.github.com/repos/{repository}"
        self.headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        self.status_headers = {**self.headers, "Authorization": f"Bearer {status_token}"} if status_token else None

    def get_pull(self, number: int) -> Pull:
        try:
            response = request_json(f"{self.api}/pulls/{number}", headers=self.headers)
        except JsonHttpError as error:
            raise GitHubError(error.code) from error
        try:
            base = response["base"]
            head = response["head"]
            if response["number"] != number or not all(COMMIT_ID.fullmatch(ref["sha"]) for ref in (base, head)):
                raise ValueError
            base_repo = base["repo"]["full_name"].casefold()
            head_repo = (head.get("repo") or {}).get("full_name", "").casefold()
            same_repo = base_repo == head_repo == self.repository.casefold()
            return Pull(number, base["sha"], head["sha"], same_repo, base["ref"], response["state"] == "open")
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise GitHubError("invalid_pull_response") from error

    def post_status(self, commit: str, state: str, target_url: str) -> None:
        if self.status_headers is None:
            raise GitHubError("invalid_status_publisher")
        if not COMMIT_ID.fullmatch(commit) or (state != "pending" and state not in STATUS_STATES.values()):
            raise GitHubError("invalid_commit_status")
        try:
            request_json(f"{self.api}/statuses/{commit}", method="POST", headers=self.status_headers, body={
                "context": self.status_context,
                "state": state,
                "target_url": target_url,
                "description": "CorpusCI source and staged answer checks",
            })
        except JsonHttpError as error:
            raise GitHubError(error.code) from error


def _checks_pr(pull: Pull) -> bool:
    return pull.same_repo and pull.base_branch == "main" and pull.is_open


def _github_run_url(url: str) -> bool:
    try:
        fields = urlsplit(url)
        return fields.scheme == "https" and fields.netloc == "github.com" and "/actions/runs/" in fields.path
    except ValueError:
        return False


def _sha256(value: object) -> bool:
    return isinstance(value, str) and SHA256.fullmatch(value) is not None


def publish_if_current(
    client: GitHubClient, checked: Pull, report: Mapping[str, object], run_url: str,
) -> bool:
    version = report.get("schema_version")
    if type(version) is not int or version != 1 or not _checks_pr(checked) or not _github_run_url(run_url):
        return False
    verdict = report.get("status")
    if not isinstance(verdict, str) or verdict not in STATUS_STATES or not isinstance(report.get("cases"), list):
        return False
    if report.get("base_commit") != checked.base or report.get("candidate_commit") != checked.head:
        return False
    if verdict != "INCOMPLETE" and not all(_sha256(report.get(field)) for field in REPORT_DIGESTS):
        return False
    if client.get_pull(checked.number) != checked:
        return False
    client.post_status(checked.head, STATUS_STATES[verdict], run_url)
    return True


def _git(repo: Path, *args: str, env: dict[str, str] | None = None) -> str:
    try:
        result = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                                env=env, check=True, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as error:
        raise GitHubError(f"git_{args[0]}_failed") from error
    return result.stdout.strip()


def _fetch(repo: Path, repository: str, checked: Pull, token: str) -> None:
    _git(repo, "init", "--bare", "--quiet")
    basic = b64encode(f"x-access-token:{token}".encode()).decode("ascii")
    env = dict(os.environ, GIT_CONFIG_COUNT="2", GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",
               GIT_CONFIG_VALUE_0=f"Authorization: Basic {basic}",
               GIT_CONFIG_KEY_1="http.followRedirects", GIT_CONFIG_VALUE_1="false")
    env.pop("CORPUSCI_GITHUB_STATUS_TOKEN", None)
    _git(repo, "fetch", "--quiet", "--no-tags", "--no-recurse-submodules",
         f"https://github.com/{repository}.git",
         f"{checked.base}:refs/corpusci/base", f"refs/pull/{checked.number}/head:refs/corpusci/head", env=env)
    fetched = tuple(_git(repo, "rev-parse", f"refs/corpusci/{ref}") for ref in ("base", "head"))
    if fetched != (checked.base, checked.head):
        raise GitHubError("pull_changed_rerun_required")
    _git(repo, "merge-base", "--is-ancestor", checked.base, checked.head)


def _check_and_publish(
    client: GitHubClient, checked: Pull, run_url: str, token: str, summary: Path, *,
    docs_dir: str, start_staging: Callable[[Path, Pull], AbstractContextManager[str]] | None,
    publish_status: bool,
) -> int:
    with TemporaryDirectory(prefix="corpusci-pr-") as temporary:
        repo = Path(temporary) / "git"
        repo.mkdir()
        _fetch(repo, client.repository, checked, token)
        output = Path(temporary) / "report"
        try:
            with (start_staging(repo, checked) if start_staging else nullcontext()) as app_url:
                result = corpusci_main([
                    "check", "--repo", str(repo), "--base", checked.base, "--head", checked.head,
                    "--out", str(output), "--web-repo", client.repository, "--docs-dir", docs_dir,
                ], app_url=app_url)
        except (RuntimeError, ValueError) as error:
            raise GitHubError("cannot_start_or_run_pilot_check") from error
        try:
            report = load_json((output / "report.json").read_text(encoding="utf-8"))
            text = (output / "report.md").read_text(encoding="utf-8")
        except (OSError, ValueError) as error:
            raise GitHubError("missing_or_invalid_check_report") from error

    if not isinstance(report, dict) or EXIT_CODES.get(str(report.get("status"))) != result:
        raise GitHubError("inconsistent_check_report")
    if len(text.encode("utf-8")) + 1 > SUMMARY_LIMIT:
        text = ("# CorpusCI — INCOMPLETE\n\nThe report exceeded GitHub's job summary limit. "
                "Run the CLI locally for the full evidence.\n\n"
                f"- Base commit: {checked.base}\n- Candidate commit: {checked.head}\n")
        report = {**report, "status": "INCOMPLETE", "error": "summary_too_large"}
        result = EXIT_CODES["INCOMPLETE"]
    with summary.open("a", encoding="utf-8") as writer:
        writer.write(text + "\n")

    if publish_status and not publish_if_current(client, checked, report, run_url):
        raise GitHubError("status_not_published_current_head_requires_rerun")
    return result


def main(
    argv: Sequence[str] | None = None, *,
    docs_dir: str = "docs",
    start_staging: Callable[[Path, Pull], AbstractContextManager[str]] | None = None,
    status_context: str = STATUS_CONTEXT,
    publish_status: bool = True,
) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m corpusci.github")
    parser.add_argument("--repository", required=True)
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--run-url", required=True)
    args = parser.parse_args(argv)
    try:
        if args.pr <= 0 or not _github_run_url(args.run_url):
            raise GitHubError("invalid_workflow_arguments")
        token = os.environ.get("GITHUB_TOKEN", "")
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if not summary:
            raise GitHubError("missing_step_summary")
        client = GitHubClient(args.repository, token,
                              status_token=os.environ.get("CORPUSCI_GITHUB_STATUS_TOKEN", "") if publish_status else None,
                              status_context=status_context)
        checked = client.get_pull(args.pr)
        if not _checks_pr(checked) or checked.base != os.environ.get("GITHUB_SHA"):
            raise GitHubError("requires_open_same_repository_pr_at_workflow_base")
        if publish_status:
            client.post_status(checked.head, "pending", args.run_url)
        try:
            return _check_and_publish(client, checked, args.run_url, token, Path(summary),
                                      docs_dir=docs_dir, start_staging=start_staging, publish_status=publish_status)
        except (GitHubError, OSError):
            if publish_status and client.get_pull(checked.number) == checked:
                client.post_status(checked.head, "error", args.run_url)
            raise
    except (GitHubError, OSError) as error:
        print(error if isinstance(error, GitHubError) else "cannot_write_step_summary", file=sys.stderr)
        return EXIT_CODES["INCOMPLETE"]


if __name__ == "__main__":
    raise SystemExit(main())
