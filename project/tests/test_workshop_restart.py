"""A backup can diagnose repeatability but cannot replace a scored request."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support
from workshop_restart import compare


def answer(tokens, text=None):
    return {"prompt_tokens": tokens, "raw": '{"answer":"' + text + '"}' if text else '?',
            "gen_answer": text or "", "error": None if text else "invalid_json",
            "failed": text is None}


class RestartTests(unittest.TestCase):
    def setUp(self):
        self.old = {"requests": 5, "python": "3.9", "cann": "7", "torch_npu": "a", "model": "v1"}
        self.new = dict(self.old, python="3.11", cann="8", torch_npu="b")
        self.prefix = {"a": answer(5, "A"), "b": answer(4, "B"), "c": answer(3), "d": answer(2)}
        self.full = {"a": answer(5, "A1"), "b": answer(4), "c": answer(3, "C"),
                     "d": answer(2), "e": answer(1)}

    def test_directions_and_answer_changes_are_distinct(self):
        stats = compare(self.prefix, self.full, self.old, self.new)
        self.assertEqual(stats["requests"], 4)
        self.assertEqual(stats["raw_changed"], 3)
        for k in ("both_valid", "answer_changed_when_valid", "valid_to_failed",
                  "failed_to_valid", "both_failed"):
            self.assertEqual(stats[k], 1)

    def test_rejects_truncated_replays_and_nonprefix_subsets(self):
        for prev, full in ((self.prefix, self.prefix), (self.full, self.full),
                           ({"b": self.prefix["b"]}, self.full), ({}, self.full)):
            with self.assertRaises(ValueError):
                compare(prev, full, self.old, self.new)

    def test_rejects_drift_in_model_prompt_length_or_parse(self):
        with self.assertRaises(ValueError):
            compare(self.prefix, self.full, self.old, dict(self.new, model="v2"))
        for changed in (answer(6, "A"), dict(answer(5, "A"), failed=True)):
            with self.assertRaises(ValueError):
                compare(dict(self.prefix, a=changed), self.full, self.old, self.new)


if __name__ == "__main__":
    unittest.main()
