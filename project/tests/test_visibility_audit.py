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

import s51_replacement_validity_gate as gate  # noqa: E402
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
    def test_complete_tokens_only(self):
        self.assertTrue(s48.visible("the value is medical.", "Medical"))
        self.assertFalse(s48.visible("biomedical", "medical"))
        self.assertFalse(s48.visible("anything", ""))
        self.assertTrue(s48.visible("4G network", "4G"))
        self.assertFalse(s48.visible("14G network", "4G"))

    def test_numeric_boundary(self):
        self.assertTrue(s48.visible("the value is 3", "3", "int"))
        self.assertFalse(s48.visible("the value is 13", "3", "int"))
        self.assertFalse(s48.visible("the value is 3.4", "3", "int"))
        self.assertFalse(s48.visible("the value is -3", "3", "int"))
        self.assertTrue(s48.visible("the value is 1.90", "1.9", "float"))
        self.assertFalse(s48.visible("the value is 19", "1.9", "float"))
        self.assertTrue(s48.visible("the value is 1,234.50", "1234.5", "float"))
        self.assertFalse(s48.visible("the value is 1,234.50", "234.5", "float"))
        self.assertTrue(s48.visible("the value is 4.30%", "4.3%", "float"))

    def test_list_and_paragraph_boundaries(self):
        self.assertTrue(s48.visible("2005 and 2006", "[2005, 2006]", "list"))
        self.assertFalse(s48.visible("2006", "[2005, 2006]", "list"))
        self.assertFalse(s48.visible("[Paragraph 3]\nThere are 13.", "3", "Int"))
        self.assertFalse(s48.visible("blue\n\n[Paragraph 3]\nwhale", "blue whale"))

    def test_refusals_and_failures_are_not_answers(self):
        rows = [dict(config="mixed", qid=k, gold_pages=[3], retrieval_top5=[3],
                     context_text="blue whale", answer="blue whale") for k in ("a", "b", "c")]
        answers = [{"qid": "a", "gen_answer": "blue whale"},
                   {"qid": "a", "gen_answer": "", "failed": True},
                   {"qid": "b", "gen_answer": "insufficient information"},
                   {"qid": "c", "gen_answer": "a blue whale"}]
        result = s48.summarize(rows, answers)["mixed"]
        self.assertEqual(result["hit"], 3)
        self.assertEqual(result["hit_answered"], 1)
        self.assertEqual(result["hit_refused"], 1)
        self.assertEqual(result["hit_failed"], 1)
        self.assertEqual(result["hit_visible"], 1)
        self.assertEqual(result["hit_visible_em"], 0)


class ReplacementTests(unittest.TestCase):
    @staticmethod
    def evaluate(before, after, gold="4G", fmt="Str"):
        world = {"qid": "q", "answer": gold, "answer_format": fmt,
                 "swap": {"valid_proxy": True}, "swap_answer": "unrelated",
                 "worlds": {"plus": [{"page": 0, "text": before}],
                            "swap": [{"page": 0, "text": after}]}}
        return gate.evaluate(world)

    def test_requires_change_and_visible_original(self):
        self.assertFalse(self.evaluate("4G", " 4G  ")["gate1_changed"])
        self.assertFalse(self.evaluate("abc", "xyz")["v3_pass"])
        self.assertFalse(self.evaluate("4G", "5G and 4G")["v3_pass"])
        self.assertTrue(self.evaluate("4G", "5G")["v3_pass"])
        self.assertTrue(self.evaluate("1.9", "19", "1.9", "Float")["v3_pass"])
        self.assertFalse(self.evaluate("2005 and 2006", "2005", "[2005, 2006]", "List")["v3_pass"])
        self.assertFalse(self.evaluate("here", "there", "")["v3_pass"])
        with self.assertRaises(ValueError):
            self.evaluate("here", "")

    def test_published_results_from_inputs(self):
        rows = [gate.evaluate(support.load_json(p)) for p in sorted(gate.WORLDS.glob("*.json"))]
        summary = support.load_json(support.RESULTS / "raw/ablation_a2_a3_a6/s51_replacement_gate.json")
        self.assertEqual(rows, summary["rows"])
        self.assertEqual([r["qid"] for r in rows if r["v3_pass"]],
                         ["cfw1_005", "cfw1_015", "cfw1_016"])
        self.assertEqual(next(r for r in rows if r["qid"] == "cfw1_011")["reason"], "residual_gold")


if __name__ == "__main__":
    unittest.main()
