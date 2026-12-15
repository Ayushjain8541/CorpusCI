"""Capture exact document text from one trusted PostgreSQL query."""
from contextlib import closing
from pathlib import Path

from corpusci.snapshot import SnapshotError


_TEXT_OID = 25  # PostgreSQL's built-in text type, not varchar or bytea.
_CONNECT_TIMEOUT = 10


class PostgreSQLSource:
    name = 'postgresql'

    def __init__(self, dsn: str, query_file: Path):
        self._dsn = dsn
        self._query_file = query_file

    def read_documents(self) -> dict[str, str]:
        try:
            import psycopg
        except ImportError:
            raise SnapshotError('PostgreSQL capture requires psycopg; install psycopg[binary].') from None

        try:
            with self._query_file.open(encoding='utf-8', newline='') as query_file:
                query = query_file.read()
        except (OSError, UnicodeError):
            raise SnapshotError('Cannot read PostgreSQL query from a UTF-8 SQL file.') from None
        if '\0' in query:
            raise SnapshotError('PostgreSQL query file must not contain NUL characters.')

        documents: dict[str, str] = {}
        try:
            # Closing this dedicated connection aborts its read-only transaction
            # without a rollback call that could log raw driver diagnostics.
            with closing(psycopg.connect(self._dsn, connect_timeout=_CONNECT_TIMEOUT)) as connection:
                connection.read_only = True
                with connection.cursor() as cursor:
                    # The extended protocol rejects more than one SQL statement.
                    cursor.execute(query, prepare=True)
                    columns = cursor.description
                    if columns is None or len(columns) != 2 or {
                        column.name: column.type_code for column in columns
                    } != {'document_id': _TEXT_OID, 'content': _TEXT_OID}:
                        raise SnapshotError('PostgreSQL query must return two text columns: document_id and content.')
                    id_index = 0 if columns[0].name == 'document_id' else 1
                    content_index = 1 - id_index
                    for row in cursor:
                        document_id, content = row[id_index], row[content_index]
                        if not isinstance(document_id, str) or not isinstance(content, str):
                            raise SnapshotError('PostgreSQL document_id and content must be non-NULL text.')
                        if document_id in documents:
                            raise SnapshotError('PostgreSQL query returned a duplicate document_id.')
                        documents[document_id] = content
        except (psycopg.Error, UnicodeError):
            raise SnapshotError('PostgreSQL capture failed; check the connection settings and read-only query.') from None
        return documents
