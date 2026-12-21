"""Regression tests for the result-artifact manifest builder."""
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

import zhang_build_artifact_manifest as manifest  # noqa: E402

MANIFEST_JSON = manifest.DEFAULT_OUTDIR / manifest.MANIFEST_JSON


class CategoryTests(unittest.TestCase):
    def test_categories(self):
        cases = {
            "results/tables/main_results.csv": "final_table",
            "results/final_main_results.csv": "final_table",
            "results/main_results.md": "final_table",
            "results/tables/main_qasper_test.tex": "final_table",
            "results/tables/unified_rows.csv": "per_question",
            "results/error_analysis/error_cases.csv": "per_question",
            "results/review/report_errata.md": "review_report",
            "results/error_analysis/error_analysis.json": "error_analysis",
            "results/raw/aq_expanded_200/aq_manifest_expanded.jsonl": "manifest",
            "results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl": "answer_stream",
            "results/raw/ablation_a2_a3_a6/raw/cfw1_001__plus__normal.json": "answer_stream",
            "results/raw/unanswerable_risk/raw/01_30a92215d6964316.json": "answer_stream",
            "results/raw/formal_mixed_mm_eval/reranker_eval.json": "result_json",
            "results/raw/aq_expanded_200/answer_quality_rescored/answer_quality.csv": "scoring_table",
            "results/raw/aq_expanded_200/answer_sentence_visibility.md": "scoring_table",
            "results/reproducibility/aq_fixed_kimi/answer_quality.csv": "scoring_table",
            "results/reproducibility/aq_fixed_kimi/answer_quality.md": "scoring_table",
            "results/raw/aq_expanded_200/README_HISTORICAL.md": "note",
            "results/raw/review_task_zhang.xlsx": "review_worksheet",
            "results/raw/audit_refresh/review_shortlist.csv": "review_worksheet",
            "results/raw/aq_gen.log": "log",
            "results/reproducibility/aq_fixed_kimi/README.md": "note",
        }
        for rel, expected in cases.items():
            self.assertEqual(manifest.categorize(rel), expected, rel)


class RuleTests(unittest.TestCase):
    def test_verified_commands_are_marked_offline_reproducible(self):
        item = manifest.lookup("results/raw/aq_expanded_200/answer_quality_rescored/answer_quality.md")
        self.assertEqual(item["command_source"], manifest.VERIFIED)
        self.assertEqual(item["offline"], "yes")

    def test_api_backed_artifacts_are_not_marked_offline(self):
        item = manifest.lookup("results/raw/ablation_a2_a3_a6/raw/cfw1_001__plus__normal.json")
        self.assertEqual(item["offline"], "no")
        self.assertIn("openai_api", item["requires"])

    def test_unregistered_paths_have_no_generator(self):
        self.assertIsNone(manifest.lookup("results/raw/unknown_artifact.json"))


class HashAndDiffTests(unittest.TestCase):
    def test_sha256_matches_the_reference_vector(self):
        self.assertEqual(manifest.sha256_hex(b"abc"),
                         "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_diff_reports_changes_additions_and_removals(self):
        old = {"artifacts": [{"path": "a", "sha256": "1", "bytes": 1, "git_blob_oid": "x",
                              "category": "log", "tracked": True},
                             {"path": "b", "sha256": "2", "bytes": 2, "git_blob_oid": "y",
                              "category": "log", "tracked": True}]}
        new = {"artifacts": [{"path": "a", "sha256": "9", "bytes": 1, "git_blob_oid": "x",
                              "category": "log", "tracked": True},
                             {"path": "c", "sha256": "3", "bytes": 3, "git_blob_oid": "z",
                              "category": "log", "tracked": True}]}
        problems = manifest.diff_payloads(old, new)
        self.assertEqual(len(problems), 3)
        self.assertTrue(any("changed sha256: a" in p for p in problems))
        self.assertTrue(any("missing now: b" in p for p in problems))
        self.assertTrue(any("new file: c" in p for p in problems))
        self.assertEqual(manifest.diff_payloads(new, new), [])


class BundleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.records = []
        for name in ("project/results/a.json", "project/README.md"):
            raw = name.encode()
            p = self.root / name
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_bytes(raw)
            self.records.append({"path": name, "bytes": len(raw), "sha256": manifest.sha256_hex(raw)})

    def test_export_order_does_not_change_the_package(self):
        first, second = self.root / "a.zip", self.root / "b.zip"
        manifest.write_bundle(first, self.records, self.root)
        manifest.write_bundle(second, reversed(self.records), self.root)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        with zipfile.ZipFile(first) as z:
            self.assertEqual(z.namelist(), ["project/README.md", "project/results/a.json"])
        with self.assertRaises(FileExistsError):
            manifest.write_bundle(first, self.records, self.root)

    def test_refuse_private_paths_changed_content_and_duplicate_entries(self):
        dest = self.root / "invalid.zip"
        for rel in ("../project/a", "project/../a", "project/data/pages/a", "project/models/a",
                    "project/results/.env", "project/results/raw/personal.xlsx", "project/work/a",
                    "project/results/a.pem"):
            with self.subTest(rel=rel), self.assertRaises(ValueError):
                manifest.write_bundle(dest, [dict(self.records[0], path=rel)], self.root)
        for records in ([dict(self.records[0], sha256="bad")], self.records*2):
            with self.assertRaises(ValueError):
                manifest.write_bundle(dest, records, self.root)
        self.assertFalse(dest.exists())

    def test_unchanged_manifest_does_not_authorize_sensitive_content(self):
        dest = self.root / "private.zip"
        for name, raw in (
                ("project/results/a.json", b'{"api_key": "' + b"q"*32 + b'"}'),
                ("project/results/b.log", b"Bearer " + b"t"*48),
                ("project/results/c.txt", b"sk-" + b"iah-" + b"z"*34),
                ("project/results/workshop/human/human_results.json", b"{}"),
                ("project/results/raw/review_task_pan.xlsx", b"updated workbook")):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            record = {"path": name, "bytes": len(raw), "sha256": manifest.sha256_hex(raw)}
            with self.subTest(name=name), self.assertRaises(ValueError) as caught:
                manifest.write_bundle(dest, [record], self.root)
            self.assertNotIn(raw.decode(), str(caught.exception))
            self.assertFalse(dest.exists())


class CommittedManifestTests(unittest.TestCase):
    def test_manifest_matches_the_current_artifacts(self):
        if not MANIFEST_JSON.exists():
            self.skipTest(f"missing {MANIFEST_JSON}")
        git = os.environ.get("MANIFEST_GIT", "git")
        try:
            current = manifest.build_payload(git)
        except RuntimeError as exc:
            self.skipTest(f"git cannot read the repository objects: {exc}")
        existing = support.load_json(MANIFEST_JSON)
        self.assertEqual(manifest.diff_payloads(existing, current), [])

    def test_manifest_does_not_list_itself(self):
        if not MANIFEST_JSON.exists():
            self.skipTest(f"missing {MANIFEST_JSON}")
        existing = support.load_json(MANIFEST_JSON)
        paths = {entry["path"] for entry in existing["artifacts"]}
        self.assertNotIn("project/results/reproducibility/artifact_manifest.json", paths)
        self.assertNotIn("project/results/reproducibility/artifact_manifest.md", paths)


if __name__ == "__main__":
    unittest.main()
