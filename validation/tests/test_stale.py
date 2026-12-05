import unittest

from validation.stale import Anchor, cache_key, evidence_change, parse_verdict, plan, track_anchor


class StalePolicyTests(unittest.TestCase):
    def test_relocation_retains_heading_but_version_move_flags(self):
        old = "# API\n\n## Current\n\nThe limit is 10.\n\nMore detail.\n"
        anchor = Anchor("api.md", "The limit is 10.", ("API", "Current"))
        relocated = "# API\n\n## Current\n\nMore detail.\n\nThe limit is 10.\n"
        moved = "# API\n\n## Current\n\nMore detail.\n\n## Legacy\n\nThe limit is 10.\n"
        self.assertEqual(track_anchor(anchor, {"api.md": old}, {"api.md": relocated}), "intact")
        self.assertEqual(track_anchor(anchor, {"api.md": old}, {"api.md": moved}), "heading_changed")

    def test_changed_document_with_duplicate_quote_is_ambiguous(self):
        a = Anchor("api.md", "Limit: 30.", ("API",))
        old = {"api.md": "# API\n\nLimit: 30.\n"}
        new = {"api.md": "# API\n\nLimit: 30.\n\nLimit: 30.\n"}
        self.assertEqual(track_anchor(a, old, new), "ambiguous")

    def test_rank_only_change_is_material(self):
        self.assertEqual(evidence_change(["a", "b"], ["b", "a"]), "order")
        self.assertEqual(evidence_change(["a", "b"], ["a", "c"]), "content")
        self.assertEqual(evidence_change(["a", "b"], ["a", "b"]), "unchanged")

    def test_hybrid_routes_suspects_and_uses_fallbacks(self):
        self.assertEqual(plan("hybrid", "SUPPORTED", "unchanged", ["missing"], True), "REVIEW")
        self.assertEqual(plan("hybrid", "SUPPORTED", "content", ["intact"], True), "JUDGE")
        self.assertEqual(plan("hybrid", "SUPPORTED", "unchanged", [], True), "REUSE")
        self.assertEqual(plan("hybrid", None, "unchanged", [], True), "JUDGE")
        self.assertEqual(plan("hybrid", "SUPPORTED", "unchanged", ["intact"], False), "REVIEW")
        self.assertEqual(plan("passage", "SUPPORTED", "unchanged", [], True), "UNTRACKED")

    def test_cache_fingerprints_include_model_and_ordered_messages(self):
        prompt = [{"role": "user", "content": "evidence A then B"}]
        self.assertEqual(cache_key({"model": "x"}, prompt), cache_key({"model": "x"}, prompt))
        self.assertNotEqual(cache_key({"model": "x"}, prompt), cache_key({"model": "y"}, prompt))
        self.assertNotEqual(cache_key({"model": "x"}, prompt),
                            cache_key({"model": "x"}, [{"role": "user", "content": "evidence B then A"}]))

    def test_supported_judgment_needs_valid_references(self):
        self.assertEqual(parse_verdict('{"status":"SUPPORTED","sources":[2]}', 1)[0], "INVALID")
        self.assertEqual(parse_verdict('{"status":"SUPPORTED","sources":[]}', 1)[0], "INVALID")
        self.assertEqual(parse_verdict('{"status":"SUPPORTED","sources":[1]}', 1),
                         ("SUPPORTED", [1], None))
