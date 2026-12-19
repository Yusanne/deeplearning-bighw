"""Regression tests for the evidence-visibility audits (s43 and s48).

s43 separates an annotated Hit@5 from a fully visible gold passage; s48 asks
whether the gold answer string is visible in the provided context.  Both are
proxies and must not be read as evidence sufficiency.
"""
import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

import lib_cf as L  # noqa: E402
import s43_audit_answer_evidence_visibility as s43  # noqa: E402
import s48_answer_sentence_visibility as s48  # noqa: E402


class PassageVisibilityTests(unittest.TestCase):
    """s43 must not count a truncated gold passage as fully visible."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "pages").mkdir()
        pages = {"1": "a" * 100, "2": "b" * 2000, "3": "c" * 50}
        (self.root / "pages" / "docA.json").write_text(json.dumps(pages), encoding="utf-8")
        rows = [
            {"qid": "aq::rrf::qasper::docA::q1", "config": "rrf",
             "gold_pages": [1, 2], "retrieval_top5": [1, 2, 3]},
            {"qid": "aq::rrf::qasper::docA::q2", "config": "rrf",
             "gold_pages": [2], "retrieval_top5": [2]},
            {"qid": "aq::direct::qasper::docA::q3", "config": "direct",
             "gold_pages": [1], "retrieval_top5": [1]},
        ]
        manifest = self.root / "manifest.jsonl"
        manifest.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
        out_md = self.root / "visibility.md"
        with contextlib.redirect_stdout(io.StringIO()):
            s43.main(str(manifest), str(self.root / "pages"), str(out_md))
        with open(self.root / "visibility.csv", encoding="utf-8", newline="") as handle:
            self.rows = list(csv.DictReader(handle))

    def tearDown(self):
        self.tmp.cleanup()

    def test_direct_configuration_is_skipped(self):
        self.assertEqual([row["config"] for row in self.rows], ["rrf"])

    def test_hit_and_full_passage_visibility_are_counted_separately(self):
        row = self.rows[0]
        self.assertEqual(int(row["requested"]), 2)
        self.assertEqual(int(row["annotated_hit5_questions"]), 2)
        self.assertEqual(int(row["hit5_with_full_gold_passage"]), 1)
        self.assertEqual(int(row["hit5_with_partial_only"]), 1)
        self.assertEqual(int(row["full_gold_units_in_top5"]), 1)
        self.assertEqual(int(row["truncated_gold_units_in_top5"]), 2)


class AnswerVisibilityTests(unittest.TestCase):
    def test_string_gold_requires_containment(self):
        self.assertTrue(s48.visible(L.norm("the value is medical"), "Medical", "Str"))
        self.assertFalse(s48.visible(L.norm("the value is 13"), "Medical", "Str"))

    def test_numeric_gold_matches_by_value(self):
        self.assertTrue(s48.visible(L.norm("the value is 3"), "3", "int"))
        self.assertTrue(s48.visible(L.norm("the value is 1.9"), "1.9", "float"))

    def test_empty_gold_is_never_visible(self):
        self.assertFalse(s48.visible(L.norm("anything"), "", "Str"))

    @unittest.expectedFailure
    def test_numeric_substring_false_positive_is_a_known_limitation(self):
        # Known proxy limitation, not fixed in this phase: visible() tries
        # normalized containment before the numeric comparison, so "3" matches
        # a context that only contains "13".
        self.assertFalse(s48.visible(L.norm("the value is 13"), "3", "int"))

    @unittest.expectedFailure
    def test_decimal_normalization_false_positive_is_a_known_limitation(self):
        # lib_cf.norm() strips decimal points, so a float gold can match an
        # integer context.  Recorded so that a future fix has to update this test.
        self.assertFalse(s48.visible(L.norm("the value is 19"), "1.9", "float"))


if __name__ == "__main__":
    unittest.main()
