"""Offline recomputation tests: published scoring artifacts must be reproducible.

Every case here reads only committed inputs, calls no model API and writes into
a temporary directory.  A failure means either the published artifact or the
scoring code changed, and the difference has to be explained before any number
is quoted again.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

RAW = support.RESULTS / "raw"
FIXED = support.RESULTS / "reproducibility/aq_fixed_kimi"
EXPANDED = RAW / "aq_expanded_200"
MERGED = RAW / "aq_expanded_200_qwen3_e2e/merged"
CONTROLS = RAW / "aq_expanded_200_qwen3_e2e/matched_controls/merged"


class OfflineRecomputeTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def assert_same(self, produced, published):
        self.assertTrue(Path(produced).exists(), f"missing output {produced}")
        self.assertTrue(Path(published).exists(), f"missing published artifact {published}")
        self.assertEqual(support.read_text(produced), support.read_text(published),
                         f"{produced} differs from {published}")

    def score_quality(self, manifest, answers, published_dir, names):
        outdir = self.out / "aq"
        support.run_script("s36_score_answer_quality.py", manifest, answers, outdir)
        for name in names:
            self.assert_same(outdir / name, published_dir / name)

    def linkage(self, manifest, answers, published_dir):
        outdir = self.out / "linkage"
        outdir.mkdir()
        target = outdir / "answer_retrieval_linkage.md"
        support.run_script("s38_answer_retrieval_linkage.py", manifest, answers, target)
        for name in ("answer_retrieval_linkage.md", "answer_retrieval_linkage.csv",
                     "answer_retrieval_linkage_paired.csv"):
            self.assert_same(outdir / name, published_dir / name)

    def qwen3_paired(self, manifest, answers, published_dir):
        outdir = self.out / "qwen3_paired"
        support.run_script("s51_qwen3_e2e_paired_analysis.py", manifest, answers, outdir,
                           "--bootstrap", 2000)
        for name in ("qwen3_e2e_paired.md", "qwen3_e2e_paired.csv", "qwen3_e2e_summary.csv"):
            self.assert_same(outdir / name, published_dir / name)


class FixedKimiSliceTests(OfflineRecomputeTestCase):
    def test_conservative_integer_sensitivity(self):
        support.run_script("s36_score_answer_quality.py", FIXED / "aq_manifest.jsonl",
                           FIXED / "aq_answers_kimi_cached.jsonl", self.out, "--single-integer")
        for name in ("answer_quality.csv", "answer_quality.md"):
            self.assert_same(self.out / name, support.RESULTS / "workshop/scoring" / name)

    def test_archived_scoring_is_reproducible(self):
        self.score_quality(FIXED / "aq_manifest.jsonl", FIXED / "aq_answers_kimi_cached.jsonl",
                           FIXED, ("answer_quality.md", "answer_quality.csv"))

    def test_rescored_copy_matches_the_same_run(self):
        self.score_quality(FIXED / "aq_manifest.jsonl", FIXED / "aq_answers_kimi_cached.jsonl",
                           RAW / "aq_fixed_kimi_rescored",
                           ("answer_quality.md", "answer_quality.csv"))


class Expanded200Tests(OfflineRecomputeTestCase):
    def test_answer_quality_is_reproducible(self):
        self.score_quality(EXPANDED / "aq_manifest_expanded.jsonl",
                           EXPANDED / "aqx_answers_qwen7b.jsonl",
                           EXPANDED / "answer_quality_rescored",
                           ("answer_quality.md", "answer_quality.csv",
                            "answer_quality_by_stratum.csv"))

    def test_retrieval_linkage_is_reproducible(self):
        outdir = self.out / "linkage"
        outdir.mkdir()
        target = outdir / "answer_retrieval_linkage_rescored.md"
        support.run_script("s38_answer_retrieval_linkage.py",
                           EXPANDED / "aq_manifest_expanded.jsonl",
                           EXPANDED / "aqx_answers_qwen7b.jsonl", target)
        for name in ("answer_retrieval_linkage_rescored.md",
                     "answer_retrieval_linkage_rescored.csv",
                     "answer_retrieval_linkage_rescored_paired.csv"):
            self.assert_same(outdir / name, EXPANDED / name)

    def test_answer_sentence_visibility_is_reproducible(self):
        target = self.out / "answer_sentence_visibility.md"
        support.run_script("s48_answer_sentence_visibility.py",
                           EXPANDED / "aq_manifest_expanded.jsonl",
                           EXPANDED / "aqx_answers_qwen7b.jsonl", target)
        self.assert_same(target, EXPANDED / "answer_sentence_visibility.md")


class Qwen3MergedBundleTests(OfflineRecomputeTestCase):
    def test_answer_quality_is_reproducible(self):
        self.score_quality(MERGED / "aq_manifest_merged.jsonl", MERGED / "aq_answers_merged.jsonl",
                           MERGED / "answer_quality",
                           ("answer_quality.md", "answer_quality.csv",
                            "answer_quality_by_stratum.csv"))

    def test_retrieval_linkage_is_reproducible(self):
        self.linkage(MERGED / "aq_manifest_merged.jsonl", MERGED / "aq_answers_merged.jsonl",
                     MERGED)

    def test_paired_analysis_is_reproducible(self):
        self.qwen3_paired(MERGED / "aq_manifest_merged.jsonl", MERGED / "aq_answers_merged.jsonl",
                          MERGED / "qwen3_paired")


class MatchedControlsBundleTests(OfflineRecomputeTestCase):
    def test_answer_quality_is_reproducible(self):
        self.score_quality(CONTROLS / "aq_manifest_merged.jsonl",
                           CONTROLS / "aq_answers_merged.jsonl",
                           CONTROLS / "answer_quality",
                           ("answer_quality.md", "answer_quality.csv",
                            "answer_quality_by_stratum.csv"))

    def test_retrieval_linkage_is_reproducible(self):
        self.linkage(CONTROLS / "aq_manifest_merged.jsonl",
                     CONTROLS / "aq_answers_merged.jsonl", CONTROLS)

    def test_paired_analysis_is_reproducible(self):
        self.qwen3_paired(CONTROLS / "aq_manifest_merged.jsonl",
                          CONTROLS / "aq_answers_merged.jsonl", CONTROLS / "qwen3_paired")


if __name__ == "__main__":
    unittest.main()
