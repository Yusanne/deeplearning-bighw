"""Offline checks for the paper's EM sensitivity analysis and training discussion."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys

# Keep these small, CPU-only checks on one available core even on a shared host.
for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS",
                 "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "BLIS_NUM_THREADS"):
    os.environ[variable] = "1"
if hasattr(os, "sched_getaffinity"):
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})

import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "project"
sys.path.insert(0, str(ROOT / "scripts"))
from workshop_stats import Clusters

RESULTS = ROOT / "results/workshop"
PAIR = ("mixed_by_bm25", "bm25_by_mixed")
MODELS = (("qwen", "answers"), ("mistral", "replication"))


def read(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def indexed(rows):
    result = {row["qid"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate question ID")
    return result


def contrasts():
    """D = Y_MB - Y_BM. Pair within questions before drawing whole documents."""
    design = read("answers/budget/design.json")
    manifest = (RESULTS / "answers/budget/assignments.jsonl").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != design["assignments_sha256"]:
        raise ValueError("Assignment manifest differs from the balanced design")
    assignments = indexed([json.loads(line) for line in manifest.splitlines()])
    ids = sorted(assignments)
    docs = [assignments[q]["doc"] for q in ids]
    if (len(ids), len(set(docs))) != (design["questions"], design["papers"]):
        raise ValueError("Cohort size mismatch")
    boot = Clusters(docs, seed=20261218, draws=10_000, level=0.975)
    published = read("budget/summary.json")["effects"]
    results = {}
    for tag, group in MODELS:
        scores = read(f"{group}/budget/scores.json")
        source = (RESULTS / group / "budget/predictions.jsonl").read_bytes()
        if hashlib.sha256(source).hexdigest() != scores["prediction_sha256"]:
            raise ValueError(f"Unexpected {tag} prediction file")
        by_id = indexed(scores["rows"])
        if by_id.keys() != assignments.keys():
            raise ValueError(f"Unpaired questions for {tag}")
        stats = {}
        for field in ("answer_f1", "em_multi"):
            col = scores["fields"].index(field)
            matrix = np.array([[by_id[q]["scores"][arm][col] for arm in PAIR]
                               for q in ids], dtype=float)
            if not np.all((0 <= matrix) & (matrix <= 1)):
                raise ValueError(f"Invalid {field} scores")
            diff = matrix[:, 0] - matrix[:, 1]
            stats[field] = {"D_97.5": boot.intervals(diff)[0]}
            if field == "em_multi":
                if not np.isin(matrix, (0, 1)).all():
                    raise ValueError("Nonbinary EM")
                stats[field].update(MB_only=int(sum(diff > 0)), BM_only=int(sum(diff < 0)))
        if stats["answer_f1"]["D_97.5"] != published[tag]["adjusted"]:
            raise ValueError(f"Cannot reproduce the reported F1 interval for {tag}")
        results[tag] = stats
    return results


def label_audit(version):
    audit = read(f"data/{version}_labels.json")
    rows = audit["labels"]
    stats = {}
    for kind in ("positive", "negative"):
        count = sum(len(r[kind]) for r in rows)
        overlaps = sum(len(set(r[kind]) & set(r["gold"])) for r in rows)
        if (count, overlaps) != (audit[kind], audit[kind + "_strict1_overlap"]):
            raise ValueError(f"Inconsistent {version} {kind} labels")
        stats[kind] = {"total": count, "on_annotated_page": overlaps}
    return stats


def development(group):
    logs = [read(f"retrieval/training/{group}_{seed}.json") for seed in range(2024201433, 2024201436)]
    values = []
    training_code = ROOT / "configs/provenance/s16_ascend_v1.py.txt"
    digest = hashlib.sha256(training_code.read_bytes()).hexdigest()
    for seed, log in enumerate(logs, 2024201433):
        if (log["seed"] != seed or
                log["code_sha256"]["s16_train_formal.py"] != digest):
            raise ValueError("Unexpected training seed or batch implementation")
        n = log["examples"]
        pos = log["positives"]
        if n != 20537 or not math.isclose(log["pos_weight"], (n - pos) / pos):
            raise ValueError("Unexpected training size or class weight")
        epochs = []
        for row in log["history"]:
            dev = row["dev"]["qasper_dev"]
            if dev["n"] != 20 or row["steps"] != 643:
                raise ValueError("Unexpected validation size or training schedule")
            epochs.append([row["loss"], dev["hit1"], dev["hit5"], dev["mrr"]])
        if [h["epoch"] for h in log["history"]] != [1, 2]:
            raise ValueError("Expected two epochs")
        values.append(epochs)
    arr = np.array(values)
    summary = {
        name: [round(float(v), 4) for v in pair]
        for name, pair in zip(("train_loss", "hit1", "hit5", "mrr"), arr.mean(axis=0).T)
    }
    for i, metric in enumerate(("hit1", "hit5"), 1):
        summary[metric + "_counts"] = np.rint(20 * arr[:, :, i]).astype(int).tolist()
    if group == "mixed_strict":
        # s16_train_formal.batches_for_epoch batches the two sources separately.
        for log in logs:
            sizes = log["sources"]
            batch = log["args"]["batch_size"]
            if sum(math.ceil(x / batch) for x in sizes.values()) != 643:
                raise ValueError("Mismatch in source batch counts")
            if sizes != {"qasper": 20306, "mmlongbench_doc": 231} or batch != 32:
                raise ValueError("Unexpected number of page pairs or batch size")
            summary["page_batches"] = math.ceil(sizes["mmlongbench_doc"] / batch)
    return summary


if __name__ == "__main__":
    print(json.dumps({"contrasts": contrasts(),
                      "labels": {v: label_audit(v) for v in ("historical", "strict")},
                      "development": {g: development(g) for g in ("qasper_matched", "mixed_strict")}},
                     ensure_ascii=False, indent=2))
