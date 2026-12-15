import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from corpusci.capture import capture_source, read_capture
from corpusci.snapshot import SnapshotError, source_digest


class FixtureSource:
    name = "git"

    def __init__(self, documents):
        self.documents = documents

    def read_documents(self):
        return self.documents


class CaptureTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.output = Path(temp.name) / "capture.json"

    def test_exact_digest_independent_of_order(self):
        documents = {"docs/É.md": "Café\r\n", " docs/e\u0301.md ": "second\n"}
        expected_digest = source_digest(documents)
        for name, ordered in (
            ("first", documents),
            ("second", dict(reversed(documents.items()))),
        ):
            with self.subTest(order=name):
                path = self.output.with_name(f"{name}.json")
                saved = capture_source(FixtureSource(ordered), corpus="help-center", output=path)
                capture = read_capture(path)
                self.assertEqual(saved.source_sha256, expected_digest)
                self.assertEqual(capture.source_sha256, expected_digest)
                self.assertEqual(capture.documents, documents)
                self.assertEqual(capture.corpus, "help-center")
                self.assertEqual(capture.adapter, "git")
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
                self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {
                    "schema_version": 1,
                    "corpus": "help-center",
                    "adapter": "git",
                    "source_sha256": expected_digest,
                    "documents": documents,
                })

    def test_rejects_edited_or_ambiguous_artifact(self):
        documents = {"docs/a.md": "original"}
        artifact = {
            "schema_version": 1,
            "corpus": "help-center",
            "adapter": "git",
            "source_sha256": source_digest(documents),
            "documents": documents,
        }

        def modified(**fields):
            return json.dumps({**artifact, **fields}).encode("utf-8")

        cases = {
            "edited text": modified(documents={"docs/a.md": "edited"}),
            "duplicate field": b'{"schema_version": 1, ' + modified()[1:],
            "duplicate ID": modified().replace(b'"docs/a.md": "original"',
                                                b'"docs/a.md": "other", "docs/a.md": "original"'),
            "unknown field": modified(extra="unexpected"),
            "missing field": json.dumps({key: val for key, val in artifact.items() if key != "corpus"}).encode(),
            "unsupported version": modified(schema_version=2),
            "boolean version": modified(schema_version=True),
            "float version": modified(schema_version=1.0),
            "invalid corpus": modified(corpus="help\n"),
            "invalid adapter": modified(adapter="filesystem"),
            "non-text value": modified(documents={"docs/a.md": 42}),
            "unpaired surrogate": modified(documents={"docs/a.md": "\ud800"}),
            "invalid UTF-8": modified(
                source_sha256=source_digest({"docs/a.md": "\ufffd"}),
            ).replace(b"original", b"\xff"),
        }
        for invalid_id in ("", "line\nbreak", "line\u2028break", "controls\x00\x7f\x85"):
            invalid_documents = {invalid_id: "text"}
            cases[f"invalid ID {invalid_id!r}"] = modified(
                documents=invalid_documents, source_sha256=source_digest(invalid_documents),
            )
        for name, payload in cases.items():
            with self.subTest(case=name):
                self.output.write_bytes(payload)
                with self.assertRaises(SnapshotError):
                    read_capture(self.output)

    def test_preserves_existing_artifact(self):
        capture_source(FixtureSource({"doc": "first"}), corpus="help-center", output=self.output)
        original = self.output.read_bytes()
        with self.assertRaises(SnapshotError):
            capture_source(FixtureSource({"doc": "second"}), corpus="help-center", output=self.output)
        self.assertEqual(self.output.read_bytes(), original)
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_temp_unlink_failure_does_not_undo_publication(self):
        documents = {"doc": "first"}
        with patch("corpusci.capture.os.unlink", side_effect=PermissionError):
            capture_source(FixtureSource(documents), corpus="help-center", output=self.output)
        self.assertEqual(read_capture(self.output).documents, documents)
        for path in self.output.parent.iterdir():
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_temp_unlink_failure_does_not_mask_occupied_output(self):
        capture_source(FixtureSource({"doc": "first"}), corpus="help-center", output=self.output)
        original = self.output.read_bytes()
        with patch("corpusci.capture.os.unlink", side_effect=PermissionError):
            with self.assertRaisesRegex(SnapshotError, "output already exists"):
                capture_source(FixtureSource({"doc": "second"}), corpus="help-center", output=self.output)
        self.assertEqual(self.output.read_bytes(), original)

    def test_empty_requires_explicit_capture_opt_in(self):
        source = FixtureSource({})
        with self.assertRaises(SnapshotError):
            capture_source(source, corpus="help-center", output=self.output)
        self.assertFalse(self.output.exists())
        capture_source(source, corpus="help-center", output=self.output, allow_empty=True)
        self.assertEqual(read_capture(self.output).documents, {})

    def test_source_failure_creates_no_artifact(self):
        class BrokenSource:
            name = "postgresql"

            def read_documents(self):
                raise RuntimeError("password=private")

        with self.assertRaises(SnapshotError) as context:
            capture_source(BrokenSource(), corpus="help-center", output=self.output)
        self.assertNotIn("password=private", str(context.exception))
        self.assertEqual(list(self.output.parent.iterdir()), [])

    def test_source_snapshot_error_preserves_safe_diagnostic(self):
        class MissingSDK:
            name = "s3"

            def read_documents(self):
                raise SnapshotError("Install boto3 to capture from S3.")

        with self.assertRaisesRegex(SnapshotError, "Install boto3"):
            capture_source(MissingSDK(), corpus="help-center", output=self.output)
        self.assertEqual(list(self.output.parent.iterdir()), [])

    def test_invalid_inputs_are_not_published(self):
        for corpus, documents in (
            ("invalid/corpus", {"doc": "text"}),
            ("help-center", {"doc\n": "text"}),
            ("help-center", {"doc": b"bytes"}),
            ("help-center", {"doc": "\ud800"}),
        ):
            with self.subTest(corpus=corpus, documents=documents):
                with self.assertRaises(SnapshotError):
                    capture_source(FixtureSource(documents), corpus=corpus, output=self.output)
                self.assertEqual(list(self.output.parent.iterdir()), [])
