from dataclasses import replace
import json
import unittest

from corpusci.app import AppError, AppResponse
from corpusci.gate import run
from corpusci.snapshot import Case, Snapshot, source_digest


class GateTests(unittest.TestCase):
    case = Case("refund", "How long is the refund period?", "30 days")
    base_docs = {"docs/refunds.md": "# Refunds\nRefunds are accepted for 30 days.\n"}
    head_docs = {"docs/refunds.md": "# Refunds\nRefunds are accepted for 14 days.\n"}
    base = Snapshot("a" * 40, base_docs, {case.id: case}, {}, source_digest(base_docs), "d" * 64, "e" * 64)
    head = replace(base, commit="b" * 40, docs=head_docs, source_sha256=source_digest(head_docs))
    revised = replace(head, commit="c" * 40, cases={case.id: replace(case, expected_answer="14 days")},
                      cases_sha256="f" * 64)

    def setUp(self):
        self.app_calls = []
        self.answer_comparison_calls = []
        self.app_answer = AppResponse("14 days", self.head.source_sha256)

    def ask(self, question, digest):
        self.app_calls.append((question, digest))
        return self.app_answer

    def complete(self, messages):
        payload = json.loads(messages[-1]["content"])
        if "evidence" in payload:
            expected = payload["expected_answer"]
            supported = any(expected in passage["text"] for passage in payload["evidence"])
            return json.dumps({"status": "SUPPORTED" if supported else "POTENTIALLY_OUTDATED",
                               "sources": [1]})
        self.answer_comparison_calls.append(payload)
        return json.dumps({"status": "MATCH" if payload["actual_answer"] == payload["expected_answer"]
                           else "MISMATCH"})

    def test_source_review_blocks_the_app_until_an_expected_answer_is_revised(self):
        result = run(self.base, self.head, self.complete, self.ask)
        self.assertEqual(result.status, "REVIEW_REQUIRED")
        self.assertEqual(result.cases[0].app_reason, "source_review_required")
        self.assertEqual(self.app_calls, [])

    def test_matching_index_can_still_serve_a_regression(self):
        self.app_answer = AppResponse("30 days", self.head.source_sha256)
        old_answer = run(self.base, self.revised, self.complete, self.ask)
        self.assertEqual(old_answer.status, "FAIL")
        self.assertEqual(old_answer.cases[0].app_status, "MISMATCH")
        self.app_answer = AppResponse("14 days", self.head.source_sha256)
        new_answer = run(self.base, self.revised, self.complete, self.ask)
        self.assertEqual(new_answer.status, "PASS")
        self.assertEqual(self.app_calls, [(self.case.question, self.head.source_sha256)] * 2)

    def test_correct_answer_from_stale_index_stays_incomplete(self):
        self.app_answer = AppResponse("14 days", self.base.source_sha256)
        result = run(self.base, self.revised, self.complete, self.ask)
        self.assertEqual(result.status, "INCOMPLETE")
        self.assertEqual(result.cases[0].app_reason, "index_digest_mismatch")
        self.assertEqual(result.cases[0].indexed_source_sha256, self.base.source_sha256)
        self.assertEqual(self.answer_comparison_calls, [])

    def test_missing_index_digest_stays_incomplete(self):
        def missing(*_):
            raise AppError("index_digest_missing")

        result = run(self.base, self.revised, self.complete, missing)
        self.assertEqual(result.status, "INCOMPLETE")
        self.assertEqual(result.cases[0].app_reason, "index_digest_missing")

    def test_unselected_cases_are_visible(self):
        result = run(self.base, self.base, self.complete, self.ask)
        self.assertEqual(result.status, "PASS")
        self.assertIsNone(result.cases[0].source)
        self.assertEqual(result.cases[0].app_reason, "not_selected")
        self.assertEqual(self.app_calls, [])

    def test_conflicting_duplicate_status_fields_cannot_pass_app_check(self):
        def complete(messages):
            payload = json.loads(messages[-1]["content"])
            if "evidence" in payload:
                return '{"status":"SUPPORTED","sources":[1]}'
            return '{"status":"MISMATCH","status":"MATCH"}'

        result = run(self.base, self.revised, complete, self.ask)
        self.assertEqual(result.status, "INCOMPLETE")
        self.assertEqual(result.cases[0].app_reason, "answer_judge_error")
