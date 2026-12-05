from dataclasses import replace
import json
import unittest

from corpusci.impact import Evidence, Impact
from corpusci.judge import JudgeError
from corpusci.review import judge_source
from corpusci.snapshot import Case, Retention, Snapshot, source_digest


class ReviewTests(unittest.TestCase):
    case = Case("refund", "How long is the refund period?", "30 days")
    evidence = Evidence("docs/refunds.md", 1, 1, "Refunds are accepted for 14 days.")
    impact = Impact(case.id, ("CHANGED_DOCUMENT",), (evidence,))
    docs = {evidence.path: evidence.text}
    candidate = Snapshot("1" * 40, docs, {case.id: case}, {}, source_digest(docs), "b" * 64, "c" * 64)

    def test_flag_requires_resolution_and_binds_to_current_source_and_eval(self):
        def complete(messages):
            payload = json.loads(messages[-1]["content"])
            self.assertEqual(payload["evidence"][0]["text"], self.evidence.text)
            return '{"status":"POTENTIALLY_OUTDATED","sources":[1]}'

        flag = judge_source(complete, self.candidate, self.case, self.impact)
        retained = replace(self.candidate, commit="2" * 40, retentions_sha256="d" * 64, retentions={
            self.case.id: Retention(self.case.id, flag.review_key, "A temporary contractual exception.")
        })
        resolved = judge_source(complete, retained, self.case, self.impact)
        moved_docs = {**self.docs, "docs/terms.md": "This edition applies to 2027."}
        moved_source = judge_source(
            complete, replace(retained, source_sha256=source_digest(moved_docs)), self.case, self.impact
        )
        edited_eval = judge_source(
            complete, replace(retained, cases_sha256="e" * 64), self.case, self.impact
        )
        self.assertEqual(flag.verdict, "POTENTIALLY_OUTDATED")
        self.assertFalse(flag.retained)
        self.assertTrue(resolved.retained)
        self.assertFalse(moved_source.retained)
        self.assertFalse(edited_eval.retained)
        self.assertNotEqual(flag.review_key, moved_source.review_key)

    def test_rejects_phantom_source_id(self):
        for citations in ('[2]', '[true]', '[1,1]', '[]'):
            with self.subTest(citations=citations):
                result = judge_source(
                    lambda _: '{"status":"SUPPORTED","sources":' + citations + '}',
                    self.candidate, self.case, self.impact,
                )
                self.assertEqual(result.verdict, "ERROR")
                self.assertEqual(result.error, "invalid_citation")

    def test_missing_evidence_needs_review_without_asking_model(self):
        def unexpected(_):
            self.fail("no evidence should avoid the model call")

        result = judge_source(unexpected, self.candidate, self.case,
                              replace(self.impact, candidate_evidence=()))
        self.assertEqual(result.verdict, "UNCERTAIN")
        self.assertIsNotNone(result.review_key)

    def test_transport_error_cannot_be_retained(self):
        def broken(_):
            raise JudgeError("http_429")

        result = judge_source(broken, self.candidate, self.case, self.impact)
        self.assertEqual(result.verdict, "ERROR")
        self.assertEqual(result.error, "http_429")
        self.assertIsNone(result.review_key)

    def test_conflicting_duplicate_status_fields_cannot_pass_source_check(self):
        result = judge_source(
            lambda _: '{"status":"POTENTIALLY_OUTDATED","status":"SUPPORTED","sources":[1]}',
            self.candidate, self.case, self.impact,
        )
        self.assertEqual(result.verdict, "ERROR")
