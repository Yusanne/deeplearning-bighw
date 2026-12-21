"""Independent release checks using only the standard library, without model code."""
from html.parser import HTMLParser
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import PROJECT, RESULTS, load_json, read_jsonl, read_text


ROOT = RESULTS / "workshop"
GROUPS = {"validation": "六配置", "intervention": "同位置替换",
          "trained": "新模型问答", "budget": "等字符数"}
READERS = {"answers": "Qwen2.5", "replication": "Mistral"}


def links(group):
    rows = read_jsonl(ROOT / "answers" / group / "assignments.jsonl")
    if group == "validation":
        return [(r["question_id"], r["config"], r["request"]) for r in rows]
    return [(r["qid"], name, rid) for r in rows for name, rid in r["requests"].items()]


class Viewer(HTMLParser):
    def __init__(self):
        super().__init__()
        self.nodes = []

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


class ReleaseChecks(unittest.TestCase):
    def test_reported_training_runs_are_complete_and_budget_matched(self):
        plan = load_json(PROJECT / "configs/workshop_v1.json")["train"]
        self.assertEqual(len(set(plan["seeds"])), 3)
        expected = {("retrieval", "qasper_matched"), ("retrieval", "mixed_strict"),
                    ("slots", "control"), ("slots", "privileged")}
        runs = {ROOT / group / "training" / f"{arm}_{seed}.json": (arm, seed)
                for group, arm in expected for seed in plan["seeds"]}
        self.assertEqual(set(ROOT.glob("*/training/*.json")), runs.keys())
        for path, (arm, seed) in runs.items():
            with self.subTest(run=path.name):
                entry = load_json(path)
                self.assertEqual(entry["seed"], seed)
                self.assertEqual(entry["examples"], plan["expected_rows"])
                self.assertEqual(entry["args"]["device"], "npu")
                self.assertEqual(entry["runtime_slot"], "none")
                self.assertEqual(entry["sources"].get("mmlongbench_doc", 0),
                                 0 if arm == "qasper_matched" else 231)
                self.assertEqual([row["epoch"] for row in entry["history"]], [1, 2])
                self.assertEqual([row["steps"] for row in entry["history"]],
                                 [plan["steps_per_epoch"]] * plan["epochs"])
                self.assertTrue(all(math.isfinite(row["loss"]) for row in entry["history"]))

    def test_reader_runs_account_for_every_assignment_and_failed_output(self):
        guide = read_text(PROJECT / "README.md")
        total = [0] * 6
        for group, label in GROUPS.items():
            assignments = links(group)
            pairs = {(q, method) for q, method, _ in assignments}
            self.assertEqual(len(pairs), len(assignments))
            for folder, reader in READERS.items():
                if group == "trained" and folder == "replication":
                    continue
                with self.subTest(reader=reader, group=group):
                    base = ROOT / folder / group
                    rows = read_jsonl(base / "predictions.jsonl")
                    by_id = {row["qid"]: row for row in rows}
                    self.assertEqual(len(rows), len(by_id))
                    self.assertEqual(by_id.keys(), {rid for _, _, rid in assignments})
                    scores = load_json(base / "scores.json")
                    valid = scores["fields"].index("valid")
                    table = {(r["qid"], m): v for r in scores["rows"] for m, v in r["scores"].items()}
                    self.assertEqual(pairs, table.keys())
                    for q, m, rid in assignments:
                        vector = table[q, m]
                        self.assertEqual(vector[valid], int(not by_id[rid]["failed"]))
                        if by_id[rid]["failed"]:
                            self.assertEqual(vector[-1], 0)
                    values = [len(assignments), len(rows), sum(r["failed"] for r in rows),
                              sum(r["truncated"] for r in rows), sum(r["prompt_tokens"] for r in rows),
                              sum(r["completion_tokens"] for r in rows)]
                    self.assertIn(f"| {reader} · {label} | " + " | ".join(f"{v:,}" for v in values) + " |", guide)
                    total = [a + b for a, b in zip(total, values)]
        self.assertIn("| 合计 | " + " | ".join(f"{v:,}" for v in total) + " |", guide)

    def test_headline_scores_are_paired_on_disjoint_papers(self):
        old = load_json(ROOT / "answers/historical/scores.json")["rows"]
        papers = {r["doc"] for r in old}
        self.assertEqual((len(old), len(papers)), (200, 161))
        article = read_text(PROJECT / "WORKSHOP.md")
        paired = []
        for reader in READERS:
            bundle = load_json(ROOT / reader / "validation/scores.json")
            rows = bundle["rows"]
            ids = {(r["doc"], r["qid"]) for r in rows}
            self.assertEqual(len(rows), len(ids))
            new = {doc for doc, _ in ids}
            self.assertEqual((len(rows), len(new)), (657, 244))
            self.assertFalse(new & papers)
            paired.append(ids)
            j = bundle["fields"].index("answer_f1")
            means = [math.fsum(r["scores"][m][j] for r in rows) / len(rows)
                     for m in ("bm25", "mixed", "zero", "qwen3")]
            self.assertIn("| " + " | ".join(f"{v:.4f}" for v in means) + " |", article)
        self.assertEqual(*paired)

    def test_viewer_has_working_local_targets_and_no_network_dependencies(self):
        html = read_text(ROOT / "index.html")
        parser = Viewer()
        parser.feed(html)
        parser.close()
        self.assertNotRegex(html, r"(?i)url\s*\(|@import|https?://")
        self.assertFalse({tag for tag, _ in parser.nodes} & {"script", "link", "iframe", "object", "img"})
        inputs = [a for tag, a in parser.nodes if tag == "input"]
        labels = [a["for"] for tag, a in parser.nodes if tag == "label"]
        panels = [a["id"] for tag, a in parser.nodes if tag == "section"]
        self.assertEqual(len(labels), 3)
        self.assertEqual(len(panels), len(labels))
        self.assertEqual(labels, [a["id"] for a in inputs if a["type"] == "radio" and a["name"] == "view"])
        self.assertEqual(sum("checked" in a for a in inputs), 1)
        for button, panel in zip(labels, panels):
            self.assertIn(f"#{button}:checked~#{panel}", html)
        targets = [a["href"] for tag, a in parser.nodes if tag == "a"]
        self.assertTrue(targets)
        for target in targets:
            path = (ROOT / target).resolve()
            self.assertIn(PROJECT, path.parents)
            self.assertTrue(path.is_file(), target)


if __name__ == "__main__":
    unittest.main()
