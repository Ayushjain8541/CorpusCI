from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import traceback
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from corpusci.__main__ import main
from corpusci.snapshot import SnapshotError
from corpusci.sources.s3 import S3Source


BUCKET = "private-fixture-bucket"
PREFIX = "releases/published-fixture/"
SECRET = "fixture-secret-from-provider"


class ObjectBody(io.BytesIO):
    def __init__(self, content):
        super().__init__(content if isinstance(content, bytes) else b"")
        self.failure = content if isinstance(content, Exception) else None

    def read(self, size=-1):
        if self.failure is not None:
            raise self.failure
        return super().read(size)


class S3Client:
    def __init__(self, pages, objects):
        self.pages = pages
        self.objects = objects
        self.bodies = []

    def get_paginator(self, operation):
        if operation != "list_objects_v2":
            raise AssertionError(operation)
        return self

    def paginate(self, *, Bucket, Prefix):
        if (Bucket, Prefix) != (BUCKET, PREFIX):
            raise AssertionError((Bucket, Prefix))
        for page in self.pages:
            if isinstance(page, Exception):
                raise page
            if not page:
                yield {}
                continue
            yield {"Contents": [{"Key": PREFIX + key, "ETag": etag} for key, etag in page]}

    def get_object(self, *, Bucket, Key, IfMatch):
        if Bucket != BUCKET:
            raise AssertionError(Bucket)
        if any(not body.closed for body in self.bodies):
            raise RuntimeError("Previous body is still open")
        if Key not in self.objects:
            raise OSError(f"NoSuchKey: {Key}, {SECRET}")
        etag, content = self.objects[Key]
        if IfMatch is None or IfMatch != etag:
            raise OSError(f"PreconditionFailed: {Key}, {etag}, {SECRET}")
        body = ObjectBody(content)
        self.bodies.append(body)
        return {"ETag": etag, "Body": body}


def sdk_patch(client):
    def create_client(service):
        if service != "s3":
            raise AssertionError(service)
        if isinstance(client, Exception):
            raise client
        return client

    return patch.dict(sys.modules, {"boto3": SimpleNamespace(client=create_client)})


class S3SourceTests(unittest.TestCase):
    def assert_safe_failure(self, operation, message):
        try:
            operation()
        except SnapshotError as error:
            self.assertRegex(str(error), message)
            display = "".join(traceback.format_exception(error))
            for private in (BUCKET, PREFIX, SECRET, '"opaque-a-9"'):
                self.assertNotIn(private, display)
        else:
            self.fail("The adapter returned a capture after an error")

    def test_reads_all_pages_and_normalizes_release_prefix(self):
        pages = [
            [("z.md", '"opaque-z-17"'), ("history.TXT", '"ignored"')],
            [],
            [("nested//guide.txt", '"opaque-a-9"'), ("image.png", '"ignored"')],
        ]
        objects = {
            PREFIX + "nested//guide.txt": ('"opaque-a-9"', b"\xef\xbb\xbfCaf\xc3\xa9\r\n"),
            PREFIX + "z.md": ('"opaque-z-17"', b"Last page? No trailing newline"),
        }
        for listing in (pages, [list(reversed(page)) for page in reversed(pages)]):
            with self.subTest(listing=listing):
                client = S3Client(listing, objects)
                with TemporaryDirectory() as temp, sdk_patch(client), redirect_stdout(io.StringIO()) as stdout:
                    output = Path(temp) / "release.json"
                    result = main(["capture", "s3", "--bucket", BUCKET, "--prefix", PREFIX,
                                   "--corpus", "support", "--out", str(output)])
                    self.assertEqual(result, 0)
                    payload = json.loads(output.read_text(encoding="utf-8"))
                self.assertEqual(stdout.getvalue().strip(), payload["source_sha256"])
                self.assertEqual(payload["documents"], {
                    "nested//guide.txt": "\ufeffCafé\r\n",
                    "z.md": "Last page? No trailing newline",
                })
                self.assertEqual(len(client.bodies), 2)
                self.assertTrue(all(body.closed for body in client.bodies))

    def test_listing_or_body_failure_does_not_publish_partial_capture(self):
        failure = OSError(f"Cannot use {BUCKET}/{PREFIX}: {SECRET}")
        first_page = [("a.md", '"opaque-a-9"')]
        for later_page in (failure, [("b.md", '"opaque-b-2"')]):
            with self.subTest(later_page=type(later_page).__name__):
                client = S3Client([first_page, later_page], {
                    PREFIX + "a.md": ('"opaque-a-9"', b"First document"),
                    PREFIX + "b.md": ('"opaque-b-2"', failure),
                })
                with TemporaryDirectory() as temp, sdk_patch(client), redirect_stderr(io.StringIO()) as stderr:
                    output = Path(temp) / "release.json"
                    result = main(["capture", "s3", "--bucket", BUCKET, "--prefix", PREFIX,
                                   "--corpus", "support", "--out", str(output)])
                    self.assertEqual(result, 3)
                    self.assertFalse(output.exists())
                self.assertIn("S3", stderr.getvalue())
                self.assertNotIn(SECRET, stderr.getvalue())
                self.assertEqual(len(client.bodies), 1 if later_page is failure else 2)
                self.assertTrue(all(body.closed for body in client.bodies))

    def test_get_fails_when_listed_etag_no_longer_matches(self):
        for current in (('"opaque-replacement"', b"New document"), None):
            with self.subTest(current=current):
                objects = {} if current is None else {PREFIX + "a.md": current}
                client = S3Client([[("a.md", '"opaque-a-9"')]], objects)
                with sdk_patch(client):
                    self.assert_safe_failure(S3Source(BUCKET, PREFIX).read_documents, "S3")

    def test_invalid_utf8_aborts_capture_and_closes_body(self):
        client = S3Client([[("a.md", '"opaque-a-9"')]], {
            PREFIX + "a.md": ('"opaque-a-9"', b"not UTF-8: \xff"),
        })
        with sdk_patch(client):
            self.assert_safe_failure(S3Source(BUCKET, PREFIX).read_documents, "UTF-8")
        self.assertTrue(client.bodies[0].closed)

    def test_invalid_prefix_is_rejected_without_opening_s3(self):
        for prefix in ("", PREFIX.rstrip("/")):
            with self.subTest(prefix=prefix), sdk_patch(OSError(SECRET)):
                self.assert_safe_failure(lambda: S3Source(BUCKET, prefix).read_documents(), "prefix")

    def test_duplicate_logical_ids_are_rejected(self):
        entry = ("a.md", '"opaque-a-9"')
        client = S3Client([[entry], [entry]], {PREFIX + "a.md": ('"opaque-a-9"', b"Document")})
        with sdk_patch(client):
            self.assert_safe_failure(S3Source(BUCKET, PREFIX).read_documents, "duplicate")

    def test_client_initialization_failure_is_sanitized(self):
        with sdk_patch(OSError(f"Cannot load credentials: {SECRET}")):
            self.assert_safe_failure(lambda: S3Source(BUCKET, PREFIX).read_documents(), "S3")

    def test_missing_sdk_is_reported_when_s3_is_read(self):
        with patch.dict(sys.modules, {"boto3": None}):
            source = S3Source(BUCKET, PREFIX)
            self.assert_safe_failure(source.read_documents, r"(?i)install.*boto3")
