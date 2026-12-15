from contextlib import redirect_stderr
from dataclasses import replace
from io import StringIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from corpusci.github import GitHubClient, GitHubError, Pull, main, publish_if_current


class FakeGitHub:
    repository = "example/pilot"

    def __init__(self, pull):
        self.pull = pull
        self.posts = []

    def get_pull(self, number):
        if number != self.pull.number:
            raise AssertionError("looked up the wrong PR")
        return self.pull

    def post_status(self, commit, state, target_url):
        self.posts.append((commit, state, target_url))


class PublicationTests(unittest.TestCase):
    checked = Pull(17, "a" * 40, "b" * 40, True, "main", True)
    run_url = "https://github.com/example/pilot/actions/runs/5"

    def report(self, status):
        return {
            "schema_version": 1,
            "base_commit": self.checked.base,
            "candidate_commit": self.checked.head,
            "base_source_sha256": "1" * 64,
            "candidate_source_sha256": "2" * 64,
            "base_cases_sha256": "3" * 64,
            "candidate_cases_sha256": "4" * 64,
            "candidate_retentions_sha256": "5" * 64,
            "status": status,
            "cases": [],
        }

    def test_moving_refs_do_not_receive_success_from_an_old_report(self):
        moved_head = FakeGitHub(replace(self.checked, head="c" * 40))
        moved_base = FakeGitHub(replace(self.checked, base="d" * 40))
        report = self.report("PASS")
        self.assertFalse(publish_if_current(moved_head, self.checked, report, self.run_url))
        self.assertFalse(publish_if_current(moved_base, self.checked, report, self.run_url))
        self.assertEqual(moved_head.posts + moved_base.posts, [])

    def test_status_is_bound_to_checked_head_and_result(self):
        current = FakeGitHub(self.checked)
        for verdict in ("PASS", "FAIL", "REVIEW_REQUIRED", "INCOMPLETE"):
            self.assertTrue(publish_if_current(current, self.checked, self.report(verdict), self.run_url))
        self.assertEqual([post[1] for post in current.posts], ["success", "failure", "failure", "error"])
        self.assertEqual({post[0] for post in current.posts}, {self.checked.head})
        self.assertEqual({post[2] for post in current.posts}, {self.run_url})

    def test_refuses_missing_or_inconsistent_report_input(self):
        current = FakeGitHub(self.checked)
        incomplete_metadata = self.report("PASS")
        del incomplete_metadata["candidate_source_sha256"]
        for report in (incomplete_metadata, self.report("UNKNOWN"),
                       {**self.report("PASS"), "base_commit": "c" * 40},
                       {**self.report("PASS"), "schema_version": 2}):
            self.assertFalse(publish_if_current(current, self.checked, report, self.run_url))
        self.assertEqual(current.posts, [])

    def test_closed_and_forked_prs_do_not_receive_status(self):
        for pull in (replace(self.checked, same_repo=False), replace(self.checked, is_open=False)):
            client = FakeGitHub(pull)
            self.assertFalse(publish_if_current(client, pull, self.report("PASS"), self.run_url))
            self.assertEqual(client.posts, [])

    def test_input_error_can_publish_error_on_matching_commits(self):
        current = FakeGitHub(self.checked)
        report = {"schema_version": 1, "base_commit": self.checked.base,
                  "candidate_commit": self.checked.head, "status": "INCOMPLETE",
                  "error": "Missing evaluation file", "cases": []}
        self.assertTrue(publish_if_current(current, self.checked, report, self.run_url))
        self.assertEqual(current.posts, [(self.checked.head, "error", self.run_url)])

    def test_preparation_failure_replaces_same_head_status(self):
        current = FakeGitHub(self.checked)
        with tempfile.TemporaryDirectory() as directory:
            summary = str(Path(directory) / "summary")
            with (
                patch.dict(os.environ, {"GITHUB_TOKEN": "reader", "CORPUSCI_GITHUB_STATUS_TOKEN": "publisher",
                                        "GITHUB_SHA": self.checked.base, "GITHUB_STEP_SUMMARY": summary}),
                patch("corpusci.github.GitHubClient", return_value=current),
                patch("corpusci.github._fetch", side_effect=GitHubError("git_fetch_failed")),
                redirect_stderr(StringIO()) as stderr,
            ):
                outcome = main(["--repository", "example/pilot", "--pr", str(self.checked.number),
                                "--run-url", self.run_url])
        self.assertEqual(outcome, 3)
        self.assertIn("git_fetch_failed", stderr.getvalue())
        self.assertEqual(current.posts, [(self.checked.head, "pending", self.run_url),
                                         (self.checked.head, "error", self.run_url)])



class GitHubClientTests(unittest.TestCase):
    def test_posts_the_required_context_to_the_commit_status_endpoint(self):
        client = GitHubClient("example/pilot", "test-only", status_token="publisher")
        with patch("corpusci.github.request_json", return_value={"state": "success"}) as request:
            client.post_status("b" * 40, "success", "https://github.com/example/pilot/actions/runs/5")
        args, kwargs = request.call_args
        self.assertEqual(args, ("https://api.github.com/repos/example/pilot/statuses/" + "b" * 40,))
        self.assertEqual(kwargs["method"], "POST")
        self.assertEqual(kwargs["body"]["context"], "corpusci/mvp")
        self.assertEqual(kwargs["body"]["state"], "success")

    def test_fork_is_identified_from_pull_metadata(self):
        client = GitHubClient("example/pilot", "test-only", status_token="publisher")
        reply = {"number": 17, "state": "open",
                 "base": {"repo": {"full_name": "example/pilot"}, "sha": "a" * 40, "ref": "main"},
                 "head": {"repo": {"full_name": "someone/pilot"}, "sha": "b" * 40}}
        with patch("corpusci.github.request_json", return_value=reply):
            self.assertFalse(client.get_pull(17).same_repo)
        reply["head"]["sha"] = "--invalid"
        with patch("corpusci.github.request_json", return_value=reply):
            with self.assertRaisesRegex(GitHubError, "invalid_pull_response"):
                client.get_pull(17)

    def test_read_token_is_never_used_to_publish_the_status(self):
        client = GitHubClient("example/pilot", "reader", status_token="publisher")
        reply = {"number": 17, "state": "open",
                 "base": {"repo": {"full_name": "example/pilot"}, "sha": "a" * 40, "ref": "main"},
                 "head": {"repo": {"full_name": "example/pilot"}, "sha": "b" * 40}}
        with patch("corpusci.github.request_json", return_value=reply) as request:
            pull = client.get_pull(17)
            client.post_status(pull.head, "pending", "https://github.com/example/pilot/actions/runs/5")
        tokens = [call.kwargs["headers"]["Authorization"] for call in request.call_args_list]
        self.assertEqual(tokens, ["Bearer reader", "Bearer publisher"])

    def test_requires_a_distinct_publisher_credential(self):
        for publisher in ("", "reader"):
            with self.subTest(publisher=publisher):
                with self.assertRaisesRegex(GitHubError, "invalid_status_publisher"):
                    GitHubClient("example/pilot", "reader", status_token=publisher)

    def test_report_only_client_cannot_publish_with_its_reader(self):
        client = GitHubClient("example/pilot", "reader", status_token=None)
        with patch("corpusci.github.request_json") as request:
            with self.assertRaisesRegex(GitHubError, "invalid_status_publisher"):
                client.post_status("a" * 40, "success", "https://github.com/example/pilot/actions/runs/5")
        request.assert_not_called()
