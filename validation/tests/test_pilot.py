from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from validation.corpora import download

from validation.selector import select

from validation.evidence import Chunk, Span, chunk_documents, contains, lexical_spans, score, source_spans


class PilotTests(unittest.TestCase):
    def test_checksum_failure_does_not_publish_archive(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "source"
            target = Path(directory) / "target"
            data = b"pinned corpus"
            source.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                download(source.as_uri(), target, "incorrect")
            self.assertEqual(list(Path(directory).iterdir()), [source])
            download(source.as_uri(), target, sha256(data).hexdigest())
            self.assertEqual(target.read_bytes(), data)

    def test_index_chunks_cover_source_and_keep_overlap(self):
        doc = "One normal line. " * 210
        chunks = list(chunk_documents({"doc": doc}))
        self.assertEqual(chunks[0].span.start, 0)
        self.assertEqual(chunks[-1].span.end, len(doc))
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(a.span.end > b.span.start for a, b in zip(chunks, chunks[1:])))

    def test_selector_rejects_a_nonexistent_source_reference(self):
        def bad_selector(_):
            return '{"status":"full","spans":[{"c":9,"start":1,"end":2}]}', {}

        chunk = Chunk("doc", ((0, 5),))
        outcome, status, spans, usage, _ = select(bad_selector, {"doc": "text!"}, [chunk], "Q?", "A.")
        self.assertEqual((outcome, status, spans, usage["invalid"]), ("NEEDS_REVIEW", "full", [], 2))

    def test_adjacent_chunks_cover_a_cross_boundary_quote(self):
        gold = Span("docs.md", 2, 9)
        self.assertTrue(contains([Span("docs.md", 0, 6), Span("docs.md", 5, 12)], gold))
        self.assertFalse(contains([Span("docs.md", 0, 5), Span("docs.md", 6, 12)], gold))

    def test_alternative_set_and_duplicate_prediction(self):
        a, b, c = Span("a", 3, 7), Span("b", 2, 9), Span("c", 1, 5)
        self.assertEqual(score([a, a], [[a], [b, c]]), (1, 1, 1, 1))
        self.assertEqual(score([b], [[a], [b, c]]), (1, 1, 1, 2))

    def test_oversized_quote_does_not_score_as_evidence(self):
        gold = Span("docs.md", 2, 9)
        self.assertEqual(score([Span("docs.md", 0, 1_000)], [[gold]]), (0, 1, 0, 1))

    def test_bad_reference_rejected_and_valid_range_resolves(self):
        chunks = [Chunk("doc", ((2, 5), (5, 10)))]
        selected, invalid = source_spans(chunks, [
            {"c": 1, "start": 2, "end": 2, "why": "supports a claim"},
            {"c": 2, "start": 1, "end": 1, "why": "bogus"},
            {"c": 1, "start": True, "end": 1, "why": "bogus"},
        ])
        self.assertEqual(selected, [(Span("doc", 5, 10), "supports a claim")])
        self.assertEqual(invalid, 2)

    def test_lexical_exact_match_across_adjacent_chunks(self):
        candidates = [Span("doc", 0, 5), Span("doc", 4, 9)]
        self.assertEqual(lexical_spans({"doc": "xabc defz"}, candidates, "abc def"), [Span("doc", 1, 8)])


if __name__ == "__main__":
    unittest.main()
