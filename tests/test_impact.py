from hashlib import sha256
import unittest

from corpusci.impact import find_impacts
from corpusci.snapshot import Case, Snapshot, source_digest


def snapshot(docs, cases):
    return Snapshot("a" * 40, docs, {case.id: case for case in cases}, {},
                    source_digest(docs), sha256(b"eval").hexdigest(), sha256(b"").hexdigest())


class ImpactTests(unittest.TestCase):
    refund = Case("refund", "How long is the refund period?", "30 days")
    refunds = "docs/refunds.md"
    docs = {refunds: "# Refund period\n\nThe refund period is 30 days.\n",
            "docs/hours.md": "# Office hours\nWe are open Monday.\n"}

    def test_small_delta_exposes_paraphrased_override(self):
        base = snapshot(self.docs, [self.refund])
        modified = {**self.docs, "docs/new-policy.md": "Restitution closes a fortnight after purchase."}
        candidate = snapshot(modified, [self.refund])
        scan = find_impacts(base, candidate)
        impact = scan.cases["refund"]
        self.assertEqual(scan.delta.added, ("docs/new-policy.md",))
        self.assertIn("CHANGED_DOCUMENT", impact.reasons)
        self.assertEqual(impact.candidate_evidence[0].path, "docs/new-policy.md")
        self.assertEqual(impact.candidate_evidence[0].start_line, 1)

    def test_deleted_evidence_selects_case_without_citing_deleted_source(self):
        base = snapshot(self.docs, [self.refund])
        candidate = snapshot({"docs/hours.md": self.docs["docs/hours.md"]}, [self.refund])
        scan = find_impacts(base, candidate)
        self.assertEqual(scan.delta.deleted, (self.refunds,))
        self.assertTrue(scan.cases["refund"].reasons)
        self.assertNotIn(self.refunds, {e.path for e in scan.cases["refund"].candidate_evidence})

    def test_eval_edit_and_removed_case_are_explicit(self):
        retired = Case("retired", "Is the old office open?", "No")
        hours = Case("hours", "Which days?", "Monday")
        base = snapshot(self.docs, [self.refund, retired, hours])
        candidate = snapshot(self.docs, [Case("refund", self.refund.question, "14 days"), hours])
        impacts = find_impacts(base, candidate).cases
        self.assertIn("CASE_CHANGED", impacts["refund"].reasons)
        self.assertEqual(impacts["retired"].reasons, ("CASE_REMOVED",))
        self.assertEqual(impacts["hours"].reasons, ())

    def test_chunkless_source_keeps_new_case_selected(self):
        base = snapshot({self.refunds: ""}, [self.refund])
        added = Case("added", "What changed?", "Something")
        candidate = snapshot({self.refunds: ""}, [self.refund, added])
        impact = find_impacts(base, candidate).cases["added"]
        self.assertEqual(impact.reasons, ("CASE_ADDED",))
        self.assertEqual(impact.candidate_evidence, ())

    def test_markdown_rule_only_delta_does_not_crash_scanning(self):
        base = snapshot(self.docs, [self.refund])
        candidate = snapshot({**self.docs, "docs/divider.md": "---\n"}, [self.refund])
        scan = find_impacts(base, candidate)
        self.assertEqual(scan.delta.added, ("docs/divider.md",))
        self.assertIn("CHANGED_DOCUMENT", scan.cases["refund"].reasons)
