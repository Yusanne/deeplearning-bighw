"""Regression tests for the retrieval-to-answer linkage helpers (s38)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401

from s38_answer_retrieval_linkage import (  # noqa: E402
    document_key, paired_cluster_bootstrap, percentile, question_key, retrieval_stats)


class RetrievalStatsTests(unittest.TestCase):
    def test_hit_at_one_and_five_are_separated(self):
        self.assertEqual(retrieval_stats([3], [3, 1, 2]), (1, 1, 1.0))
        self.assertEqual(retrieval_stats([2], [1, 2, 3]), (0, 1, 0.5))
        self.assertEqual(retrieval_stats([9], [1, 2]), (0, 0, 0.0))

    def test_missing_gold_or_ranking_scores_zero(self):
        self.assertEqual(retrieval_stats([], [1, 2]), (0, 0, 0.0))
        self.assertEqual(retrieval_stats([1], []), (0, 0, 0.0))

    def test_only_the_first_five_candidates_count_for_hit5(self):
        self.assertEqual(retrieval_stats([6], [1, 2, 3, 4, 5, 6])[1], 0)


class KeyTests(unittest.TestCase):
    def test_document_key_uses_the_fourth_qid_segment(self):
        row = {"qid": "aq::mixed::qasper::docA::q1"}
        self.assertEqual(document_key(row), "docA")

    def test_question_key_pairs_configurations_of_the_same_question(self):
        left = {"qid": "aq::mixed::qasper::docA::q1"}
        right = {"qid": "aq::bm25::qasper::docA::q1"}
        self.assertEqual(question_key(left), question_key(right))
        self.assertEqual(document_key(left), document_key(right))

    def test_question_key_prefers_an_explicit_question_id(self):
        row = {"qid": "aq::mixed::qasper::docA::q1", "question_id": "42"}
        self.assertEqual(question_key(row), "42")

    def test_document_key_falls_back_to_the_whole_qid(self):
        self.assertEqual(document_key({"qid": "short::qid"}), "short::qid")


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.left = {"q1": 1, "q2": 0, "q3": 1}
        self.right = {"q1": 0, "q2": 0, "q3": 0}
        self.clusters = {"q1": "d1", "q2": "d1", "q3": "d2"}

    def test_point_estimate_is_the_mean_paired_difference(self):
        point, low, high = paired_cluster_bootstrap(self.left, self.right, self.clusters,
                                                    repetitions=200)
        self.assertAlmostEqual(point, 2 / 3)
        self.assertLessEqual(low, point)
        self.assertGreaterEqual(high, point)

    def test_result_is_deterministic_for_a_fixed_seed(self):
        first = paired_cluster_bootstrap(self.left, self.right, self.clusters, repetitions=200)
        second = paired_cluster_bootstrap(self.left, self.right, self.clusters, repetitions=200)
        self.assertEqual(first, second)

    def test_empty_overlap_returns_zeroes(self):
        self.assertEqual(paired_cluster_bootstrap({"q1": 1}, {"q9": 0}, {"q1": "d1"}),
                         (0.0, 0.0, 0.0))

    def test_percentile_interpolates(self):
        self.assertEqual(percentile([0.0, 1.0], 0.5), 0.5)
        self.assertEqual(percentile([], 0.5), 0.0)


if __name__ == "__main__":
    unittest.main()
