"""Regression tests for the shared answer-form labels and the published unanswerable set.

The labels describe the response form only; they never verify factual support.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

from answer_labels import classify_answer  # noqa: E402

CATEGORIES = {"empty", "literal_refusal", "substantive_refusal", "concrete_nonrefusal_output"}


class ClassifyAnswerTests(unittest.TestCase):
    def test_empty_variants(self):
        for text in ("", "   ", "none", "null", "[]", "{}"):
            self.assertEqual(classify_answer(text), "empty", text)

    def test_literal_refusals(self):
        for text in ("Insufficient information", "not answerable", "no answer"):
            self.assertEqual(classify_answer(text), "literal_refusal", text)

    def test_substantive_refusals(self):
        for text in ("The document does not provide this information.",
                     "The pages do not contain enough evidence.",
                     "There is no information about the revenue.",
                     "无法确定", "信息不足"):
            self.assertEqual(classify_answer(text), "substantive_refusal", text)

    def test_concrete_outputs(self):
        for text in ("36%", "Medical", "The answer is 36%."):
            self.assertEqual(classify_answer(text), "concrete_nonrefusal_output", text)

    def test_every_result_is_one_of_the_four_categories(self):
        for text in ("", "none", "Insufficient information", "无法回答", "36%", "yes"):
            self.assertIn(classify_answer(text), CATEGORIES)


class PublishedUnanswerableTests(unittest.TestCase):
    """Invariants of results/raw/unanswerable_risk/unanswerable_risk.json."""

    @classmethod
    def setUpClass(cls):
        cls.path = support.RESULTS / "raw/unanswerable_risk/unanswerable_risk.json"
        if not cls.path.exists():
            raise unittest.SkipTest(f"missing {cls.path}")
        cls.payload = support.load_json(cls.path)
        cls.rows = cls.payload["rows"]
        cls.summary = cls.payload["summary"]

    def test_row_categories_match_the_current_label_function(self):
        for row in self.rows:
            self.assertEqual(row["category"], classify_answer(row.get("answer", "")), row["index"])

    def test_row_booleans_are_consistent_with_the_category(self):
        for row in self.rows:
            category = row["category"]
            self.assertEqual(row["literal_refusal"], category == "literal_refusal", row["index"])
            self.assertEqual(row["substantive_refusal"],
                             category in ("literal_refusal", "substantive_refusal"), row["index"])
            self.assertEqual(row["concrete_nonrefusal_output"],
                             category == "concrete_nonrefusal_output", row["index"])
            self.assertEqual(row["malformed_or_empty"], category == "empty", row["index"])

    def test_summary_counts_use_the_malformed_or_empty_key(self):
        valid = [row for row in self.rows if not row.get("api_error")]
        counts = self.summary["category_counts"]
        self.assertEqual(counts["literal_refusal"],
                         sum(r["category"] == "literal_refusal" for r in valid))
        self.assertEqual(counts["substantive_refusal"],
                         sum(r["category"] == "substantive_refusal" for r in valid))
        self.assertEqual(counts["concrete_nonrefusal_output"],
                         sum(r["category"] == "concrete_nonrefusal_output" for r in valid))
        self.assertEqual(counts["malformed_or_empty"], sum(r["category"] == "empty" for r in valid))

    def test_rates_use_the_api_success_denominator(self):
        n = self.summary["n_api_success"]
        self.assertEqual(n, len([row for row in self.rows if not row.get("api_error")]))
        counts = self.summary["category_counts"]
        self.assertEqual(self.summary["literal_refusal_rate"],
                         round(counts["literal_refusal"] / n, 4))
        self.assertEqual(self.summary["substantive_refusal_rate"],
                         round((counts["literal_refusal"] + counts["substantive_refusal"]) / n, 4))
        self.assertEqual(self.summary["concrete_nonrefusal_output_rate"],
                         round(counts["concrete_nonrefusal_output"] / n, 4))
        self.assertEqual(self.summary["malformed_or_empty_rate"],
                         round(counts["malformed_or_empty"] / n, 4))

    def test_legacy_unsupported_answer_field_is_gone(self):
        self.assertNotIn("unsupported_answer_rate", self.summary)
        for row in self.rows:
            self.assertNotIn("unsupported_answer", row)


if __name__ == "__main__":
    unittest.main()
