from contextlib import redirect_stdout
import hashlib
from io import StringIO
import json
import logging
import os
from pathlib import Path
import sys
import tempfile
import traceback
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from corpusci.__main__ import main
from corpusci.snapshot import SnapshotError
from corpusci.sources.postgresql import PostgreSQLSource


DSN = 'postgresql://fixture:secret-password@localhost/fixture'
QUERY = '-- café\r\nSELECT document_id, content FROM docs;\r\n'
TEXT_COLUMNS = (('document_id', 25), ('content', 25))


class DriverError(Exception):
    pass


class Cursor:
    def __init__(self, connection, rows, columns, rejection):
        self.connection = connection
        self.rows = iter(rows)
        self.description = None
        self._description = (
            [SimpleNamespace(name=name, type_code=oid) for name, oid in columns]
            if columns is not None else None
        )
        self.rejection = rejection
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.closed = True

    def execute(self, query, params=None, *, prepare=None):
        assert self.connection.read_only is True, 'query must start in a read-only transaction'
        assert prepare is True and params is None, 'query must use single-statement execution'
        assert query == self.connection.query, 'execute the original SQL file text'
        if self.rejection is not None:
            raise self.rejection
        self.description = self._description

    def __iter__(self):
        return self.rows


class Connection:
    rollback_error = None

    def __init__(self, query, rows, columns, rejection):
        self.query = query
        self.read_only = None
        self.closed = False
        self.result = Cursor(self, rows, columns, rejection)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, *_):
        if exc_type is not None and self.rollback_error is not None:
            logging.getLogger('psycopg').warning('error on rollback: %s', self.rollback_error)
        self.close()

    def close(self):
        self.closed = True

    def cursor(self):
        return self.result


class PostgreSQLSourceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.query_file = Path(temp.name) / 'capture.sql'
        self.query_file.write_bytes(QUERY.encode('utf-8'))
        self.source = PostgreSQLSource(DSN, self.query_file)

    def fixture(self, rows=(), columns=TEXT_COLUMNS, *, query=QUERY, rejection=None):
        connection = Connection(query, rows, columns, rejection)

        def connect(dsn, *, connect_timeout):
            self.assertEqual(dsn, DSN)
            self.assertGreater(connect_timeout, 0)
            return connection

        return SimpleNamespace(connect=connect, Error=DriverError), connection

    def test_reads_named_columns_in_either_order(self):
        driver, _ = self.fixture([('text', 'doc')], TEXT_COLUMNS[::-1])
        with patch.dict(sys.modules, psycopg=driver):
            self.assertEqual(self.source.read_documents(), {'doc': 'text'})

    def test_returns_empty_map_for_empty_valid_result(self):
        driver, _ = self.fixture()
        with patch.dict(sys.modules, psycopg=driver):
            self.assertEqual(self.source.read_documents(), {})

    def test_rows_capture_by_stable_ids(self):
        rows = [('z-doc', ' café\r\n'), ('a-doc', '')]
        driver, connection = self.fixture(rows)
        output = self.query_file.with_name("release.json")
        with (
            patch.dict(sys.modules, psycopg=driver),
            patch.dict(os.environ, CORPUSCI_POSTGRES_DSN=DSN),
            redirect_stdout(StringIO()) as stdout,
        ):
            result = main(["capture", "postgresql", "--query-file", str(self.query_file),
                           "--corpus", "support", "--out", str(output)])
        self.assertEqual(result, 0)
        payload = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(payload["documents"], {'a-doc': '', 'z-doc': ' café\r\n'})
        empty_hash = hashlib.sha256(b'').hexdigest()
        cafe_hash = hashlib.sha256(b' caf\xc3\xa9\r\n').hexdigest()
        expected = hashlib.sha256(f'{{"a-doc":"{empty_hash}","z-doc":"{cafe_hash}"}}'.encode()).hexdigest()
        self.assertEqual(payload["source_sha256"], expected)
        self.assertEqual(stdout.getvalue().strip(), expected)
        self.assertTrue(connection.result.closed)
        self.assertTrue(connection.closed)

    def test_refuses_duplicate_null_and_nontext_rows(self):
        valid = [('a', 'text')]
        for label, rows, columns in (
            ('duplicate ID', valid + [('a', 'other')], TEXT_COLUMNS),
            ('NULL ID', [(None, 'text')], TEXT_COLUMNS),
            ('NULL content', [('a', None)], TEXT_COLUMNS),
            ('non-text ID', [(12, 'text')], TEXT_COLUMNS),
            ('non-text content', [('a', b'text')], TEXT_COLUMNS),
            ('wrong name', valid, (('id', 25), ('content', 25))),
            ('wrong ID type', valid, (('document_id', 1043), ('content', 25))),
            ('wrong content type', [], (('document_id', 25), ('content', 1043))),
            ('extra column', [], (*TEXT_COLUMNS, ('extra', 25))),
            ('no result', [], None),
        ):
            with self.subTest(label=label):
                driver, connection = self.fixture(rows, columns)
                with patch.dict(sys.modules, psycopg=driver), self.assertRaises(SnapshotError):
                    self.source.read_documents()
                self.assertTrue(connection.result.closed)
                self.assertTrue(connection.closed)

    def test_query_failure_keeps_credentials_out_of_errors(self):
        query = "INSERT INTO docs VALUES ('a', 'private text') RETURNING document_id, content;"
        self.query_file.write_text(query, encoding='utf-8')
        driver, connection = self.fixture(
            query=query, rejection=DriverError(f'cannot INSERT in a read-only transaction: {query} ({DSN})'),
        )
        connection.rollback_error = DriverError(f'rollback failed for {DSN}')
        with (
            patch.dict(sys.modules, psycopg=driver),
            self.assertNoLogs('psycopg', level='WARNING'),
            self.assertRaises(SnapshotError) as raised,
        ):
            self.source.read_documents()
        rendered = ''.join(traceback.format_exception(raised.exception))
        for secret in (query, DSN, 'secret-password', 'private text'):
            self.assertNotIn(secret, rendered)
            self.assertNotIn(secret, repr(self.source))
        self.assertTrue(connection.result.closed)
        self.assertTrue(connection.closed)

    def test_refuses_embedded_nul_before_connecting(self):
        self.query_file.write_bytes(QUERY.encode('utf-8') + b'\x00-- private SQL')

        def connect(*_, **__):
            self.fail('must reject NUL in the query before connecting')

        driver = SimpleNamespace(connect=connect, Error=DriverError)
        with patch.dict(sys.modules, psycopg=driver), self.assertRaisesRegex(SnapshotError, 'NUL') as raised:
            self.source.read_documents()
        self.assertNotIn('private SQL', ''.join(traceback.format_exception(raised.exception)))

    def test_connection_failure_keeps_credentials_out_of_errors(self):
        def connect(*_, **__):
            raise DriverError(f'login failed for {DSN}')

        driver = SimpleNamespace(connect=connect, Error=DriverError)
        with patch.dict(sys.modules, psycopg=driver), self.assertRaises(SnapshotError) as raised:
            self.source.read_documents()
        self.assertNotIn('secret-password', ''.join(traceback.format_exception(raised.exception)))

    def test_sanitizes_result_decode_failure_after_valid_row(self):
        def rows():
            yield 'doc', 'text'
            raise UnicodeDecodeError('utf-8', b'\xff', 0, 1, 'private text')

        driver, connection = self.fixture(rows())
        with patch.dict(sys.modules, psycopg=driver), self.assertRaises(SnapshotError) as raised:
            self.source.read_documents()
        self.assertNotIn('private text', ''.join(traceback.format_exception(raised.exception)))
        self.assertTrue(connection.closed)

    def test_sanitizes_query_file_io_and_decode_failures(self):
        self.query_file.write_bytes(b'SELECT \xff')
        driver, _ = self.fixture()
        with patch.dict(sys.modules, psycopg=driver):
            with self.assertRaisesRegex(SnapshotError, 'UTF-8'):
                self.source.read_documents()
            self.query_file.unlink()
            with self.assertRaisesRegex(SnapshotError, 'SQL file') as raised:
                self.source.read_documents()
        self.assertNotIn(str(self.query_file), ''.join(traceback.format_exception(raised.exception)))

    def test_missing_dependency_names_psycopg_install(self):
        with patch.dict(sys.modules, psycopg=None), self.assertRaisesRegex(SnapshotError, r'psycopg\[binary\]'):
            self.source.read_documents()
