"""Regression tests for split isolation and manifest integrity."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402


def doc_ids(rows):
    return {row["doc_id"] for row in rows}


class SplitIsolationTests(unittest.TestCase):
    def test_main80_dev_and_test_share_no_document(self):
        data = support.load_json(support.SPLITS / "eval_main80.json")
        self.assertEqual(doc_ids(data["dev"]) & doc_ids(data["test"]), set())

    def test_unanswerable_set_is_document_disjoint_from_main80(self):
        main = support.load_json(support.SPLITS / "eval_main80.json")
        unanswerable = support.load_json(support.SPLITS / "eval_unans40.json")
        main_docs = doc_ids(main["dev"]) | doc_ids(main["test"])
        self.assertEqual(doc_ids(unanswerable["questions"]) & main_docs, set())

    def test_fixed_qasper_slice_is_document_disjoint_from_the_expansion(self):
        fixed = support.load_json(support.SPLITS / "eval_qasper40.json")
        expanded = support.load_json(support.SPLITS / "eval_qasper_test1241.json")
        self.assertEqual(doc_ids(fixed["test"]) & doc_ids(expanded["test"]), set())


class ManifestIntegrityTests(unittest.TestCase):
    def test_qids_are_unique(self):
        for rel in ("raw/aq_expanded_200/aq_manifest_expanded.jsonl",
                    "reproducibility/aq_fixed_kimi/aq_manifest.jsonl",
                    "raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl"):
            rows = support.read_jsonl(support.RESULTS / rel)
            qids = [row["qid"] for row in rows]
            self.assertEqual(len(qids), len(set(qids)), rel)

    def test_expanded_manifest_is_paired_over_the_same_questions(self):
        rows = support.read_jsonl(support.RESULTS / "raw/aq_expanded_200/aq_manifest_expanded.jsonl")
        self.assertEqual(len(rows), 1000)
        by_config = {}
        for row in rows:
            key = f"{row['qid'].split('::')[3]}::{row.get('question_id') or row['qid'].rsplit('::', 1)[-1]}"
            by_config.setdefault(row["config"], set()).add(key)
        self.assertEqual(sorted(by_config), ["bm25", "direct", "mixed", "rrf", "zs_ce"])
        reference = by_config["bm25"]
        self.assertEqual(len(reference), 200)
        for config, keys in by_config.items():
            self.assertEqual(keys, reference, config)


if __name__ == "__main__":
    unittest.main()
