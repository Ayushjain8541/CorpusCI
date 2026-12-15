from contextlib import redirect_stdout
from hashlib import sha256
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import os
from pathlib import Path
from socketserver import TCPServer
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from corpusci.__main__ import main
from corpusci.snapshot import source_digest


ROOT = Path(__file__).resolve().parents[1]


class LoopbackServer(ThreadingHTTPServer):
    def server_bind(self):
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address


class CliTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.repo = Path(work.name)
        self.git("init", "-q")
        self.git("config", "user.name", "CorpusCI Test")
        self.git("config", "user.email", "test@example.invalid")
        self.doc = self.repo / "docs/refunds.md"
        self.doc.parent.mkdir()
        self.case_file = self.repo / "corpusci/cases.jsonl"
        self.case_file.parent.mkdir()
        self.doc.write_text("# Refunds\nReturns qualify for 30 days.\n")
        self.write_case("30 days")
        self.base = self.commit()
        self.doc.write_text("# Refunds\nReturns qualify for 14 days.\n")
        self.head = self.commit()
        self.write_case("14 days")
        self.revised_head = self.commit()

        self.app_calls = []
        self.judge_calls = []
        self.app_answer = "30 days"
        self.index_digest = None
        self.judge_fault = None
        owner = self

        class Service(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == "/app":
                    owner.app_calls.append(payload)
                    reply = {"answer": owner.app_answer, "indexed_source_sha256": owner.index_digest}
                elif self.path == "/v1/chat/completions":
                    data = json.loads(payload["messages"][-1]["content"])
                    owner.judge_calls.append(data)
                    expected = data["expected_answer"]
                    if "evidence" in data:
                        supported = any(expected in evidence["text"] for evidence in data["evidence"])
                        verdict = {"status": "SUPPORTED" if supported else "POTENTIALLY_OUTDATED",
                                   "sources": [1]}
                    else:
                        verdict = {"status": "MATCH" if data["actual_answer"] == expected else "MISMATCH"}
                    if owner.judge_fault == "redirect":
                        self.send_response(307)
                        self.send_header("Location", "/app")
                        self.end_headers()
                        return
                    reply = {"choices": [{"message": {"content": json.dumps(verdict)},
                                         "finish_reason": owner.judge_fault or "stop"}]}
                else:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(reply).encode())

        self.server = LoopbackServer(("127.0.0.1", 0), Service)
        self.addCleanup(self.server.server_close)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(self.server.shutdown)
        address = f"http://127.0.0.1:{self.server.server_port}"
        self.env = dict(os.environ, CORPUSCI_JUDGE_URL=address + "/v1", CORPUSCI_JUDGE_MODEL="fake",
                        CORPUSCI_JUDGE_TOKEN="test-only", CORPUSCI_APP_URL=address + "/app",
                        CORPUSCI_APP_TOKEN="test-only", NO_PROXY="127.0.0.1")

    def write_case(self, answer):
        self.case_file.write_text(json.dumps({"id": "refund", "question": "How long is the refund period?",
                                              "expected_answer": answer}) + "\n")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True).strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def cli(self, *args, env=None):
        return subprocess.run([sys.executable, "-S", "-m", "corpusci", *args], cwd=ROOT,
                              env=self.env if env is None else env, text=True, capture_output=True, timeout=15)

    def check(self, head, name):
        out = self.repo / name
        result = self.cli("check", "--repo", str(self.repo), "--base", self.base, "--head", head,
                          "--out", str(out), "--web-repo", "example/pilot")
        return result, out

    def report(self, out):
        return json.loads((out / "report.json").read_text())

    def test_refund_pr_reaches_review_then_fail_then_pass(self):
        source_id = self.cli("source-id", "--repo", str(self.repo), "--commit", self.head)
        self.assertEqual(source_id.returncode, 0, source_id.stderr)
        self.index_digest = source_id.stdout.strip()
        unresolved, unresolved_out = self.check(self.head, "review")
        incorrect, _ = self.check(self.revised_head, "old-answer")
        self.app_answer = "14 days"
        ok, out = self.check(self.revised_head, "new-answer")

        self.assertEqual([unresolved.returncode, incorrect.returncode, ok.returncode], [2, 1, 0])
        self.assertEqual(len(self.app_calls), 2)
        self.assertEqual(self.app_calls[0]["source_sha256"], self.index_digest)
        report = self.report(out)
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["base_commit"], self.base)
        self.assertEqual(report["candidate_commit"], self.revised_head)
        self.assertEqual(report["candidate_source_sha256"], self.index_digest)
        self.assertEqual(report["cases"][0]["app_status"], "MATCH")
        self.assertEqual(self.report(unresolved_out)["cases"][0]["source"]["verdict"], "POTENTIALLY_OUTDATED")
        markdown = (out / "report.md").read_text()
        self.assertIn(f"/blob/{self.revised_head}/docs/refunds.md#L", markdown)

    def test_source_id_and_incomplete_input(self):
        self.case_file.unlink()
        no_eval = self.commit()
        source_id = self.cli("source-id", "--repo", str(self.repo), "--commit", no_eval)
        self.assertEqual(source_id.returncode, 0, source_id.stderr)
        self.assertRegex(source_id.stdout.strip(), r"^[0-9a-f]{64}$")
        self.assertEqual(len(source_id.stdout.splitlines()), 1)
        broken, out = self.check(no_eval, "broken")
        self.assertEqual(broken.returncode, 3, broken.stderr)
        self.assertEqual(self.report(out)["status"], "INCOMPLETE")

    def test_judge_redirect_and_truncation_cannot_pass_or_call_app(self):
        for fault, error in (("redirect", "http_307"), ("length", "truncated_judge_response")):
            with self.subTest(fault=fault):
                self.judge_fault = fault
                result, out = self.check(self.revised_head, fault)
                self.assertEqual(result.returncode, 3, result.stderr)
                self.assertEqual(self.report(out)["cases"][0]["source"]["error"], error)
        self.assertEqual(self.app_calls, [])

    def capture_fixture(self, name, documents, *, corpus="support", adapter="s3"):
        path = self.repo / name
        payload = {"schema_version": 1, "corpus": corpus, "adapter": adapter,
                   "source_sha256": source_digest(documents), "documents": documents}
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def snapshot_args(self, base, head, name, *, base_cases=None, head_cases=None):
        return ("check", "--base-snapshot", str(base), "--head-snapshot", str(head),
                "--base-cases", str(base_cases or self.case_file), "--head-cases", str(head_cases or self.case_file),
                "--out", str(self.repo / name))

    def test_git_capture_matches_git_source_id(self):
        captured = self.repo / "release.json"
        result = self.cli("capture", "git", "--repo", str(self.repo), "--commit", self.head,
                          "--corpus", "support", "--out", str(captured))
        self.assertEqual(result.returncode, 0, result.stderr)
        pins = ("source-id", "--repo", str(self.repo), "--commit", self.head)
        live_id = self.cli(*pins)
        saved_id = self.cli("source-id", "--snapshot", str(captured), env=dict(self.env, PATH=""))
        self.assertEqual((live_id.returncode, saved_id.returncode), (0, 0))
        self.assertEqual(saved_id.stdout, live_id.stdout)
        self.assertEqual(json.loads(captured.read_text())["documents"],
                         {"docs/refunds.md": "# Refunds\nReturns qualify for 14 days.\n"})
        self.doc.write_text("Uncommitted replacement.")
        duplicate = self.cli("capture", "git", "--repo", str(self.repo), "--commit", self.base,
                             "--corpus", "support", "--out", str(captured))
        self.assertEqual(duplicate.returncode, 3, duplicate.stderr)
        self.assertEqual(self.cli("source-id", "--snapshot", str(captured)).stdout, live_id.stdout)

    def test_saved_captures_gate_a_release_without_reopening_source(self):
        (self.doc.parent / "new.md").write_text("New hours.")
        head = self.repo / "head.json"
        capture = self.cli("capture", "git", "--repo", str(self.repo), "--commit", self.commit(),
                           "--corpus", "support", "--out", str(head))
        self.assertEqual(capture.returncode, 0, capture.stderr)
        head_digest = capture.stdout.strip()
        self.doc.write_text("Refunds no longer accepted.")
        (self.repo / ".git").rename(self.repo / "unavailable-git")
        base = self.capture_fixture("base.json", {
            "docs/refunds.md": "Refunds within 30 days.", "docs/old.md": "Old hours.",
        }, adapter="postgresql")
        base_digest = json.loads(base.read_text())["source_sha256"]
        base_cases = self.repo / "base-cases.jsonl"
        self.write_case("30 days")
        base_cases.write_bytes(self.case_file.read_bytes())
        offline = dict(self.env, PATH="")
        args = self.snapshot_args(base, head, "review", base_cases=base_cases)
        review = self.cli(*args, env=offline)
        self.assertEqual(review.returncode, 2, review.stderr)
        self.assertEqual(self.app_calls, [])

        self.write_case("14 days")
        self.app_answer = "14 days"
        self.index_digest = base_digest
        stale = self.cli(*self.snapshot_args(base, head, "stale", base_cases=base_cases), env=offline)
        self.assertEqual(stale.returncode, 3, stale.stderr)
        self.assertEqual(self.report(self.repo / "stale")["cases"][0]["app_reason"], "index_digest_mismatch")
        self.assertEqual(len(self.judge_calls), 2)
        self.assertTrue(all("evidence" in call for call in self.judge_calls))

        self.index_digest = head_digest
        passed = self.cli(*self.snapshot_args(base, head, "passed", base_cases=base_cases), env=offline)
        self.assertEqual(passed.returncode, 0, passed.stderr)
        report = self.report(self.repo / "passed")
        self.assertEqual((report["schema_version"], report["corpus"], report["base_adapter"],
                          report["candidate_adapter"]), (2, "support", "postgresql", "git"))
        self.assertEqual(report["document_delta"],
                         {"added": ["docs/new.md"], "modified": ["docs/refunds.md"], "deleted": ["docs/old.md"]})
        self.assertNotIn("candidate_commit", report)
        self.assertEqual(report["base_source_sha256"], base_digest)
        self.assertEqual(report["candidate_source_sha256"], head_digest)
        self.assertEqual(report["cases"][0]["app_status"], "MATCH")
        markdown = (self.repo / "passed/report.md").read_text()
        self.assertIn("docs/refunds.md:1-2", markdown)
        self.assertNotIn("github.com", markdown)

    def test_intentionally_empty_head_keeps_deletion_visible(self):
        base = self.capture_fixture("base.json", {"refund.md": "Refunds within 14 days."})
        head = self.capture_fixture("empty.json", {})
        result = self.cli(*self.snapshot_args(base, head, "deleted"))
        self.assertEqual(result.returncode, 2, result.stderr)
        report = self.report(self.repo / "deleted")
        self.assertEqual(report["document_delta"]["deleted"], ["refund.md"])
        self.assertEqual(report["cases"][0]["impact"]["candidate_evidence"], [])
        self.assertEqual(self.app_calls, [])

    def test_invalid_capture_is_incomplete_without_services(self):
        base = self.capture_fixture("base.json", {"refund.md": "Old."}, adapter="postgresql")
        head = self.capture_fixture("head.json", {"refund.md": "New."})
        foreign = self.capture_fixture("foreign.json", {"refund.md": "Other."}, corpus="other")
        corrupt = self.capture_fixture("corrupt.json", {"refund.md": "Saved."})
        corrupt.write_text(corrupt.read_text().replace("Saved.", "Changed."))
        missing = self.repo / "missing.json"
        for name, before, after, inputs, flags, corpus, checked_pair in (
            ("tampered", corrupt, head, {}, (), None, (None, head)),
            ("missing-capture", base, missing, {}, (), None, (base, None)),
            ("wrong-corpus", base, foreign, {}, (), None, (base, foreign)),
            ("missing-cases", base, head, {"head_cases": missing}, (), "support", (base, head)),
            ("missing-reviews", base, head, {}, ("--head-reviews", str(missing)), "support", (base, head)),
        ):
            with self.subTest(name=name):
                result = self.cli(*self.snapshot_args(before, after, name, **inputs), *flags)
                self.assertEqual(result.returncode, 3, result.stderr)
                report = self.report(self.repo / name)
                self.assertEqual(report.keys(), {
                    "schema_version", "status", "error", "cases", "corpus", "base_adapter",
                    "candidate_adapter", "base_source_sha256", "candidate_source_sha256",
                })
                self.assertEqual((report["schema_version"], report["status"], report["cases"], report["corpus"]),
                                 (2, "INCOMPLETE", [], corpus))
                for side, validated in zip(("base", "candidate"), checked_pair, strict=True):
                    metadata = json.loads(validated.read_text()) if validated else {}
                    self.assertEqual(report[f"{side}_adapter"], metadata.get("adapter"))
                    self.assertEqual(report[f"{side}_source_sha256"], metadata.get("source_sha256"))
        self.assertEqual(self.judge_calls + self.app_calls, [])

    def test_snapshot_usage_rejects_git_flags(self):
        base = self.capture_fixture("base.json", {"refund.md": "Old."})
        head = self.capture_fixture("head.json", {"refund.md": "New."})
        for flags in (("--web-repo", "example/pilot"), ("--docs-dir", "docs"), ("--repo", str(self.repo))):
            self.assertEqual(self.cli(*self.snapshot_args(base, head, "mixed"), *flags).returncode, 2)
        self.assertEqual(self.cli("source-id", "--snapshot", str(base), "--commit", self.base).returncode, 2)
        self.assertEqual(self.cli("source-id").returncode, 2)
        incomplete = self.repo / "incomplete"
        self.assertEqual(self.cli("check", "--base-snapshot", str(base), "--out", str(incomplete)).returncode, 2)
        self.assertFalse(incomplete.exists())
        self.assertFalse((self.repo / "mixed").exists())

    def test_postgresql_capture_without_dsn_fails_before_capture(self):
        output = self.repo / "capture.json"
        env = {key: value for key, value in self.env.items() if key != "CORPUSCI_POSTGRES_DSN"}
        result = self.cli("capture", "postgresql", "--query-file", str(self.repo / "query.sql"),
                          "--corpus", "support", "--out", str(output), env=env)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("CORPUSCI_POSTGRES_DSN", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertFalse(output.exists())

    def test_missing_backend_dependency_leaves_no_artifact(self):
        output = self.repo / "capture.json"
        query = self.repo / "capture.sql"
        query.write_text("SELECT 'refund'::text AS document_id, '14 days'::text AS content;")
        dsn = "postgresql://fixture:never-print-this@localhost/example"
        for adapter, flags, dependency in (
            ("postgresql", ("--query-file", str(query)), "psycopg"),
            ("s3", ("--bucket", "fixture-bucket", "--prefix", "release/"), "boto3"),
        ):
            with self.subTest(adapter=adapter):
                result = self.cli("capture", adapter, "--corpus", "support", "--out", str(output), *flags,
                                  env=dict(self.env, CORPUSCI_POSTGRES_DSN=dsn, PYTHONPATH=""))
                self.assertEqual(result.returncode, 3, result.stderr)
                self.assertIn(dependency, result.stderr)
                self.assertNotIn("never-print-this", result.stdout + result.stderr)
                self.assertFalse(output.exists())

    def test_invalid_cases_at_non_utf8_path_still_get_an_incomplete_report(self):
        base = self.capture_fixture("base.json", {"refund.md": "Old."})
        head = self.capture_fixture("head.json", {"refund.md": "New."})
        path = self.repo / "cases-\udcff.jsonl"
        read_bytes = Path.read_bytes

        def read_fixture(file):
            # Some filesystems cannot create a filename that decodes with surrogateescape.
            if file == path:
                return b"not JSON\n"
            return read_bytes(file)

        with patch.object(Path, "read_bytes", read_fixture), redirect_stdout(StringIO()) as stdout:
            outcome = main(self.snapshot_args(base, head, "bad-label", head_cases=path))

        self.assertEqual(outcome, 3)
        self.assertEqual(stdout.getvalue().strip(), "INCOMPLETE")
        out = self.repo / "bad-label"
        report = self.report(out)
        self.assertEqual((report["schema_version"], report["status"], report["cases"]), (2, "INCOMPLETE", []))
        self.assertEqual(report["base_source_sha256"], json.loads(base.read_text())["source_sha256"])
        self.assertEqual(report["candidate_source_sha256"], json.loads(head.read_text())["source_sha256"])
        self.assertIn("cases-", report["error"])
        self.assertIn("cases-", (out / "report.md").read_text())
        self.assertEqual(self.judge_calls + self.app_calls, [])

    def test_evidence_preserves_lone_cr_and_trims_the_crlf_delimiter(self):
        base = self.capture_fixture("base.json", {"refund.md": "Old."})
        self.app_answer = "14 days"
        for name, suffix, excerpt, displayed in (
            ("interior-cr", "\rRestriction removed.", "Refunds within 14 days.\rRestriction removed.",
             r"Refunds within 14 days.\rRestriction removed."),
            ("terminal-cr", "\r", "Refunds within 14 days.\r", r"Refunds within 14 days.\r"),
            ("crlf", "\r\n", "Refunds within 14 days.", "Refunds within 14 days."),
        ):
            with self.subTest(name=name):
                head = self.capture_fixture(f"{name}.json", {"refund.md": "Refunds within 14 days." + suffix})
                self.index_digest = json.loads(head.read_text())["source_sha256"]
                result = self.cli(*self.snapshot_args(base, head, name))
                self.assertEqual(result.returncode, 0, result.stderr)
                out = self.repo / name
                evidence = self.report(out)["cases"][0]["impact"]["candidate_evidence"][0]
                self.assertEqual((evidence["start_line"], evidence["end_line"], evidence["text"]), (1, 1, excerpt))
                self.assertIn(f"    {displayed}\n", (out / "report.md").read_text())

    def test_snapshot_retention_keeps_exact_eval_bytes_and_still_checks_staging(self):
        base = self.capture_fixture("base.json", {"refund.md": "Refunds within 30 days."})
        head = self.capture_fixture("head.json", {"refund.md": "Refunds within 14 days."})
        self.write_case("30 days")
        case_digest = sha256(self.case_file.read_bytes()).hexdigest()
        review = self.cli(*self.snapshot_args(base, head, "needs-retention"))
        self.assertEqual(review.returncode, 2, review.stderr)
        key = self.report(self.repo / "needs-retention")["cases"][0]["source"]["review_key"]
        reason = "Grandfathered orders retain the earlier window."
        record = {"id": "refund", "review_key": key, "reason": reason}
        content = (json.dumps(record) + " \r\n").encode("utf-8")
        reviews = self.repo / "approved.jsonl"
        reviews.write_bytes(content)
        self.index_digest = json.loads(head.read_text())["source_sha256"]
        result = self.cli(*self.snapshot_args(base, head, "retained"), "--head-reviews", str(reviews))
        self.assertEqual(result.returncode, 0, result.stderr)
        report = self.report(self.repo / "retained")
        self.assertEqual((report["base_cases_sha256"], report["candidate_cases_sha256"]), (case_digest, case_digest))
        self.assertEqual(report["candidate_retentions_sha256"], sha256(content).hexdigest())
        self.assertEqual(report["cases"][0]["retention_reason"], reason)
        self.assertEqual(report["cases"][0]["app_status"], "MATCH")
        self.assertEqual([call["source_sha256"] for call in self.app_calls], [self.index_digest])
