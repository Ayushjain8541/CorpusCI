import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from corpusci.snapshot import SnapshotError, read_docs, read_snapshot, source_digest


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'CorpusCI Test')
        self.git('config', 'user.email', 'test@example.invalid')
        self.doc = self.repo / 'docs/refunds.md'
        self.doc.parent.mkdir()
        self.doc.write_text('Refunds within 30 days.\n', encoding='utf-8')
        self.cases = self.repo / 'corpusci/cases.jsonl'
        self.cases.parent.mkdir()
        self.case = {'id': 'refund', 'question': 'What is the refund period?', 'expected_answer': '30 days'}
        self.cases.write_text(json.dumps(self.case) + '\n', encoding='utf-8')
        self.base = self.commit()

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.repo), *args], text=True).strip()

    def commit(self):
        self.git('add', '-A')
        self.git('commit', '-qm', 'fixture')
        return self.git('rev-parse', 'HEAD')

    def test_snapshot_uses_git_bytes_even_with_local_edits(self):
        self.doc.write_text('Refunds within 14 days.\n')
        head = self.commit()
        self.doc.write_text('Uncommitted content.\n')
        before = read_snapshot(self.repo, self.base)
        after = read_snapshot(self.repo, head)
        self.assertIn('30 days', before.docs['docs/refunds.md'])
        self.assertIn('14 days', after.docs['docs/refunds.md'])
        self.assertNotEqual(before.source_sha256, after.source_sha256)
        self.assertEqual(after.retentions_sha256, hashlib.sha256(b'').hexdigest())

    def test_expectation_edit_does_not_move_source_revision(self):
        before = read_snapshot(self.repo, self.base)
        self.cases.write_text(json.dumps({**self.case, 'expected_answer': '14 days'}) + '\n')
        after = read_snapshot(self.repo, self.commit())
        self.assertEqual(before.source_sha256, after.source_sha256)
        self.assertNotEqual(before.cases_sha256, after.cases_sha256)

    def test_rejects_symlink(self):
        self.doc.unlink()
        self.doc.symlink_to('/not/a/corpus/path')
        with self.assertRaisesRegex(SnapshotError, 'regular Git blob'):
            read_snapshot(self.repo, self.commit())

    def test_rejects_duplicate_case_id(self):
        self.cases.write_text((json.dumps(self.case) + '\n') * 2)
        with self.assertRaisesRegex(SnapshotError, r'cases.jsonl:2: duplicate case id'):
            read_snapshot(self.repo, self.commit())

    def test_source_id_works_without_an_eval_file(self):
        self.cases.unlink()
        docs = read_docs(self.repo, self.commit())
        blob_digest = hashlib.sha256(b'Refunds within 30 days.\n').hexdigest()
        expected = hashlib.sha256(f'{{"docs/refunds.md":"{blob_digest}"}}'.encode()).hexdigest()
        self.assertEqual(source_digest(docs), expected)

    def test_rejects_non_commit_and_noncanonical_inputs(self):
        with self.assertRaises(SnapshotError):
            read_snapshot(self.repo, 'HEAD')
        with self.assertRaises(SnapshotError):
            read_snapshot(self.repo, self.base, docs_dir='x/../docs')
        with self.assertRaises(SnapshotError):
            read_docs(self.repo, self.git('rev-parse', 'HEAD^{tree}'))

    def test_rejects_directory_at_optional_review_file_path(self):
        reviews = self.cases.parent / "reviews.jsonl"
        reviews.mkdir()
        (reviews / "note").write_text("This is not a retention file.")
        with self.assertRaisesRegex(SnapshotError, r"reviews.jsonl.*regular Git blob"):
            read_snapshot(self.repo, self.commit())
