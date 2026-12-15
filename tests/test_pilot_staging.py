from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import unittest

from corpusci.http import request_json
from corpusci.snapshot import source_digest
from corpusci.sources.git import GitSource
from pilot.staging import staged_app


class PilotStagingTests(unittest.TestCase):
    def test_returns_actual_candidate_digest_for_both_answer_modes(self):
        with TemporaryDirectory() as temp:
            repo = Path(temp)
            subprocess.run(["git", "init", "-q", repo], check=True)
            def git(*args):
                return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()
            git("config", "user.name", "Pilot fixture")
            git("config", "user.email", "fixture@example.invalid")
            doc = repo / "knowledge" / "refunds.md"
            doc.parent.mkdir()
            commits = []
            for days in (30, 14):
                doc.write_text(f"# Refunds\n\nCustomers must request refunds within {days} days.\n", encoding="utf-8")
                git("add", "-A")
                git("commit", "-qm", f"Set refund window to {days} days")
                commits.append(git("rev-parse", "HEAD"))
            base, head = commits
            expected = source_digest(GitSource(repo, head, "knowledge").read_documents())
            old_digest = source_digest(GitSource(repo, base, "knowledge").read_documents())
            question = {"question": "How long do customers have to request refunds?", "source_sha256": old_digest}
            for mode, days in (("candidate", 14), ("stale-cache", 30)):
                with self.subTest(mode=mode), staged_app(repo, base, head, "knowledge", mode) as url:
                    answer = request_json(url, method="POST", body=question)
                    self.assertIn(f"{days} days", answer["answer"])
                    self.assertEqual(answer["indexed_source_sha256"], expected)
                    self.assertNotEqual(answer["indexed_source_sha256"], old_digest)
