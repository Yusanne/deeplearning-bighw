"""Regression tests for the answer-quality scorer (s36).

These lock the scoring rules that were corrected in the review: numeric answers
are compared by value (never by substring), short answers are exact-match only,
and lenient text hits require token boundaries.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401

from s36_score_answer_quality import (  # noqa: E402
    extract_answer, norm_answer, parse_list, score, tier_of)


class NumericScoringTests(unittest.TestCase):
    def test_three_is_not_thirteen(self):
        self.assertEqual(score("3", "Str", "13"), (0, 0))
        self.assertEqual(score("3", "int", "13"), (0, 0))
        self.assertEqual(score("13", "Str", "3"), (0, 0))

    def test_decimal_is_not_integer(self):
        self.assertEqual(score("1.9", "Str", "19"), (0, 0))
        self.assertEqual(score("1.9", "float", "19"), (0, 0))
        self.assertEqual(score("19", "float", "1.9"), (0, 0))

    def test_exact_numeric_answers_score(self):
        self.assertEqual(score("3", "Str", "3"), (1, 1))
        self.assertEqual(score("3", "int", "3"), (1, 1))
        self.assertEqual(score("1.9", "Str", "1.9"), (1, 1))
        self.assertEqual(score("1.9", "float", "1.9"), (1, 1))

    def test_answer_with_several_numbers_is_not_credited(self):
        self.assertEqual(score("3", "Str", "The value is 3 out of 13"), (0, 0))
        self.assertEqual(score("3", "Str", "13 pages"), (0, 0))

    def test_float_answers_use_relative_tolerance(self):
        self.assertEqual(score("1000", "float", "1004")[0], 1)
        self.assertEqual(score("1000", "float", "1010")[0], 0)

    def test_no_fractional_truncation_sign_loss_or_zero_loss(self):
        self.assertEqual(score("3", "int", "3.9"), (0, 0))
        self.assertEqual(score("3", "int", "3 of 10", single_integer=True), (0, 0))
        self.assertEqual(score("3", "int", "3 (5 minus 2)"), (1, 0))
        self.assertEqual(score("3", "int", "13 of 3"), (0, 0))
        self.assertEqual(score("-3", "int", "3"), (0, 0))
        self.assertEqual(score("3", "Str", "-3"), (0, 0))
        self.assertEqual(score(0, "Int", 0), (1, 1))

    def test_two_unparseable_lists_are_not_a_match(self):
        self.assertEqual(score("red, green", "List", "other"), (0, 0))

    def test_normalization_keeps_decimal_points_and_drops_grouping_commas(self):
        self.assertNotEqual(norm_answer("1.9"), norm_answer("19"))
        self.assertEqual(norm_answer("1,234"), "1234")
        self.assertEqual(norm_answer("3%"), "3")


class TextScoringTests(unittest.TestCase):
    def test_negated_short_answer_is_not_a_hit(self):
        self.assertEqual(score("yes", "Str", "The document does not say yes"), (0, 0))

    def test_short_answers_are_exact_match_only(self):
        self.assertEqual(score("yes", "Str", "yes"), (1, 1))
        self.assertEqual(score("yes", "Str", "Yes."), (1, 1))

    def test_phrase_hit_requires_token_boundary(self):
        self.assertEqual(score("Acme Corporation", "Str", "The vendor is Acme Corporation."), (1, 0))
        self.assertEqual(score("Acme Corporation", "Str", "The vendor is Acme Corporations."), (0, 0))

    def test_multi_token_phrase_inside_a_sentence_is_a_lenient_hit(self):
        self.assertEqual(score("blue whale", "Str", "it is a blue whale indeed"), (1, 0))

    def test_list_answers_compare_normalized_elements(self):
        self.assertEqual(score('["a", "b"]', "list", "['b', 'a']")[0], 1)
        self.assertEqual(score('["a", "b"]', "list", "['a', 'c']")[0], 0)
        self.assertEqual(parse_list('["a", "b"]'), ["a", "b"])


class AnswerExtractionTests(unittest.TestCase):
    def test_accepts_plain_json_fenced_and_dict_answers(self):
        self.assertEqual(extract_answer('{"answer": "36%"}'), "36%")
        self.assertEqual(extract_answer('```json\n{"answer": "36%"}\n```'), "36%")
        self.assertEqual(extract_answer({"answer": "36%"}), "36%")
        self.assertEqual(extract_answer("36%"), "36%")


class TierTests(unittest.TestCase):
    def test_tiers_map_to_the_four_behaviour_classes(self):
        self.assertEqual(tier_of("36%"), "answered")
        self.assertEqual(tier_of("Insufficient information"), "literal_refusal")
        self.assertEqual(tier_of("The pages do not contain enough evidence."),
                         "substantive_abstain")
        self.assertEqual(tier_of(""), "empty")


if __name__ == "__main__":
    unittest.main()
