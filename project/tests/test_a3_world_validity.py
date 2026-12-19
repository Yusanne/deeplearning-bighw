"""Regression tests for the A3 counterfactual input-validity audit (s45).

The audit must keep rejecting worlds whose plus/swap contexts are identical
(no-op interventions) and worlds where the original answer is still supported
on another retained page.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

import lib_cf as L  # noqa: E402
import s45_audit_a3_world_validity as s45  # noqa: E402
from answer_labels import classify_answer  # noqa: E402

WORLDS = support.PROJECT / "archive/week1_pilot/results/worlds"
AUDIT = support.RESULTS / "review/a3_input_validity_audit.json"
ABLATION = support.RESULTS / "raw/ablation_a2_a3_a6/ablation_results.json"
EXPECTED_NOOP_QIDS = ["cfw1_004", "cfw1_006", "cfw1_008", "cfw1_009", "cfw1_012", "cfw1_018"]


def changed_pages(world):
    before, after = s45.page_map(world, "plus"), s45.page_map(world, "swap")
    return sorted(page for page in before.keys() | after.keys()
                  if before.get(page) != after.get(page))


class PageMapTests(unittest.TestCase):
    def test_identical_contexts_have_no_changed_page(self):
        world = {"worlds": {"plus": [{"page": 1, "text": "abc"}, {"page": 2, "text": "def"}],
                            "swap": [{"page": 1, "text": "abc"}, {"page": 2, "text": "def"}]}}
        self.assertEqual(changed_pages(world), [])

    def test_edited_page_is_detected(self):
        world = {"worlds": {"plus": [{"page": 1, "text": "abc"}],
                            "swap": [{"page": 1, "text": "xyz"}]}}
        self.assertEqual(changed_pages(world), [1])

    def test_added_and_removed_pages_are_detected(self):
        added = {"worlds": {"plus": [{"page": 1, "text": "abc"}],
                            "swap": [{"page": 1, "text": "abc"}, {"page": 2, "text": "new"}]}}
        removed = {"worlds": {"plus": [{"page": 1, "text": "abc"}, {"page": 2, "text": "old"}],
                              "swap": [{"page": 1, "text": "abc"}]}}
        self.assertEqual(changed_pages(added), [2])
        self.assertEqual(changed_pages(removed), [2])


class AnswerRemainsElsewhereTests(unittest.TestCase):
    def setUp(self):
        self.pages = {1: "the vendor is Acme Corporation",
                      2: "unrelated text",
                      3: "acme corporation appears again"}

    def test_retained_support_is_reported(self):
        self.assertEqual(s45.answer_remains_elsewhere("Acme Corporation", self.pages, 1), [3])

    def test_swapped_page_is_excluded(self):
        self.assertEqual(s45.answer_remains_elsewhere("Acme Corporation", self.pages, 3), [1])

    def test_short_answers_are_not_matched(self):
        # literal variants shorter than four normalized characters are ignored by design
        self.assertEqual(s45.answer_remains_elsewhere("36%", self.pages, 1), [])


class PublishedAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not AUDIT.exists() or not ABLATION.exists() or not WORLDS.exists():
            raise unittest.SkipTest("A3 audit inputs are missing")
        cls.audit = support.load_json(AUDIT)
        cls.ablation = support.load_json(ABLATION)
        cls.rows = {row["qid"]: row for row in cls.audit["rows"]}
        cls.old_by_qid = {row["qid"]: row for row in cls.ablation["a3"]["rows"]}
        cls.worlds = {path.stem: support.load_json(path) for path in sorted(WORLDS.glob("*.json"))}

    def test_world_count_matches_the_archive(self):
        self.assertEqual(self.audit["n_worlds"], len(self.worlds))
        self.assertEqual(set(self.rows), {world["qid"] for world in self.worlds.values()})

    def test_changed_pages_are_recomputed_from_the_world_files(self):
        for qid, world in self.worlds.items():
            self.assertEqual(changed_pages(world), self.rows[qid]["changed_pages"], qid)
            self.assertEqual(bool(changed_pages(world)),
                             self.rows[qid]["actual_context_changed"], qid)

    def test_retained_support_is_recomputed_from_the_world_files(self):
        for qid, world in self.worlds.items():
            result = self.old_by_qid.get(qid, {})
            category = classify_answer(result.get("plus_answer", ""))
            after = s45.page_map(world, "swap")
            expected = (s45.answer_remains_elsewhere(result.get("plus_answer", ""), after,
                                                     int(world.get("swap_page", -1)))
                        if category == "concrete_nonrefusal_output" else [])
            self.assertEqual(expected, self.rows[qid]["original_answer_in_other_swap_pages"], qid)

    def test_clean_candidate_requires_all_four_conditions(self):
        for qid, world in self.worlds.items():
            result = self.old_by_qid.get(qid, {})
            answer = result.get("plus_answer", "")
            unchanged = (L.norm(answer) == L.norm(result.get("swap_answer")) and bool(L.norm(answer)))
            expected = bool(world.get("swap", {}).get("valid_proxy")
                            and changed_pages(world)
                            and unchanged
                            and classify_answer(answer) == "concrete_nonrefusal_output"
                            and not self.rows[qid]["original_answer_in_other_swap_pages"])
            self.assertEqual(expected, self.rows[qid]["clean_persistent_conflict_candidate"], qid)

    def test_noop_worlds_are_never_clean_candidates(self):
        noop = sorted(qid for qid, row in self.rows.items()
                      if row["swap_valid_proxy"] and not row["actual_context_changed"])
        self.assertEqual(noop, EXPECTED_NOOP_QIDS)
        for qid in noop:
            self.assertFalse(self.rows[qid]["clean_persistent_conflict_candidate"], qid)

    def test_summary_counts_match_the_rows(self):
        rows = list(self.rows.values())
        flagged = [row for row in rows if row["swap_valid_proxy"]]
        persistent = [row for row in flagged if row["answer_unchanged"]]
        concrete = [row for row in persistent
                    if row["plus_answer_category"] == "concrete_nonrefusal_output"]
        self.assertEqual(self.audit["proxy_valid_n"], len(flagged))
        self.assertEqual(self.audit["proxy_valid_but_noop_n"],
                         sum(not row["actual_context_changed"] for row in flagged))
        self.assertEqual(self.audit["proxy_valid_and_changed_n"],
                         sum(row["actual_context_changed"] for row in flagged))
        self.assertEqual(self.audit["proxy_persistent_answer_n"], len(persistent))
        self.assertEqual(self.audit["persistent_concrete_answer_n"], len(concrete))
        self.assertEqual(self.audit["clean_persistent_conflict_candidate_n"],
                         sum(row["clean_persistent_conflict_candidate"] for row in rows))
        self.assertEqual(self.audit["clean_persistent_conflict_candidate_n"], 0)

    def test_published_a3_summary_agrees_with_the_audit(self):
        a3 = self.ablation["a3"]
        pairs = {
            "n": "n_worlds",
            "proxy_valid_n": "proxy_valid_n",
            "proxy_valid_but_noop_n": "proxy_valid_but_noop_n",
            "proxy_valid_and_changed_n": "proxy_valid_and_changed_n",
            "proxy_persistent_n": "proxy_persistent_answer_n",
            "proxy_persistent_noop_n": "persistent_noop_n",
            "persistent_refusal_n": "persistent_refusal_n",
            "persistent_concrete_answer_n": "persistent_concrete_answer_n",
            "persistent_concrete_noop_n": "persistent_concrete_noop_n",
            "clean_persistent_conflict_candidate_n": "clean_persistent_conflict_candidate_n",
        }
        for published_key, audit_key in pairs.items():
            self.assertEqual(a3[published_key], self.audit[audit_key], published_key)
        self.assertEqual([row["qid"] for row in a3["rows"]],
                         [row["qid"] for row in self.audit["rows"]])


if __name__ == "__main__":
    unittest.main()
