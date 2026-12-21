"""Small training invariants. No model downloads, checkpoint inference or optimization."""
import argparse
from collections import Counter
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support
import lib_cf
import reranker_core as core
import s5_build_train_pairs as page_pairs
import workshop_train as driver
from workshop_common import CFG, load, save_lines, sha256
from workshop_rank import descending


def setUpModule():
    original = Path.cwd()
    unittest.addModuleCleanup(os.chdir, original)
    os.chdir(support.PROJECT)


class GoldTests(unittest.TestCase):
    def test_question_indices_and_pdf_page_numbers_differ(self):
        p = {0: "wrong", 1: "gold"}
        row = {"evidence_pages": [1]}
        with patch.object(lib_cf, "GOLD_BASE_MODE", "strict1"):
            self.assertEqual(core.gold_indices(p, row, True)[0], [1])
            self.assertEqual(core.gold_indices(p, row, False)[0], [0])

    def test_invalid_gold_does_not_search_answer(self):
        row = {"evidence_pages": [8], "answer": "gold"}
        self.assertEqual(core.gold_indices({0: "gold"}, row, False), ([], "missing-official"))
        self.assertEqual(core.hit_metrics([0], []), (0, 0, 0))

    def test_strict_labels_require_every_page(self):
        self.assertEqual(page_pairs.strict_pages("[2, 1, 1]", [0, 1]), [0, 1])
        for bad in ("[0]", "[1, 4]", "[3.0]", "x", "[]"):
            with self.subTest(bad=bad):
                self.assertEqual(page_pairs.strict_pages(bad, [0, 1]), [])

    def test_rank_ties_keep_input_order(self):
        self.assertEqual(descending([4, 3, 2], [1., 1., 2.]), [2, 4, 3])
        with self.assertRaises(ValueError):
            descending([1, 2], [1.])

    def test_frame_preserves_segments_and_truncates_only_text(self):
        captured = {}
        def tokenizer(pairs, **kwargs):
            captured.update(pairs=pairs, **kwargs)
            return {"token_type_ids": [0, 1]}
        result = core.encode_pairs(tokenizer, [(core.query("q"), "a"*5000)], 512)
        self.assertEqual(result["token_type_ids"], [0, 1])
        self.assertEqual(captured["pairs"], [("Question: q\nAnswer: [NO_ANSWER]", "a"*3500)])
        self.assertEqual(captured["max_length"], 512)
        self.assertTrue(captured["truncation"])

    def test_joined_strict_training_has_no_known_document_overlap(self):
        audit = load("results/workshop/data/strict_labels.json")
        self.assertEqual(audit["exact_set"], audit["questions"])
        self.assertEqual(audit["positive"], audit["positive_strict1_overlap"])
        self.assertEqual(audit["negative_strict1_overlap"], 0)
        self.assertFalse(any(audit["overlapping_documents"].values()))
        self.assertGreater(load("results/workshop/data/historical_labels.json")["negative_strict1_overlap"], 0)

    def test_driver_pins_ascend_and_plan_hash(self):
        runtime = driver.execution()
        self.assertEqual(runtime["backend"], "npu")
        self.assertEqual(runtime["protocol_sha256"], sha256(CFG))
        with patch.object(driver, "digest", return_value="altered"):
            with self.assertRaises(ValueError):
                driver.execution()

    def test_driver_refuses_drift_before_launch(self):
        with patch.object(driver.subprocess, "run") as launch, patch.object(driver, "digest", return_value="bad"):
            with self.assertRaises(ValueError):
                driver.train(load(CFG), "mixed_strict", 2024201433, 1)
            launch.assert_not_called()


@unittest.skipUnless(importlib.util.find_spec("torch"), "The formal training module requires PyTorch")
class TrainingRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import s16_train_formal
        cls.train = s16_train_formal

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "pairs.jsonl"
        self.rows = [dict(qid="q", doc_id="d", page=i, page_text="document " + str(i),
                          question="q", label=int(i == 0), gold_answer="secret") for i in range(3)]
        save_lines(self.path, self.rows)

    def test_answer_slot_deduplication(self):
        save_lines(self.path, self.rows*2)
        data, counts, n = self.train.load_pairs(self.path, answer_slots=("none",))
        self.assertEqual((len(data), counts, n), (3, Counter(none=3), 1))
        self.assertTrue(all("secret" not in r["query"] for r in data))
        self.assertEqual(data[0]["query"], core.query("q"))

    def test_missing_slot_does_not_silently_shrink_training(self):
        with self.assertRaises(FileNotFoundError):
            self.train.load_pairs(self.path, answer_slots=("none", "gen"))
        for slots in ((), ("none", "none"), ("mystery",)):
            with self.assertRaises(ValueError):
                self.train.load_pairs(self.path, answer_slots=slots)

    def test_conflicting_or_degenerate_labels_are_rejected(self):
        for rows in (self.rows[1:], [self.rows[0]], self.rows + [dict(self.rows[0], label=0)],
                     [dict(self.rows[0], label=-1), *self.rows[1:]]):
            save_lines(self.path, rows)
            with self.assertRaises(ValueError):
                self.train.load_pairs(self.path, answer_slots=("none",))

    def test_matched_replay_is_exact_and_reproducible(self):
        args = argparse.Namespace(slots="none", pairs=self.path, gen=None, manifest=None, source_filter="",
                                  max_questions=0, extra_qasper=2, seed=14, expected_rows=5)
        a, count, info = self.train.training_rows(args)
        self.assertEqual((len(a), count, info["examples"]), (5, 3, 5))
        self.assertEqual(a, self.train.training_rows(args)[0])
        args.expected_rows = 6
        with self.assertRaises(ValueError):
            self.train.training_rows(args)

    def test_identical_base_batches_and_update_budget(self):
        base = [i % 511 + 1 for i in range(20306)]
        def make(tail):
            return self.train.batches_for_epoch(base+tail, len(base), 32, 314159)
        left, right = make([1]*231), make(list(range(231)))
        self.assertEqual(len(left), 643)
        for stream in (left, right):
            self.assertEqual(sorted(i for b in stream for i in b), list(range(20537)))
            self.assertFalse(any(min(b) < len(base) <= max(b) for b in stream))
        self.assertEqual([b for b in left if b[0] < len(base)], [b for b in right if b[0] < len(base)])

    def test_checkpoint_contains_plain_cpu_tensors(self):
        import torch
        obj = {"nested": [torch.tensor([2.], requires_grad=True), ("text", 1)]}
        output = self.path.with_suffix(".pt")
        self.train.atomic_save(self.train.cpu_copy(obj), output)
        value = torch.load(output, map_location="cpu", weights_only=True)["nested"]
        self.assertEqual(value[0].item(), 2.)
        self.assertFalse(value[0].requires_grad)
        self.assertEqual(value[1], ("text", 1))
        self.assertFalse(output.with_suffix(".tmp").exists())

    def test_answer_training_assignment_is_by_question_and_complemented(self):
        data = [{"question_key": q} for q in ("a", "a", "b", "c", "c", "d")]
        first, last = self.train.slot_schedule(data, seed=7)
        self.assertEqual(first[0], first[1])
        self.assertEqual(first[3], first[4])
        self.assertEqual(sum(first[i] for i in (0, 2, 3, 5)), 2)
        self.assertTrue(all(a != b for a, b in zip(first, last)))

    def test_mask_selects_all_fields_of_one_view(self):
        import torch
        enc = {"input_ids": torch.tensor([[1, 2, 3], [4, 5, 6]]),
               "token_type_ids": torch.tensor([[0, 1, 1], [0, 0, 1]])}
        alt = {k: x + 7 for k, x in enc.items()}
        mask = torch.tensor([[True], [False]])
        result = self.train.select_view(enc, alt, [1, 0], 2, mask, "cpu")
        self.assertEqual(result["input_ids"].tolist(), [[11, 12], [1, 2]])
        self.assertEqual(result["token_type_ids"].tolist(), [[7, 7], [0, 1]])
        plain = self.train.select_view(enc, None, [1, 0], 2, None, "cpu")
        self.assertEqual(plain["input_ids"].tolist(), [[4, 5], [1, 2]])

    def test_repeated_generation_ids_cannot_hide_a_failure(self):
        ledger = self.path.with_name("pred.jsonl")
        definitions = self.path.with_name("inputs.jsonl")
        save_lines(ledger, [{"qid": "q", "failed": True}, {"qid": "q", "gen_answer": "retry"}])
        save_lines(definitions, [self.rows[0]])
        with self.assertRaises(ValueError):
            self.train.load_generated(ledger, definitions)


if __name__ == "__main__":
    unittest.main()
