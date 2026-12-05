from dataclasses import replace
import unittest
from unittest.mock import patch

from corpusci.github import GitHubClient, GitHubError, Pull, publish_if_current


class FakeGitHub:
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
                       {**self.report("PASS"), "base_commit": "c" * 40}):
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


class GitHubClientTests(unittest.TestCase):
    def test_posts_the_required_context_to_the_commit_status_endpoint(self):
        client = GitHubClient("example/pilot", "test-only")
        with patch("corpusci.github.request_json", return_value={"state": "success"}) as request:
            client.post_status("b" * 40, "success", "https://github.com/example/pilot/actions/runs/5")
        args, kwargs = request.call_args
        self.assertEqual(args, ("https://api.github.com/repos/example/pilot/statuses/" + "b" * 40,))
        self.assertEqual(kwargs["method"], "POST")
        self.assertEqual(kwargs["body"]["context"], "corpusci/mvp")
        self.assertEqual(kwargs["body"]["state"], "success")

    def test_fork_is_identified_from_pull_metadata(self):
        client = GitHubClient("example/pilot", "test-only")
        reply = {"number": 17, "state": "open",
                 "base": {"repo": {"full_name": "example/pilot"}, "sha": "a" * 40, "ref": "main"},
                 "head": {"repo": {"full_name": "someone/pilot"}, "sha": "b" * 40}}
        with patch("corpusci.github.request_json", return_value=reply):
            self.assertFalse(client.get_pull(17).same_repo)
        reply["head"]["sha"] = "--invalid"
        with patch("corpusci.github.request_json", return_value=reply):
            with self.assertRaisesRegex(GitHubError, "invalid_pull_response"):
                client.get_pull(17)
