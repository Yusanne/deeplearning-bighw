"""Decision-level tests for paired inference, prompt controls and data integrity."""
from contextlib import closing
import itertools
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support
import s46_embed_qwen3 as dense
import workshop_answers as A
from workshop_budget import balanced, failure_bounds
from workshop_changes import path_changes
from workshop_common import content_id, index, load, save_lines, stream
from workshop_controls import blocks
from workshop_dashboard import chart, evidence_card
import workshop_data as data
import workshop_generate as generator
import workshop_human as human
import workshop_intervention as intervention
import workshop_metrics as metrics
from workshop_portability import compare_dense, stable_sparse
from workshop_reader_inputs import cohort, make_requests, ORIGINAL
from workshop_replication import effect_vectors
from workshop_sensitivity import contrasts, influence
from workshop_slots import omit_seed
from workshop_tables import ceiling, coverage_at_five
from workshop_stats import Clusters, paired_sign_flip
from workshop_trained_reader import normalized
from workshop_verify import validate_references


def setUpModule():
    unittest.addModuleCleanup(os.chdir, Path.cwd())
    os.chdir(support.PROJECT)


class StatisticalTests(unittest.TestCase):
    def test_shared_failed_output_cancels_even_when_its_score_is_unknown(self):
        # Only rows two and three have one unconstrained score each.
        result = failure_bounds([1, 0, .5, 0], [.5, .5, 0, 0],
                                [0, 1, 0, 1], [0, 0, 1, 1], [0, 0, 0, 1])
        self.assertEqual(result, {"complete": 1, "shared_failure": 1,
                                  "minimum": -.125, "maximum": .375})
        both = failure_bounds([0], [0], [1], [1], [0])
        self.assertEqual((both["minimum"], both["maximum"]), (-1, 1))

    def test_failure_bounds_reject_inconsistent_or_unpaired_inputs(self):
        for args in (([.4], [0], [1], [0], [0]), ([0], [0], [0], [1], [1]),
                     ([.3], [.9], [0], [0], [1]), ([0], [], [0], [0], [0]),
                     ([], [], [], [], []), ([float("nan")], [0], [0], [0], [0])):
            with self.subTest(args=args), self.assertRaises(ValueError):
                failure_bounds(*args)

    def test_reference_alignment_skips_unanswerable_and_respects_token_boundaries(self):
        refs = {"q": [{"type": "none", "answer": "Unanswerable"},
                      {"type": "extractive", "answer": "A, B"}]}
        validate_references([{"question_id": "q", "answer": "a b"}], refs)
        with self.assertRaises(ValueError):
            validate_references([{"question_id": "q", "answer": "ab"}], refs)
        with self.assertRaises(ValueError):
            validate_references([{"question_id": "q", "answer": "a b"}], {"q": refs["q"][:1]})

    def test_examples_exclude_review_sample_invalid_and_select_lower_median(self):
        def row(f1, valid=1):
            return {"scores": {"bm25": [1]+[0]*(len(A.FIELDS)-1),
                               "mixed": [valid]+[0]*(len(A.FIELDS)-2)+[f1]}}
        rows = {"y": row(.9), "x": row(.9), "a": row(.1), "b": row(.2), "c": row(.4),
                "d": row(.35, 0)}
        self.assertEqual(metrics.examples(rows, {"b"}), {"mixed": (4, "c")})
        self.assertEqual(metrics.examples({"y": rows["y"], "x": rows["x"]}, set()), {"mixed": (2, "x")})
        text = metrics.literal("<a>\n|x| [link](page)")
        self.assertFalse(any(x in text for x in ("<", "|", "[", "\n")))

    def test_seed_omission_removes_an_entire_pair(self):
        scores = [[-.06, 0.], [.01, .3], [-.01, .5]]
        self.assertEqual(omit_seed([7, 8, 9], scores),
                         {"7": [0., .4], "8": [-.035, .25], "9": [-.025, .15]})
        for ids in ([7], [7, 8, 8], [7, 8]):
            with self.assertRaises(ValueError):
                omit_seed(ids, scores)

    def test_metric_shift_recovers_both_paths_and_refusal_change(self):
        changes = metrics.decompose(np.array([[0., .2, .4, .8, .9], [0., -.2, -.4, -.8, -.9]]))
        for name, expected in (("references", .3), ("scoring", .5), ("refusal", .1),
                               ("interaction", .2), ("total_change", .9)):
            np.testing.assert_allclose(changes[name], [expected, -expected])

    def test_metric_direction_matrix_preserves_ties_and_reversals(self):
        self.assertEqual(metrics.directions([-1, 1, 0, 0, 1, 0], [.7, -.8, .3, 1e-14, 0, -.5]),
                         [[0, 0, 1], [1, 1, 1], [1, 1, 0]])
        for first, second in (([1], [0, 1]), ([], []), ([0], [np.nan])):
            with self.assertRaises(ValueError):
                metrics.directions(first, second)

    def test_metric_max_cannot_decrease_after_adding_references(self):
        row = [0]*len(A.FIELDS)
        row[A.FIELDS.index("lenient")] = 1
        with self.assertRaises(ValueError):
            metrics.values([{"scores": {"x": row}}], "x")

    def test_multi_evidence_uses_all_gold_and_only_the_first_five(self):
        order = [1, 2, 3, 4, 5, 6]
        self.assertEqual(coverage_at_five(order, [1, 6]), (1, .5, 0))
        self.assertEqual(coverage_at_five(order, [1, 2, 2]), (1, 1., 1))
        self.assertEqual(coverage_at_five(order, [7, 8]), (0, 0., 0))
        self.assertEqual(coverage_at_five(order, order), (1, 5/6, 0))
        for ranks, gold in ((order, []), ([1, 1], [1, 2])):
            with self.assertRaises(ValueError):
                coverage_at_five(ranks, gold)

    def test_evidence_upper_bound_partitions_questions_once(self):
        def row(gold, indexed, pool):
            return {"gold": gold, "indexed_gold": indexed, "pool": pool}
        rows = [row(list(range(6)), [], []), row([1, 2], [1], [1, 3]),
                row([1, 2], [1, 2], [2, 3]), row([1, 2], [1, 2], [2, 1])]
        self.assertEqual(ceiling(rows, "pool"),
                         dict(over_five=1, unindexed=1, outside_pool=1, feasible=1))
        with self.assertRaises(ValueError):
            ceiling([row([1, 2], [1], [1, 2])], "pool")

    @staticmethod
    def change_row(f1=0, answered=1, valid=1):
        return [valid, answered, valid-answered] + [None]*(len(A.FIELDS)-4) + [f1]

    def test_path_cancellation_is_not_zero_absolute_change(self):
        row = self.change_row
        # Both order comparisons change in opposite directions on the first question.
        scores = [[row(0), row(1), row(1), row(0)], [row(.5)]*4]
        stats = path_changes(scores, [list("abcd"), list("eeee")],
                             Clusters(["paper", "paper"], draws=25))["order"]
        self.assertEqual(stats["net"], 0)
        self.assertEqual(stats["mean_absolute_change"], [.5, .5, .5])
        self.assertEqual([stats[k] for k in ("gains", "losses", "ties", "different_inputs")], [1, 1, 2, 2])
        self.assertEqual(stats["questions_with_score_change"], 1)

    def test_path_contributions_keep_failures_and_nonzero_refusal_scores(self):
        row = self.change_row
        scores = [[row(.1, 0), row(1), row(0, 0, 0), row(.7)],
                  [row(.6), row(0, 0), row(.1, 0), row(.1, 0)]]
        both = path_changes(scores, [list("abcd"), list("efgh")], Clusters(["p", "q"], draws=50))
        changes = both["order"]["transitions"]
        self.assertEqual(changes["started"], {"pairs": 1, "contribution": .225})
        self.assertEqual(changes["stopped"]["contribution"], -.15)
        self.assertEqual(changes["invalid"]["contribution"], .175)
        self.assertEqual(changes["both_refused"]["pairs"], 1)
        for values in both.values():
            self.assertAlmostEqual(values["net"], sum(a["contribution"] for a in values["transitions"].values()))
        self.assertAlmostEqual(both["membership"]["net"] + both["order"]["net"], .05)

    def test_inconsistent_request_status_or_score_rejected(self):
        row, boot = self.change_row, Clusters(["doc"], draws=3)
        for bad, req in [(row(1), "aabc"), (row(0, 1, 0), "abcd"), (row(.2, 0, 0), "abcd"),
                         (row(np.nan), "abcd"), (row(.1), "abc")]:
            with self.assertRaises(ValueError):
                path_changes([[row(), bad, row(), row()]], [list(req)], boot)

    def test_cluster_draws_keep_whole_documents_and_question_weights(self):
        docs = ["p", "p", "q"]
        interval = Clusters(docs, seed=4, draws=1000).intervals([0, 0, 1])
        self.assertEqual(interval, [[.333333, 0., 1.]])
        z = Clusters(docs, draws=15)
        self.assertTrue(np.allclose(z.weights @ z.counts, 1))

    def test_paired_linear_combinations(self):
        rows = np.arange(10, dtype=float)
        z = Clusters(list("aabbccddee"), draws=133)
        result = z.intervals(np.column_stack((rows, -rows)))
        self.assertEqual(result[0][1], -result[1][2])
        self.assertEqual(result[0][2], -result[1][1])
        self.assertEqual(z.intervals(rows-rows), [[0., 0., 0.]])

    def test_misaligned_or_invalid_rows_rejected(self):
        for bad in ([1], [np.nan, 0], [1, np.inf]):
            with self.assertRaises(ValueError):
                Clusters(["a", "b"], draws=10).intervals(bad)
        with self.assertRaises(ValueError):
            Clusters([], draws=5)

    def test_exact_sign_flip_matches_enumeration_including_ties(self):
        vals = [1, 1, -1, 1, 0, 2, 1]
        docs = list("aabbcde")
        totals = [2, 0, 0, 2, 1]
        exact = sum(abs(np.dot(totals, s)) >= abs(sum(vals))
                    for s in itertools.product((-1, 1), repeat=5))/32
        got = paired_sign_flip(vals, docs)
        self.assertEqual(got["p_two_sided"], exact)
        self.assertEqual(got["nonzero_documents"], 3)
        self.assertEqual(paired_sign_flip([0], ["d"])["p_two_sided"], 1)
        with self.assertRaises(ValueError):
            paired_sign_flip([.5], ["d"])

    def test_factor_decomposition_recovers_additive_and_interaction_terms(self):
        effects = A.coefficient_effects(dict(zip(A.CELLS, [1., 3., 4., 10.])))
        self.assertEqual(effects, {"membership": 5., "order": 4., "interaction": 4.})
        no_order = A.coefficient_effects(dict(zip(A.CELLS, [0., 0., 1., 1.])))
        self.assertEqual(no_order, {"membership": 1., "order": 0., "interaction": 0.})

    def test_invalid_output_bounds(self):
        def row(valid, f1):
            return [valid] + [0]*(len(A.FIELDS)-2) + [f1]
        bundle = {"fields": A.FIELDS, "rows": [
            {"qid": "q1", "scores": {"annotated": row(1, .8), "control": row(0, 0), "background": row(1, 0)}},
            {"qid": "q2", "scores": {"annotated": row(1, .6), "control": row(1, .2), "background": row(1, 0)}}]}
        _, stats = effect_vectors(bundle, ["q1", "q2"], "intervention")
        self.assertEqual(stats["sensitivity"]["annotated - control"],
                         {"complete_pairs": 1, "complete_difference": .4, "invalid_score_bounds": [.1, .6]})

    def test_paper_influence_and_unequal_sizes(self):
        self.assertEqual(influence([1., .2, -.2], ["x", "x", "y"]),
                         {"paper_mean": .2, "omit_one_paper": [-.2, .6]})
        for y, papers in (([.3], ["x"]), ([.1], ["x", "y"]), ([np.inf, 1], ["x", "y"])):
            with self.assertRaises(ValueError):
                influence(y, papers)

    def test_direct_contrast_equals_difference_in_contributions(self):
        scores = {name: [1] + [0]*(len(A.FIELDS)-2) + [f1] for name, f1 in
                  zip(A.CELLS + ["zero", "qwen3"], [.1, .7, .2, .8, .3, .6])}
        bundle = {"fields": A.FIELDS, "rows": [{"qid": "a", "scores": scores}]}
        out = contrasts(bundle, ["a"], "validation")
        self.assertAlmostEqual(out["membership - order"][0], -.5)
        self.assertAlmostEqual(out["membership"][0] - out["order"][0], -.5)


class ControlTests(unittest.TestCase):
    def test_native_extraction_requires_both_hashes_and_preserves_alternate(self):
        with tempfile.TemporaryDirectory() as td:
            path, backup = Path(td)/"doc.json", Path(td)/"native"
            path.write_text('{"1": "2024"}', encoding="utf-8")
            digest = data.sha256(path)
            native = '{"1": "202 4"}'
            path.write_text(native, encoding="utf-8")
            spec = {"page_index": 1, "character_offset": 3, "alternate_sha256": data.sha256(path)}
            for end, bad in ((digest, dict(spec, character_offset=1)),
                             (digest, dict(spec, alternate_sha256="wrong")), ("wrong", spec)):
                with self.assertRaises(ValueError):
                    data.restore_known_spacing(path, end, bad, backup)
                self.assertEqual(path.read_text(), native)
                self.assertFalse(backup.exists())
            data.restore_known_spacing(path, digest, spec, backup)
            self.assertEqual((backup / path.name).read_text(), native)
            self.assertEqual(data.sha256(path), digest)

    def test_character_match_keeps_common_prefix_and_both_set_orders(self):
        pages = {11: "x"*8, 9: "y"*2, 10: "z"*7, 4: "w"*4, 2: "v"*6}
        orders = dict(zip(A.CELLS, [[11, 9, 10], [9, 10, 11], [10, 2, 4], [4, 10, 2]]))
        views, lengths, before = balanced(pages, orders, 7)
        self.assertEqual(lengths, [2, 6, 7])
        self.assertEqual(before, {"bm25": 16, "mixed": 17})
        self.assertEqual(len(set(map(len, views.values()))), 1)
        for text in views.values():
            self.assertIn("z"*7, text)
            self.assertNotIn("Paragraph 10", text)
        self.assertEqual(views["bm25"], "[Paragraph 1]\nxxxxxx\n\n[Paragraph 2]\nyy\n\n[Paragraph 3]\nzzzzzzz")
        self.assertTrue(views["mixed"].startswith("[Paragraph 1]\nww\n"))
        self.assertTrue(views["mixed_by_bm25"].endswith("[Paragraph 3]\nww"))

    def test_character_match_handles_identical_sets_and_rejects_misalignment(self):
        pages = {0: "first", 1: "second"}
        orders = {k: [0, 1] for k in A.CELLS}
        texts, sizes, _ = balanced(pages, orders, 5)
        self.assertEqual(sizes, [5, 5])
        self.assertEqual(len(set(texts.values())), 1)
        for bad in ([1], [0, 0], [0, 2]):
            with self.assertRaises(ValueError):
                balanced(pages, dict(orders, mixed_by_bm25=bad), 5)

    def test_control_keeps_slot_and_all_three_background_passages(self):
        text = {i: str(i)*n for i, n in enumerate([91, 65, 100, 108, 117])}
        why, pair = intervention.select(text, list(text), [2], load(intervention.PROTOCOL))
        self.assertEqual(why, "eligible")
        self.assertEqual(pair["orders"], {"annotated": [0, 1, 2, 4], "control": [0, 1, 3, 4],
                                           "background": [0, 1, 4]})
        self.assertEqual(pair["slot"], 2)
        self.assertEqual(pair["length_ratio"], 1.08)

    def test_rejects_noop_duplicate_truncation_and_multiple_gold(self):
        spec = load(intervention.PROTOCOL)
        pages = {i: "same" for i in range(5)}
        self.assertEqual(intervention.select(pages, list(pages), [1], spec)[0], "no_close_control")
        self.assertIsNone(intervention.select(pages, [1]*5, [1], spec)[1])
        self.assertIsNone(intervention.select(pages, list(pages), [1, 2], spec)[1])
        pages[1] = "a"*(spec["chars_per_paragraph"]+1)
        self.assertIsNone(intervention.select(pages, list(pages), [1], spec)[1])

    def test_noop_control_does_not_duplicate_requests(self):
        q = {"id": {"doc_id": "p", "question": "Q", "answer": "secret"}}
        orders = {"id": {name: [1, 2, 3, 4, 5] for name in A.CELLS}}
        with patch("workshop_reader_inputs.L.load_pages", return_value={i: "a"*56 for i in range(1, 7)}):
            prompts, records = make_requests(q, orders, A.CELLS)
            self.assertEqual(len(prompts), 1)
            self.assertEqual(len(records), 4)
            self.assertNotIn("secret", str(prompts))
            orders["id"]["mixed_by_bm25"] = [1, 2, 3, 4, 6]
            with self.assertRaises(ValueError):
                make_requests(q, orders, A.CELLS)

    def test_papers_disjoint_from_the_historical_reader_cohort(self):
        old_papers = {r["qid"].split("::")[3] for r in stream(ORIGINAL)}
        new = cohort()
        new_papers = {r["doc_id"] for r in new.values()}
        self.assertEqual((len(new), len(old_papers), len(new_papers)), (657, 161, 244))
        self.assertFalse(new_papers & old_papers)

    def test_index_rejects_duplicate_and_empty_ids(self):
        for rows in ([], [{"qid": ""}], [{"qid": "a"}, {"qid": "a"}]):
            with self.assertRaises(ValueError):
                index(rows)

    def test_stable_ties_and_original_block_boundaries(self):
        pages = {i: "word "*20 for i in [6, 0, 3, 1]}
        self.assertEqual(stable_sparse(pages, "missing"), ([0, 1, 3, 6],)*3)
        self.assertEqual(blocks([6, 1], [0, 1, 3, 5, 6], 3), {2: [6], 0: [0, 1]})
        with self.assertRaises(ValueError):
            blocks([3], [0, 1], 3)

    def test_request_schema_rejects_metadata_and_content_drift(self):
        good = {"qid": content_id("q", "c"), "question": "q", "context_text": "c"}
        with tempfile.TemporaryDirectory() as td:
            file = Path(td) / "inputs.jsonl"
            save_lines(file, [good])
            self.assertEqual(generator.check_requests(file), {good["qid"]: good})
            for bad in (dict(good, gold="x"), dict(good, question="new"), dict(good, context_text="")):
                save_lines(file, [bad])
                with self.assertRaises(ValueError):
                    generator.check_requests(file)

    def test_batch_tail_and_generation_failures(self):
        tokens = {"x": {"input_ids": [1]*11}, "y": {"input_ids": [2]*10}, "z": {"input_ids": [3]}}
        self.assertEqual(list(generator.group_ids(tokens, 2, 200)), [["x"], ["y", "z"]])
        self.assertEqual(generator.parse('{"answer":false}'), ("no", None))
        self.assertEqual(generator.parse('{"answer":0}'), ("0", None))
        for bad in ("", "plain text", "[]", '{"answer":null}', '{"answer":"   "}'):
            self.assertTrue(generator.parse(bad)[1])
        self.assertNotEqual(normalized("-3.7"), normalized("37"))
        self.assertNotEqual(normalized("-3.7"), normalized("3.7"))


class ViewerTests(unittest.TestCase):
    def test_coverage_card_checks_total_and_order_of_measures(self):
        counts = dict(over_five=3, unindexed=1, outside_pool=3, feasible=3)
        methods = ["bm25", "zero", "mixed", "qwen3", "qasper_matched", "mixed_strict"]
        data = {"n": 10, "documents": 5, "ceilings": {"rrf": counts, "qwen_hybrid": counts},
                "means": {k: [.7, .5, .2] for k in methods}}
        html = evidence_card(data)
        self.assertEqual(html.count("--full:20.0000%;--any:70.0000%"), len(methods))
        with self.assertRaises(ValueError):
            evidence_card(dict(data, n=9))
        data["means"]["mixed"] = [.3, .5, .2]
        with self.assertRaises(ValueError):
            evidence_card(data)

    def test_chart_handles_ties_and_escapes_text(self):
        html = chart("A & B", "titles", "caption", [("<control>", [0, 0, 0])], "<text>")
        self.assertIn("A &amp; B", html)
        self.assertIn("&lt;control&gt;", html)
        self.assertIn("&lt;text&gt;", html)
        self.assertIn('style="left:50.0000%;width:0.0000%"', html)
        self.assertIn("+0.00", html)

    def test_chart_rejects_missing_malformed_or_impossible_intervals(self):
        for rows in ([], [("x", [1, 0])], [("x", [0, 1, -1])], [("x", [0, 0, np.nan])],
                     [("x", [1, -2, 2.01])]):
            with self.assertRaises(ValueError):
                chart("", "", "", rows, "")


class EmbeddingTests(unittest.TestCase):
    def test_platform_comparison_separates_membership_and_order(self):
        row = {"doc": "a", "qid": "1", "gold": [0], "qwen_dense": [1, 0], "qwen_hybrid": [0, 1]}
        original = {"spec_sha256": dense.sha256(dense.DENSE), "rows": [row]}
        revised = dict(original, rows=[dict(row, qwen_dense=[0, 1], qwen_hybrid=[0, 3])])
        delta = compare_dense(original, revised)
        self.assertEqual(delta["qwen_dense"], {"order": 1, "membership": 0})
        self.assertEqual(delta["qwen_hybrid"], {"order": 1, "membership": 1})
        for changed in (dict(row, gold=[1]), dict(row, qwen_hybrid=[2, 2]), dict(row, doc="x")):
            with self.assertRaises(ValueError):
                compare_dense(original, dict(original, rows=[changed]))

    def test_offline_cache_cannot_create_or_change_database(self):
        with tempfile.TemporaryDirectory() as parent:
            path = Path(parent) / "a b" / "cache#?.sqlite"
            with self.assertRaises(FileNotFoundError), dense.open_cache(path, True):
                pass
            self.assertFalse(path.parent.exists())
            with dense.open_cache(path, False) as db, db:
                db.execute("INSERT INTO embeddings VALUES (?, ?)", ("k", b"v"))
            with dense.open_cache(path, True) as db:
                self.assertEqual(db.execute("SELECT * FROM embeddings").fetchall(), [("k", b"v")])
                with self.assertRaises(sqlite3.OperationalError):
                    db.execute("DELETE FROM embeddings")

    def test_embedding_indices_and_normalization(self):
        a = {"index": 0, "embedding": [3, 4]}
        b = {"index": 1, "embedding": [0, 1]}
        self.assertTrue(np.allclose(dense.validate([b, a], 2, 2), [[.6, .8], [0, 1]]))
        for rows in ([a], [a, a], [a, dict(b, index=-1)], [a, dict(b, embedding=[np.inf, 1])],
                     [a, dict(b, embedding=[0, 0])], [a, dict(b, embedding=[1])]):
            with self.assertRaises(ValueError):
                dense.validate(rows, 2, 2)

    def test_deduplication_offline_and_cache_separation(self):
        spec = {"model": "M", "dimensions": 2}
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE embeddings(k TEXT PRIMARY KEY, v BLOB)")
            with patch.object(dense, "request", return_value=np.eye(2, dtype="<f4")) as request:
                expected = dense.vectors(db, object(), "url", spec, ["a", "b", "a"], 8)
                self.assertEqual(request.call_args.args[-1], ["a", "b"])
                self.assertTrue(np.array_equal(expected, [[1, 0], [0, 1], [1, 0]]))
            self.assertTrue(np.array_equal(dense.vectors(db, None, "url", spec, ["a", "b", "a"], 8), expected))
            with self.assertRaises(ValueError):
                dense.vectors(db, None, "url", dict(spec, model="other"), ["a"], 8)
            db.execute("UPDATE embeddings SET v=?", (np.zeros(2, dtype="<f4").tobytes(),))
            with self.assertRaises(ValueError):
                dense.vectors(db, None, "url", spec, ["a"], 8)


class BlindedReviewTests(unittest.TestCase):
    def test_score_domains_partition_the_overall_weighted_bounds(self):
        def row(binary, f1):
            base = [0]*len(A.FIELDS)
            mixed = base.copy()
            mixed[A.FIELDS.index("lenient")] = binary
            mixed[A.FIELDS.index("answer_f1")] = f1
            return {"scores": {"bm25": base, "mixed": mixed}}
        rows = {"a": row(0, .1), "b": row(0, 0), "c": row(1, .9), "d": row(1, .9)}
        labels = {("a", "bm25"): ("U", "N"), ("a", "mixed"): ("Y", "Y"),
                  ("b", "bm25"): ("Y", "Y"), ("b", "mixed"): ("N", "N"),
                  ("c", "bm25"): ("Y", "N"), ("c", "mixed"): ("Y", "Y")}
        design = {"x": {"N": 3, "n": 2, "questions": ["a", "b"]},
                  "y": {"N": 1, "n": 1, "questions": ["c"]}}
        parts = human.score_domains(rows, labels, design)
        self.assertEqual(parts["f1_favors_mixed"]["contribution_bounds"]["correct"], [0, .375])
        self.assertIsNone(parts["f1_favors_bm25"]["contribution_bounds"])
        self.assertEqual(parts["binary_resolved"]["population"], 2)
        overall = human.adjudicated(["bm25", "mixed"], labels, {"a": 1.5, "b": 1.5, "c": 1})
        for axis in human.AXES:
            total = np.sum([r["contribution_bounds"][axis] for r in parts.values() if r["sampled"]], axis=0)
            np.testing.assert_allclose(total, overall[axis]["mixed_minus_bm25"])

    def test_arbiter_preserves_agreement_without_creating_an_inconsistent_refusal(self):
        self.assertEqual(human.resolve(("Y", "Y"), ("N", "Y"), ("U", "N")), ("U", "Y"))
        with self.assertRaises(ValueError):
            human.resolve(("Y", "Y"), ("N", "Y"), ("R", "R"))

    def test_design_sampling_error_retains_pairs_and_finite_correction(self):
        strata = {"test": {"n": 2, "N": 4, "questions": [1, 2]}}
        arms = ["bm25", "mixed"]
        labels = {(1, "bm25"): ("Y", "Y"), (1, "mixed"): ("N", "Y"),
                  (2, "bm25"): ("N", "N"), (2, "mixed"): ("Y", "N")}
        stats = human.paired_standard_errors(arms, labels, strata)
        self.assertTrue(np.allclose(stats["correct"], [np.sqrt(.5)]*2))
        self.assertEqual(stats["supported"], [0., 0.])
        labels[1, "mixed"] = ("U", "Y")
        self.assertTrue(np.allclose(human.paired_standard_errors(arms, labels, strata)["correct"],
                                    [np.sqrt(.5), np.sqrt(.125)]))
        strata["test"]["N"] = 2
        self.assertEqual(human.paired_standard_errors(arms, labels, strata)["correct"], [0., 0.])

    def test_stratified_sample_is_reproducible(self):
        sample = human.sample()
        self.assertEqual(sample, load(human.DESIGN))
        self.assertEqual(sample["sampled"], 120)
        self.assertEqual(sum(s["N"] for s in sample["strata"].values()), sample["population"])
        self.assertEqual(len({q for s in sample["strata"].values() for q in s["questions"]}), 120)

    def test_agreement_cannot_be_imputed_from_blank_forms(self):
        from openpyxl import load_workbook
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.xlsx"
            mapping = human.write_form(path, [(("q", "a"), ["=not_a_formula", "ans", "refs", "context"])])
            with self.assertRaises(ValueError):
                human.read_form(path, mapping)
            book = load_workbook(path)
            self.assertEqual(book["判定"]["B2"].data_type, "s")
            book["判定"]["F2"] = "N"
            book["判定"]["G2"] = "Y"
            book.save(path)
            book.close()
            self.assertEqual(human.read_form(path, mapping), {("q", "a"): ("N", "Y")})
            with self.assertRaises(FileExistsError):
                human.write_form(path, [])

    def test_weighted_kappa_and_unresolved_bounds(self):
        a = {1: "Y", 2: "N"}
        self.assertEqual(human.agreement(a, a, {1: 3., 2: 1.})["cohen_kappa"], 1.)
        self.assertIsNone(human.agreement({1: "N"}, {1: "N"}, {1: 1.})["cohen_kappa"])
        out = human.adjudicated(["bm25", "mixed"], {("q", "bm25"): ("U", "Y"), ("q", "mixed"): ("Y", "N")}, {"q": 2})
        self.assertEqual(out["correct"]["mixed_minus_bm25"], [0., 1.])
        self.assertEqual(out["supported"]["mixed_minus_bm25"], [-1., -1.])


if __name__ == "__main__":
    unittest.main()
