"""Runner-local staging app that answers from a SQLite FTS index of Markdown."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
from socketserver import TCPServer
import sqlite3
import threading

from corpusci.snapshot import source_digest
from corpusci.sources.git import GitSource


MODES = ("candidate", "stale-cache")


class Index:
    def __init__(self, docs: dict[str, str]):
        self.digest = source_digest(docs)
        self.connection = sqlite3.connect(":memory:", check_same_thread=False)
        try:
            self.connection.execute("CREATE VIRTUAL TABLE passages USING fts5(text)")
            for document in docs.values():
                content = "\n".join(line for line in document.splitlines() if not line.startswith("#"))
                passages = [(paragraph.strip(),) for paragraph in content.split("\n\n") if paragraph.strip()]
                self.connection.executemany("INSERT INTO passages (text) VALUES (?)", passages)
        except sqlite3.Error as error:
            self.connection.close()
            raise RuntimeError("Could not build the pilot FTS index.") from error

    def answer(self, question: str) -> str | None:
        words = re.findall(r"[^\W_]+", question, flags=re.UNICODE)[:64]
        if not words:
            return None
        query = " OR ".join(f'"{word}"' for word in words)
        result = self.connection.execute(
            "SELECT text FROM passages WHERE passages MATCH ? ORDER BY bm25(passages), rowid LIMIT 1",
            (query,),
        ).fetchone()
        return result[0] if result else None


class LoopbackServer(HTTPServer):
    def server_bind(self):
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address


@contextmanager
def staged_app(repo: Path, base: str, head: str, docs_dir: str, mode: str):
    if mode not in MODES:
        raise ValueError("Invalid pilot staging mode.")
    candidate = Index(GitSource(repo, head, docs_dir).read_documents())
    try:
        baseline = Index(GitSource(repo, base, docs_dir).read_documents()) if mode == "stale-cache" else None
    except (OSError, RuntimeError, ValueError):
        candidate.connection.close()
        raise

    class StagingHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if self.path != "/answer":
                self.send_error(404)
                return
            self.connection.settimeout(5)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 8192:
                    raise ValueError
                data = json.loads(self.rfile.read(size))
                question = data["question"]
                if not isinstance(question, str) or not question.strip():
                    raise ValueError
            except (KeyError, TypeError, ValueError, TimeoutError):
                self.send_error(400)
                return

            answer = candidate.answer(question)
            # Deliberate pilot fault: the current index is queried, then an old
            # application-cache result takes precedence over the new passage.
            if baseline is not None:
                answer = baseline.answer(question) or answer
            payload = json.dumps({
                "answer": answer or "I could not find a relevant policy.",
                "indexed_source_sha256": candidate.digest,
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    try:
        with LoopbackServer(("127.0.0.1", 0), StagingHandler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                yield f"http://127.0.0.1:{server.server_port}/answer"
            finally:
                server.shutdown()
                worker.join()
    finally:
        candidate.connection.close()
        if baseline is not None:
            baseline.connection.close()
