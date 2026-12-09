#!/usr/bin/env python
"""Independent audit of the evidence-localization tables (current gold caliber).

Every number is recomputed from the per-question rows and then compared with
what the repository publishes:

1. the common-question main table (all displayed methods on the same questions);
2. every pairwise difference, with question-level and doc-cluster bootstrap CIs;
3. each stored bootstrap file, replayed with the project's own algorithm and seed
   (s19_bootstrap_ci.py / s30_compare_methods_ci.py) -- this exposes CI files
   that were not regenerated after an evaluation rerun;
4. results/final_main_results.csv, cell by cell (point estimates and CI columns);
5. the gold-caliber impact per question: v1 (answer-string) and dual against the
   current caliber; both baselines are read from the git history.

The script only reads experiment outputs; it never rewrites them.  It needs the
Python standard library alone.

Usage (from project/):
    python -I scripts/zhang_audit_main_results.py [--n-boot 2000]
    python -I scripts/zhang_audit_main_results.py --root <other project dir> \
        --output-dir <dir> --tables-dir <dir> --git-dir <repo>/.git
"""
import argparse
import csv
import hashlib
import json
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parent
METRICS = ("hit1", "hit5", "mrr")
SEED = 2024201433
V1_REF = "81115e9"  # last main commit computed with the v1 (answer-string-first) gold caliber
DUAL_REF = "cbfc2b7"  # last main commit whose main table used the dual caliber

# Methods displayed side by side in the main table (runtime answer slots only).
MAIN_METHODS = (
    "bm25", "tfidf_proxy", "rrf_tfidf", "dense", "rrf_dense",
    "zeroshot_none", "qasper_only_gen", "mixed_gen",
)
# Reported separately: the no-answer slot of the fine-tuned models and the
# gold-answer oracle, which is never a runtime input.
EXTRA_METHODS = ("qasper_only_none", "mixed_none", "zeroshot_oracle")
ALL_METHODS = MAIN_METHODS + EXTRA_METHODS
ANSWER_SLOTS = {
    "bm25": "none", "tfidf_proxy": "none", "rrf_tfidf": "none", "dense": "none",
    "rrf_dense": "none", "zeroshot_none": "none", "zeroshot_oracle": "gold(oracle)",
    "qasper_only_gen": "gen", "mixed_gen": "gen", "qasper_only_none": "none",
    "mixed_none": "none",
}
METHOD_LABELS = {
    "bm25": "BM25", "tfidf_proxy": "TF-IDF proxy", "rrf_tfidf": "RRF (BM25+TF-IDF)",
    "dense": "Dense MiniLM", "rrf_dense": "RRD (BM25+Dense)".replace("RRD", "RRF"),
    "zeroshot_none": "Zero-shot Cross-Encoder (none)",
    "zeroshot_oracle": "Zero-shot Cross-Encoder (gold oracle, 非运行时)",
    "qasper_only_gen": "QASPER-only 微调 (gen)", "qasper_only_none": "QASPER-only 微调 (none)",
    "mixed_gen": "混合微调 (gen)", "mixed_none": "混合微调 (none)",
}

FINAL_LABELS = {
    "MMLongBench-Doc": "mmlongbench_doc",
    "QASPER-fixed": "qasper",
    "QASPER-expanded": "qasper_expanded",
}
# Rows of results/final_main_results.csv exactly as s25_build_final_results.py
# writes them since 2026-12-08: the fine-tuned models appear once per answer slot.
FIXED_FINAL_METHODS = {
    "BM25": "bm25", "Dense MiniLM": "dense", "RRF (BM25+TF-IDF)": "rrf_tfidf",
    "Zero-shot Cross-Encoder (none)": "zeroshot_none",
    "QASPER-only reranker (none)": "qasper_only_none", "Mixed reranker (none)": "mixed_none",
    "QASPER-only reranker (gen)": "qasper_only_gen", "Mixed reranker (gen)": "mixed_gen",
}
FINAL_METHODS = {
    "MMLongBench-Doc": FIXED_FINAL_METHODS,
    "QASPER-fixed": FIXED_FINAL_METHODS,
    "QASPER-expanded": {
        "BM25": "bm25", "TF-IDF proxy": "tfidf_proxy", "RRF (BM25+TF-IDF)": "rrf_tfidf",
        "Zero-shot Cross-Encoder": "zeroshot_none", "Mixed reranker": "mixed_none",
    },
}
# The result file that s25_build_final_results.py reads each final-table row
# from.  Several methods exist in more than one file, so the audit has to
# compare like with like.
FIXED_FINAL_SOURCE = {
    "BM25": "mixed", "Dense MiniLM": "dense", "RRF (BM25+TF-IDF)": "mixed",
    "Zero-shot Cross-Encoder (none)": "zeroshot",
    "QASPER-only reranker (none)": "qasper_only", "Mixed reranker (none)": "mixed",
    "QASPER-only reranker (gen)": "qasper_only", "Mixed reranker (gen)": "mixed",
}
FINAL_SOURCE = {
    "MMLongBench-Doc": FIXED_FINAL_SOURCE,
    "QASPER-expanded": {
        "BM25": "mixed", "TF-IDF proxy": "mixed", "RRF (BM25+TF-IDF)": "mixed",
        "Zero-shot Cross-Encoder": "zeroshot", "Mixed reranker": "mixed",
    },
}
FINAL_SOURCE["QASPER-fixed"] = FINAL_SOURCE["MMLongBench-Doc"]

# Pairwise comparisons worth reading on their own (method, reference, title).
KEY_COMPARISONS = (
    ("mixed_none", "zeroshot_none", "混合微调(none 槽) − 零样本(none 槽)：表 1 的同答案槽主比较"),
    ("mixed_gen", "zeroshot_none", "混合微调(gen 槽) − 零样本(none 槽)：跨答案槽比较，报告注明不混入"),
    ("qasper_only_none", "zeroshot_none", "QASPER-only(none 槽) − 零样本(none 槽)：同答案槽"),
    ("mixed_none", "qasper_only_none", "混合微调 − QASPER-only（同为 none 槽）"),
    ("mixed_none", "dense", "混合微调(none 槽) − Dense"),
    ("mixed_none", "rrf_tfidf", "混合微调(none 槽) − RRF(BM25+TF-IDF)"),
    ("zeroshot_none", "dense", "零样本(none 槽) − Dense"),
    ("mixed_gen", "mixed_none", "答案槽效应：混合微调 gen 槽 − none 槽"),
)

# s30_compare_methods_ci.py outputs: (file A, method in A, file B, method in B, CI file).
PAIRWISE_FILES = {
    "mmlongbench_doc": [{
        "a": ("results/raw/zeroshot_current_mm/zeroshot_rerank.json", "zs_none"),
        "b": ("results/raw/formal_mixed_mm_eval/reranker_eval.json", "finetuned_gen"),
        "ci": "results/raw/formal_mixed_mm_eval/mixed_vs_zeroshot_ci.json",
    }],
    "qasper_expanded": [{
        "a": ("results/raw/zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json", "zs_none"),
        "b": ("results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json", "finetuned_none"),
        "ci": "results/raw/formal_mixed_qasper_test1241_eval/mixed_vs_zeroshot_ci.json",
    }],
}

SOURCES = {
    "mmlongbench_doc": {
        "label": "MMLongBench-Doc",
        "eval": "data_splits/eval_main80.json",
        "splits": ("dev", "test"),
        "pairwise": True,
        "pipelines": {
            "dense": {
                "eval": "results/raw/dense_mm_eval/dense_rerank.json",
                "ci": "results/raw/dense_mm_eval/bootstrap_ci.json",
                "methods": {"bm25": "bm25", "tfidf_proxy": "tfidf_proxy",
                            "rrf_tfidf": "rrf_tfidf", "dense": "dense", "rrf_dense": "rrf_dense"},
            },
            "zeroshot": {
                "eval": "results/raw/zeroshot_current_mm/zeroshot_rerank.json",
                "ci": "results/raw/zeroshot_current_mm/bootstrap_ci.json",
                "methods": {"bm25": "bm25", "tfidf_proxy": "tfidf", "rrf_tfidf": "rrf",
                            "zeroshot_none": "zs_none", "zeroshot_oracle": "zs_oracle"},
            },
            "qasper_only": {
                "eval": "results/raw/formal_qasper_mm_eval/reranker_eval.json",
                "ci": "results/raw/formal_qasper_mm_eval/bootstrap_ci.json",
                "methods": {"bm25": "bm25", "tfidf_proxy": "tfidf_proxy", "rrf_tfidf": "rrf",
                            "qasper_only_gen": "finetuned_gen", "qasper_only_none": "finetuned_none"},
            },
            "mixed": {
                "eval": "results/raw/formal_mixed_mm_eval/reranker_eval.json",
                "ci": "results/raw/formal_mixed_mm_eval/bootstrap_ci.json",
                "methods": {"bm25": "bm25", "tfidf_proxy": "tfidf_proxy", "rrf_tfidf": "rrf",
                            "mixed_gen": "finetuned_gen", "mixed_none": "finetuned_none"},
            },
        },
        # v1 files are read from the git history at --v1-ref.
        "v1": {
            "mixed": "results/raw/formal_mixed_mm_eval/reranker_eval.json",
            "qasper_only": "results/raw/formal_qasper_mm_eval/reranker_eval.json",
            "dense": "results/raw/dense_mm_eval/dense_rerank.json",
            "zeroshot": "results/raw/mmlb_zeroshot_recomputed/zeroshot_rerank.json",
        },
        # The dual caliber (official page and the page before it) was the main
        # table until commit cbfc2b7; it is read from the history at --dual-ref.
        "dual": {
            "mixed": "results/raw/formal_mixed_mm_eval/reranker_eval.json",
            "qasper_only": "results/raw/formal_qasper_mm_eval/reranker_eval.json",
            "dense": "results/raw/dense_mm_eval/dense_rerank.json",
            "zeroshot": "results/raw/zeroshot_current_mm/zeroshot_rerank.json",
        },
    },
    "qasper": {
        "label": "QASPER-fixed",
        "eval": "data_splits/eval_qasper40.json",
        "splits": ("dev", "test"),
        "pairwise": True,
        "pipelines": {
            "dense": {
                "eval": "results/raw/dense_qasper_eval/dense_rerank.json",
                "ci": "results/raw/dense_qasper_eval/bootstrap_ci.json",
                "methods": {"bm25": "bm25", "tfidf_proxy": "tfidf_proxy",
                            "rrf_tfidf": "rrf_tfidf", "dense": "dense", "rrf_dense": "rrf_dense"},
            },
            "zeroshot": {
                "eval": "results/raw/zeroshot_current_qasper/zeroshot_rerank.json",
                "ci": "results/raw/zeroshot_current_qasper/bootstrap_ci.json",
                "methods": {"bm25": "bm25", "tfidf_proxy": "tfidf", "rrf_tfidf": "rrf",
                            "zeroshot_none": "zs_none", "zeroshot_oracle": "zs_oracle"},
            },
            "qasper_only": {
                "eval": "results/raw/formal_qasper_qasper_eval/reranker_eval.json",
                "ci": "results/raw/formal_qasper_qasper_eval/bootstrap_ci.json",
                "methods": {"bm25": "bm25", "tfidf_proxy": "tfidf_proxy", "rrf_tfidf": "rrf",
                            "qasper_only_gen": "finetuned_gen", "qasper_only_none": "finetuned_none"},
            },
            "mixed": {
                "eval": "results/raw/formal_mixed_qasper_eval/reranker_eval.json",
                "ci": "results/raw/formal_mixed_qasper_eval/bootstrap_ci.json",
                "methods": {"bm25": "bm25", "tfidf_proxy": "tfidf_proxy", "rrf_tfidf": "rrf",
                            "mixed_gen": "finetuned_gen", "mixed_none": "finetuned_none"},
            },
        },
        "v1": {
            "mixed": "results/raw/formal_mixed_qasper_eval/reranker_eval.json",
            "qasper_only": "results/raw/formal_qasper_qasper_eval/reranker_eval.json",
            "dense": "results/raw/dense_qasper_eval/dense_rerank.json",
            "zeroshot": "results/raw/qasper_zeroshot_strict/zeroshot_rerank.json",
        },
    },
    "qasper_expanded": {
        "label": "QASPER-expanded",
        "eval": "data_splits/eval_qasper_test1241.json",
        "splits": ("test",),
        # The expanded selection / isolation / all-pairs audit is in
        # zhang_audit_expanded_qasper.py.
        "pairwise": False,
        "pipelines": {
            "mixed": {
                "eval": "results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json",
                "ci": "results/raw/formal_mixed_qasper_test1241_eval/bootstrap_ci.json",
                "methods": {"bm25": "bm25", "tfidf_proxy": "tfidf_proxy",
                            "rrf_tfidf": "rrf", "mixed_none": "finetuned_none"},
            },
            "zeroshot": {
                "eval": "results/raw/zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json",
                "ci": "results/raw/zeroshot_current_qasper_test1241/bootstrap_ci.json",
                "methods": {"bm25": "bm25", "tfidf_proxy": "tfidf_proxy", "rrf_tfidf": "rrf",
                            "zeroshot_none": "zs_none"},
            },
        },
        "v1": {},
    },
}


def read_json(path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def percentile_interval(boots):
    boots = sorted(boots)
    return (boots[int(0.025 * len(boots))],
            boots[min(int(0.975 * len(boots)), len(boots) - 1)])


def fmt(value):
    return f"{value:.6f}"


def write_csv(path, fieldnames, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def norm_text(text):
    return re.sub(r"[%$€£'\"\s(),.]+", "", str(text)).lower()


def question_id(dataset, row):
    if dataset.startswith("qasper"):
        return row["question_id"]
    digest = hashlib.sha256(row["question"].strip().encode("utf-8")).hexdigest()
    return f"mm_{digest[:16]}"


def aliases(dataset, split, row):
    """Every qid spelling the project's scripts have used for one question."""
    doc = row["doc_id"]
    question = row["question"]
    values = [f"{doc}|{question[:40]}", f"{doc[:20]}|{question[:40]}"]
    if dataset.startswith("qasper"):
        values.append(f"gen_ev::qasper::{split}::{doc}::{row['question_id']}")
    else:
        values.append(f"gen_ev::mm::{split}::{doc}::{norm_text(question)[:40]}")
    return set(values)


def source_index(dataset, split, rows):
    """Map every qid spelling to its question; spellings shared by several
    questions (same paper, same first 40 characters) are left out and counted."""
    owners = defaultdict(set)
    for row in rows:
        key = (dataset, split, row["doc_id"], question_id(dataset, row))
        for alias in aliases(dataset, split, row):
            owners[alias].add(key)
    index = {alias: next(iter(keys)) for alias, keys in owners.items() if len(keys) == 1}
    return index, sum(1 for keys in owners.values() if len(keys) > 1)


def build_resamples(keys, doc_ids, n_boot, seed):
    """Question-level and doc-cluster resamples shared by every method pair."""
    rng = random.Random(seed)
    keys = list(keys)
    question = [[rng.randrange(len(keys)) for _ in keys] for _ in range(n_boot)]
    by_doc = defaultdict(list)
    for i, key in enumerate(keys):
        by_doc[doc_ids[key]].append(i)
    docs = sorted(by_doc)
    cluster = []
    for _ in range(n_boot):
        indices = []
        for _ in docs:
            indices.extend(by_doc[docs[rng.randrange(len(docs))]])
        cluster.append(indices)
    return {"question": question, "doc_cluster": cluster}


def ci_as_project(values, rng, n_boot):
    """ci() of s19_bootstrap_ci.py / s30_compare_methods_ci.py, with its rounding."""
    if not values:
        return {"value": 0.0, "ci95": [0.0, 0.0]}
    n = max(1, len(values))
    observed = sum(values) / n
    randrange, pick = rng.randrange, list(values).__getitem__
    # One randrange call per resampled element, exactly as in the project's
    # scripts: the shared random stream has to stay in the same order.
    boots = []
    for _ in range(n_boot):
        boots.append(sum(map(pick, [randrange(n) for _ in range(n)])) / n)
    boots.sort()
    return {"value": round(observed, 4),
            "ci95": [round(boots[int(0.025 * len(boots))], 4),
                     round(boots[min(int(0.975 * len(boots)), len(boots) - 1)], 4)]}


def replay_s19(data, n_boot, references=None):
    """Re-run the s19 algorithm on the file's current rows with the same RNG order.

    When a stored bootstrap file was generated from these rows, the replay is
    identical to it; any difference means the rows changed after the file was
    written (for example an evaluation rerun under a new gold caliber).
    """
    references = references or {}
    rng = random.Random(SEED)
    result = {"splits": {}}
    for split in ("dev", "test"):
        rows = [r for r in data.get("rows", []) if r.get("split") == split]
        if not rows:
            continue
        methods = list(rows[0].get("metrics", {}).keys())
        reference = references.get(split) or ("rrf" if "rrf" in methods else "rrf_dense")
        values = {m: {metric: [r["metrics"][m][i] for r in rows] for i, metric in enumerate(METRICS)}
                  for m in methods}
        split_out = {"n": len(rows), "reference": reference, "absolute": {}, "delta_vs_reference": {}}
        for method in methods:
            split_out["absolute"][method] = {
                metric: ci_as_project(values[method][metric], rng, n_boot) for metric in METRICS}
            if method != reference:
                split_out["delta_vs_reference"][method] = {}
                for metric in METRICS:
                    diffs = [a - b for a, b in zip(values[method][metric], values[reference][metric])]
                    split_out["delta_vs_reference"][method][metric] = ci_as_project(diffs, rng, n_boot)
        result["splits"][split] = split_out
    return result


def replay_s30(file_a, method_a, file_b, method_b, n_boot):
    """Re-run s30_compare_methods_ci.py on two current evaluation files."""
    rows_a = {(r["split"], r["qid"]): r for r in file_a["rows"]}
    rows_b = {(r["split"], r["qid"]): r for r in file_b["rows"]}
    rng = random.Random(SEED)
    result = {"splits": {}}
    for split in ("dev", "test"):
        keys = [k for k in sorted(set(rows_a) & set(rows_b)) if k[0] == split]
        if not keys:
            continue
        metrics = {}
        for i, name in enumerate(METRICS):
            diffs = [rows_b[k]["metrics"][method_b][i] - rows_a[k]["metrics"][method_a][i] for k in keys]
            metrics[name] = ci_as_project(diffs, rng, n_boot)
        result["splits"][split] = {"n": len(keys), "delta_b_minus_a": metrics}
    return result


def json_differences(actual, expected, path=""):
    differences = []
    if isinstance(actual, dict) and isinstance(expected, dict):
        for key in sorted(set(actual) | set(expected)):
            differences.extend(json_differences(actual.get(key), expected.get(key), f"{path}.{key}"))
    elif actual != expected:
        differences.append({"path": path.strip("."), "stored": actual, "replayed": expected})
    return differences


def resolve_git_dir(root, explicit):
    candidates = [Path(explicit)] if explicit else []
    candidates += [root / ".git", root.parent / ".git", root.parent.parent / ".git"]
    for candidate in candidates:
        if candidate and candidate.exists():
            return candidate
    probe = subprocess.run(["git", "rev-parse", "--git-dir"], capture_output=True, text=True)
    if probe.returncode == 0 and probe.stdout.strip():
        return Path(probe.stdout.strip()).resolve()
    return None


def read_v1(git_dir, ref, relative):
    """Read project/<relative> as of `ref` from the git history."""
    output = subprocess.run(
        ["git", f"--git-dir={git_dir}", "show", f"{ref}:project/{relative}"], capture_output=True)
    if output.returncode != 0:
        raise RuntimeError(output.stderr.decode("utf-8", "replace").strip())
    return json.loads(output.stdout.decode("utf-8"))


def load_results(root, dataset, config):
    """Per-method metric values keyed by question, plus coverage and gold audits."""
    eval_data = read_json(root / config["eval"])
    out = {"values": defaultdict(dict), "top5": defaultdict(dict), "gold": {},
           "question": {}, "splits": {}, "raw": {}, "index": {}, "by_pipeline": {}}
    for split in config["splits"]:
        planned = eval_data.get(split) or []
        index, ambiguous_aliases = source_index(dataset, split, planned)
        by_key = {(dataset, split, row["doc_id"], question_id(dataset, row)): row for row in planned}
        out["index"][split] = index
        audit = {"planned_n": len(by_key), "ambiguous_qid_aliases": ambiguous_aliases,
                 "pipelines": {}, "gold_mismatches": []}
        gold_by_key = defaultdict(dict)
        for pipeline, spec in config["pipelines"].items():
            data = read_json(root / spec["eval"])
            out["raw"][pipeline] = data
            rows = [r for r in data.get("rows", []) if r.get("split") == split]
            seen = set()
            for row in rows:
                key = index.get(row["qid"])
                if key is None:
                    raise ValueError(f"cannot map {spec['eval']} qid={row['qid']!r}")
                if key in seen:
                    raise ValueError(f"duplicate result key {key} in {spec['eval']}")
                seen.add(key)
                gold_by_key[key][pipeline] = sorted(row.get("gold", []))
                for method, raw_name in spec["methods"].items():
                    metric_values = row["metrics"][raw_name]
                    if len(metric_values) != 3:
                        raise ValueError(f"invalid metrics for {key} {method}")
                    metric_tuple = tuple(float(v) for v in metric_values)
                    # The first file that provides a method is its canonical source;
                    # later files are compared against it below.
                    out["values"][(dataset, split, method)].setdefault(key, metric_tuple)
                    out["by_pipeline"].setdefault((pipeline, method), {})[key] = metric_tuple
                    top5 = row.get(f"{raw_name}_top5")
                    if top5 is not None:
                        out["top5"][(dataset, split, method)][key] = list(top5)
                out["question"][key] = by_key[key]
            if seen - set(by_key):
                raise ValueError(f"unexpected keys in {spec['eval']}: {sorted(seen - set(by_key))[:3]}")
            audit["pipelines"][pipeline] = {
                "source": spec["eval"],
                "planned_n": len(by_key),
                "evaluated_n": len(seen),
                "missing_n": len(by_key) - len(seen),
                "gold_source_counts": dict(sorted(Counter(
                    r.get("gold_src", "unknown") for r in rows).items())),
                "empty_gold_n": sum(1 for r in rows if not r.get("gold")),
            }
        for key in sorted(gold_by_key):
            pipelines = gold_by_key[key]
            out["gold"][key] = pipelines.get("mixed") or next(iter(pipelines.values()))
            if len({tuple(v) for v in pipelines.values()}) > 1:
                audit["gold_mismatches"].append({
                    "doc_id": key[2], "question_id": key[3], "gold_by_pipeline": pipelines})
        audit["empty_gold_questions"] = [
            {"doc_id": key[2], "question_id": key[3], "question": by_key[key]["question"],
             "evidence_pages": by_key[key].get("evidence_pages")}
            for key, pipelines in sorted(gold_by_key.items())
            if all(not gold for gold in pipelines.values())]
        audit["n_doc"] = len({key[2] for key in gold_by_key})
        out["splits"][split] = audit
    return out


def gold_impact(dataset, config, loaded, values, git_dir, ref, files_key="v1"):
    """Compare a baseline caliber (git history) with the current gold and metrics."""
    entry = {"ref": ref, "status": "not_verified", "reason": "", "splits": {}}
    if not config.get(files_key):
        entry["reason"] = f"该数据集没有 {files_key} 口径的基线文件。"
        return entry
    if git_dir is None:
        entry["reason"] = "找不到 git 仓库，无法读取历史文件。"
        return entry
    v1_values, v1_gold = defaultdict(dict), {}
    order = sorted(config[files_key], key=lambda name: (name != "mixed", name))
    try:
        for pipeline in order:
            data = read_v1(git_dir, ref, config[files_key][pipeline])
            for split in config["splits"]:
                for row in (r for r in data.get("rows", []) if r.get("split") == split):
                    key = loaded["index"][split].get(row["qid"])
                    if key is None:
                        continue
                    if pipeline == "mixed" or key not in v1_gold:
                        v1_gold[key] = sorted(row.get("gold", []))
                    for method, raw_name in config["pipelines"][pipeline]["methods"].items():
                        if raw_name in row.get("metrics", {}):
                            v1_values[(dataset, split, method)].setdefault(key, tuple(
                                float(v) for v in row["metrics"][raw_name]))
    except RuntimeError as error:
        entry["reason"] = error
        return entry
    entry["status"] = "verified"
    for split in config["splits"]:
        keys = sorted(set(loaded["gold"]) & set(v1_gold))
        keys = [key for key in keys if key[1] == split]
        changed = [key for key in keys if v1_gold[key] != loaded["gold"][key]]
        disjoint = [key for key in keys if not set(v1_gold[key]) & set(loaded["gold"][key])]

        def official_pages(key):
            try:
                return {int(p) for p in (loaded["question"][key].get("evidence_pages") or [])}
            except (TypeError, ValueError):
                return set()

        # The report's "no overlap with the official evidence" counts the
        # dataset evidence_pages numbers as page indices as they are.
        raw_disjoint = [key for key in keys if not set(v1_gold[key]) & official_pages(key)]
        methods = []
        for method in ALL_METHODS:
            old, new = v1_values.get((dataset, split, method), {}), values.get((dataset, split, method), {})
            common = sorted(set(old) & set(new))
            if not common:
                continue
            item = {"method": method, "n": len(common)}
            for i, metric in enumerate(METRICS):
                item[f"v1_{metric}"] = round(mean(old[key][i] for key in common), 4)
                item[f"v2_{metric}"] = round(mean(new[key][i] for key in common), 4)
                item[f"{metric}_changed_questions"] = sum(
                    1 for key in common if old[key][i] != new[key][i])
            methods.append(item)
        entry["splits"][split] = {
            "n_compared": len(keys),
            "gold_changed_n": len(changed),
            "gold_disjoint_n": len(disjoint),
            "v1_disjoint_with_official_pages_as_indexed_n": len(raw_disjoint),
            "gold_pages_per_question": {
                "v1_mean": round(mean(len(v1_gold[key]) for key in keys), 2),
                "v1_max": max(len(v1_gold[key]) for key in keys),
                "v2_mean": round(mean(len(loaded["gold"][key]) for key in keys), 2),
                "v2_max": max(len(loaded["gold"][key]) for key in keys)},
            "methods": methods,
            "changed_questions": [{
                "doc_id": key[2], "question_id": key[3],
                "question": loaded["question"][key]["question"],
                "evidence_pages": loaded["question"][key].get("evidence_pages"),
                "gold_v1": v1_gold[key], "gold_v2": loaded["gold"][key],
                "disjoint": key in disjoint,
                "hit1_v1_v2": {
                    method: [v1_values[(dataset, split, method)][key][0], values[(dataset, split, method)][key][0]]
                    for method in ("bm25", "rrf_tfidf", "dense", "zeroshot_none", "mixed_gen")
                    if key in v1_values.get((dataset, split, method), {})
                    and key in values.get((dataset, split, method), {})},
            } for key in changed],
        }
    return entry


def cell(ci, split, raw_name, metric):
    return (ci.get("splits", {}).get(split, {}).get("absolute", {})
            .get(raw_name, {}).get(metric))


def interval_text(low, high):
    return f"[{low:+.4f}, {high:+.4f}]"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT,
                        help="project/ directory holding results/ and data_splits/")
    parser.add_argument("--output-dir", type=Path, default=None,
                        help="default: <root>/results/review")
    parser.add_argument("--tables-dir", type=Path, default=None,
                        help="default: <root>/results/tables (git-ignored)")
    parser.add_argument("--n-boot", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--v1-ref", default=V1_REF,
                        help="git ref holding the v1 gold-caliber results")
    parser.add_argument("--dual-ref", default=DUAL_REF,
                        help="git ref holding the dual-caliber results (MMLongBench-Doc)")
    parser.add_argument("--git-dir", type=Path, default=None,
                        help="repo .git to read v1 files from (default: auto-detect)")
    args = parser.parse_args()
    if args.n_boot <= 0:
        raise ValueError("--n-boot must be positive")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = args.root.resolve()
    outdir = Path(args.output_dir).resolve() if args.output_dir else root / "results/review"
    tables = Path(args.tables_dir).resolve() if args.tables_dir else root / "results/tables"
    outdir.mkdir(parents=True, exist_ok=True)
    tables.mkdir(parents=True, exist_ok=True)

    loaded = {dataset: load_results(root, dataset, config) for dataset, config in SOURCES.items()}
    values = defaultdict(dict)
    for result in loaded.values():
        values.update(result["values"])

    # ---- 1/2. coverage, common-question main table, all pairwise differences ----
    main_rows, available_rows, pairwise_rows, scope = [], [], [], {}
    for dataset, config in SOURCES.items():
        present = [m for m in ALL_METHODS if any(values.get((dataset, s, m)) for s in config["splits"])]
        for split in config["splits"]:
            audit = loaded[dataset]["splits"][split]
            for method in present:
                own = values[(dataset, split, method)]
                row = {"dataset": dataset, "split": split, "method": method,
                       "answer_slot": ANSWER_SLOTS[method], "scope": "all_available_for_method",
                       "n": len(own)}
                for i, metric in enumerate(METRICS):
                    row[metric] = fmt(mean(v[i] for v in own.values()))
                available_rows.append(row)
            common = sorted(set.intersection(*(set(values[(dataset, split, m)]) for m in present)))
            doc_ids = {key: key[2] for key in common}
            scope[(dataset, split)] = {"n": len(common), "n_docs": len(set(doc_ids.values())),
                                       "methods": present}
            for method in present:
                row = {"dataset": dataset, "split": split, "method": method,
                       "answer_slot": ANSWER_SLOTS[method],
                       "scope": "common_questions_all_methods", "n": len(common)}
                for i, metric in enumerate(METRICS):
                    row[metric] = fmt(mean(values[(dataset, split, method)][key][i] for key in common))
                main_rows.append(row)
            if config["pairwise"]:
                resamples = build_resamples(common, doc_ids, args.n_boot, args.seed)
                for method in present:
                    for reference in present:
                        if method == reference:
                            continue
                        for i, metric in enumerate(METRICS):
                            deltas = [values[(dataset, split, method)][key][i]
                                      - values[(dataset, split, reference)][key][i] for key in common]
                            row = {"dataset": dataset, "split": split, "method": method,
                                   "reference": reference, "metric": metric, "n": len(common),
                                   "n_docs": len(set(doc_ids.values())), "delta": fmt(mean(deltas))}
                            for mode, samples in resamples.items():
                                low, high = percentile_interval(
                                    [mean([deltas[j] for j in indices]) for indices in samples])
                                row[f"{mode}_ci95_low"] = fmt(low)
                                row[f"{mode}_ci95_high"] = fmt(high)
                            pairwise_rows.append(row)
    unified_rows = []
    for (dataset, split), info in scope.items():
        for key in sorted(values[(dataset, split, info["methods"][0])]):
            if any(key not in values[(dataset, split, m)] for m in info["methods"]):
                continue
            for method in info["methods"]:
                metric_values = values[(dataset, split, method)][key]
                unified_rows.append({
                    "dataset": dataset, "split": split, "doc_id": key[2], "question_id": key[3],
                    "method": method, "answer_slot": ANSWER_SLOTS[method],
                    "gold": json.dumps(loaded[dataset]["gold"].get(key, [])),
                    "top5": json.dumps(loaded[dataset]["top5"].get((dataset, split, method), {}).get(key, [])),
                    **{metric: fmt(metric_values[i]) for i, metric in enumerate(METRICS)}})
    missing_rows = []
    coverage_rows = []
    for (dataset, split), info in scope.items():
        for pipeline, item in loaded[dataset]["splits"][split]["pipelines"].items():
            coverage_rows.append({
                "dataset": dataset, "split": split, "pipeline": pipeline,
                "planned_n": item["planned_n"], "evaluated_n": item["evaluated_n"],
                "missing_n": item["missing_n"],
                "gold_source_counts": json.dumps(item["gold_source_counts"], ensure_ascii=False),
                "source_file": item["source"]})
    fields = ["dataset", "split", "method", "answer_slot", "scope", "n", *METRICS]
    write_csv(tables / "available_results.csv", fields, available_rows)
    write_csv(tables / "main_results.csv", fields, main_rows)
    write_csv(tables / "unified_rows.csv", [
        "dataset", "split", "doc_id", "question_id", "method", "answer_slot", "gold", "top5", *METRICS],
        unified_rows)
    write_csv(tables / "coverage.csv", [
        "dataset", "split", "pipeline", "planned_n", "evaluated_n", "missing_n",
        "gold_source_counts", "source_file"], coverage_rows)
    write_csv(tables / "pairwise_ci.csv", [
        "dataset", "split", "method", "reference", "metric", "n", "n_docs", "delta",
        "question_ci95_low", "question_ci95_high", "doc_cluster_ci95_low", "doc_cluster_ci95_high"],
        pairwise_rows)
    for (dataset, split), info in scope.items():
        if split != "test":
            continue
        write_csv(tables / f"main_{dataset}_test.csv", ["Method", "n", "Hit@1", "Hit@5", "MRR"], [{
            "Method": r["method"], "n": r["n"], "Hit@1": r["hit1"], "Hit@5": r["hit5"], "MRR": r["mrr"]}
            for r in main_rows if r["dataset"] == dataset and r["split"] == split])

    # ---- 3. replay every stored bootstrap file ----
    def classify(stored_splits, replayed_splits):
        """Compare only the splits a stored file actually contains.

        STALE: a point estimate differs, i.e. the rows changed after the file
        was written.  CI_DIFFERS: point estimates agree and only interval ends
        move, i.e. a different random stream (e.g. a skipped split).
        """
        differences = []
        for split, item in stored_splits.items():
            differences.extend(json_differences(item, replayed_splits.get(split), split))
        values = [d for d in differences if d["path"].endswith(".value")]
        return ("ok" if not differences else "STALE" if values else "CI_DIFFERS"), differences

    def stored_splits_of(stored):
        return stored.get("splits") or {k: v for k, v in stored.items() if k in ("dev", "test")}

    stored_ci, replay = {}, {}
    for dataset, config in SOURCES.items():
        for pipeline, spec in config["pipelines"].items():
            ci_path = root / spec["ci"]
            if not ci_path.exists():
                replay[spec["ci"]] = {"status": "missing_ci_file", "difference_n": 0, "differences": []}
                continue
            stored = read_json(ci_path)
            stored_ci[spec["ci"]] = stored
            stored_splits = stored_splits_of(stored)
            references = {split: item.get("reference") for split, item in stored_splits.items()}
            replayed = replay_s19(loaded[dataset]["raw"][pipeline],
                                  int(stored.get("n_boot", args.n_boot)), references)
            state, differences = classify(stored_splits, replayed["splits"])
            replay[spec["ci"]] = {
                "status": state, "algorithm": "s19", "eval_file": spec["eval"],
                "n_boot": int(stored.get("n_boot", args.n_boot)),
                "difference_n": len(differences), "differences": differences, "replayed": replayed}
    for dataset, config in SOURCES.items():
        for pair in PAIRWISE_FILES.get(dataset, []):
            ci_path = root / pair["ci"]
            if not all((root / p).exists() for p in (pair["a"][0], pair["b"][0], pair["ci"])):
                replay[pair["ci"]] = {"status": "missing_file", "difference_n": 0, "differences": []}
                continue
            stored = read_json(ci_path)
            stored_splits = stored_splits_of(stored)
            replayed = replay_s30(read_json(root / pair["a"][0]), pair["a"][1],
                                  read_json(root / pair["b"][0]), pair["b"][1],
                                  int(stored.get("n_boot", args.n_boot)))
            state, differences = classify(stored_splits, replayed["splits"])
            replay[pair["ci"]] = {
                "status": state, "algorithm": "s30",
                "eval_file": f"{pair['a'][0]} + {pair['b'][0]}",
                "n_boot": int(stored.get("n_boot", args.n_boot)),
                "difference_n": len(differences), "differences": differences, "replayed": replayed}

    # ---- 4. final_main_results.csv, cell by cell ----
    final_rows = []
    final_path = root / "results/final_main_results.csv"
    if final_path.exists():
        with final_path.open(encoding="utf-8", newline="") as f:
            published = list(csv.DictReader(f))
        for number, row in enumerate(published, start=2):
            dataset = FINAL_LABELS.get(row["dataset"])
            method = FINAL_METHODS.get(row["dataset"], {}).get(row["method"])
            pipeline = FINAL_SOURCE.get(row["dataset"], {}).get(row["method"])
            item = {"line": number, "dataset": row["dataset"], "method": row["method"],
                    "split": row["split"]}
            if dataset is None or method is None or pipeline is None:
                item["status"] = "UNMAPPED_ROW"
                final_rows.append(item)
                continue
            split = row["split"]
            spec = SOURCES[dataset]["pipelines"][pipeline]
            raw_name = spec["methods"][method]
            own = {key: v for key, v in loaded[dataset]["by_pipeline"].get((pipeline, method), {}).items()
                   if key[1] == split}
            item.update({
                "internal_method": method, "answer_slot": ANSWER_SLOTS[method],
                "ci_file": spec["ci"], "n_published": int(row["n"]), "n_recomputed": len(own),
                "n_ok": int(row["n"]) == len(own), "metrics": {}})
            for i, metric in enumerate(METRICS):
                published_point = float(row[metric])
                recomputed = mean(v[i] for v in own.values())
                stored_cell = cell(stored_ci.get(spec["ci"], {}), split, raw_name, metric)
                replayed_cell = cell(replay.get(spec["ci"], {}).get("replayed", {}), split, raw_name, metric)
                published_ci = json.loads(row[f"{metric}_ci95"])
                corrected = replayed_cell["ci95"] if replayed_cell else None
                item["metrics"][metric] = {
                    "published_point": published_point,
                    "recomputed_point": round(recomputed, 4),
                    "point_ok": abs(published_point - recomputed) <= 0.00051,
                    "published_ci95": published_ci,
                    "stored_ci_value": stored_cell["value"] if stored_cell else None,
                    "replayed_ci95": corrected,
                    "ci_file_ok": (stored_cell == replayed_cell) if stored_cell and replayed_cell else None,
                    "published_ci_ok": (all(abs(a - b) < 1e-9 for a, b in zip(published_ci, corrected))
                                        if corrected is not None else None),
                }
            item["status"] = "ok" if (
                item["n_ok"] and all(m["point_ok"] and m["published_ci_ok"] for m in item["metrics"].values())
            ) else "DIFFERENCE"
            final_rows.append(item)

    # ---- 5. gold v1 -> v2 ----
    git_dir = resolve_git_dir(root, args.git_dir)
    impact = {dataset: gold_impact(dataset, config, loaded[dataset], values, git_dir, args.v1_ref)
              for dataset, config in SOURCES.items()}
    dual_impact = {"mmlongbench_doc": gold_impact(
        "mmlongbench_doc", SOURCES["mmlongbench_doc"], loaded["mmlongbench_doc"], values,
        git_dir, args.dual_ref, files_key="dual")}
    protocol = (root / "configs/frozen_protocol.yaml")
    found = re.search(r"^\s*mmlongbench_gold_base:\s*(\S+)",
                      protocol.read_text(encoding="utf-8") if protocol.exists() else "", re.M)
    gold_base = found.group(1) if found else "dual"

    # ---- 6. the same retrieval method is stored in several files ----
    shared_check = []
    for dataset, config in SOURCES.items():
        producers = defaultdict(list)
        for pipeline, spec in config["pipelines"].items():
            for method in spec["methods"]:
                if (pipeline, method) in loaded[dataset]["by_pipeline"]:
                    producers[method].append(pipeline)
        for split in config["splits"]:
            for method, pipelines in producers.items():
                if len(pipelines) < 2:
                    continue
                cells = {p: loaded[dataset]["by_pipeline"][(p, method)] for p in pipelines}
                keys = set.intersection(*(set(c) for c in cells.values()))
                keys = {key for key in keys if key[1] == split}
                differing = [key for key in sorted(keys)
                             if len({cells[p][key] for p in pipelines}) > 1]
                sides = defaultdict(list)
                for pipeline in pipelines:  # group the files by the values they store
                    sides[tuple(cells[pipeline][differing[0]]) if differing else ()].append(pipeline)
                shared_check.append({
                    "dataset": dataset, "split": split, "method": method, "files": pipelines,
                    "sides": list(sides.values()),
                    "n_compared": len(keys), "n_differing": len(differing),
                    "example": None if not differing else {
                        "doc_id": differing[0][2], "question_id": differing[0][3],
                        "values": {p: cells[p][differing[0]] for p in pipelines}}})

    # ---- 7. does Hit@5 separate the rerankers at all? ----
    saturation = []
    for (dataset, split), info in scope.items():
        for a, b in (("zeroshot_none", "mixed_gen"), ("zeroshot_none", "qasper_only_gen"),
                     ("mixed_gen", "dense")):
            if a not in info["methods"] or b not in info["methods"]:
                continue
            va, vb = values[(dataset, split, a)], values[(dataset, split, b)]
            keys = sorted(set(va) & set(vb))
            same = [k for k in keys if va[k][1] == vb[k][1]]
            saturation.append({
                "dataset": dataset, "split": split, "a": a, "b": b, "n": len(keys),
                "hit5_identical_n": len(same),
                "hit5_identical_rate": round(len(same) / len(keys), 4) if keys else None})

    # ---- summaries ----
    stale_files = {path: item["difference_n"] for path, item in replay.items()
                   if item["status"] == "STALE"}
    ci_noise_files = [path for path, item in replay.items() if item["status"] == "CI_DIFFERS"]
    missing_files = [path for path, item in replay.items()
                     if item["status"].startswith("missing")]
    point_problems = [{"line": r["line"], "dataset": r["dataset"], "method": r["method"], "metric": m}
                      for r in final_rows if "metrics" in r
                      for m, c in r["metrics"].items() if not c["point_ok"]]
    n_problems = [{"line": r["line"], "dataset": r["dataset"], "method": r["method"],
                   "published": r["n_published"], "recomputed": r["n_recomputed"]}
                  for r in final_rows if "metrics" in r and not r["n_ok"]]
    ci_problems = [{"line": r["line"], "dataset": r["dataset"], "method": r["method"], "metric": m,
                    "published_ci95": c["published_ci95"], "replayed_ci95": c["replayed_ci95"],
                    "ci_file": r["ci_file"]}
                   for r in final_rows if "metrics" in r
                   for m, c in r["metrics"].items() if c["published_ci_ok"] is False]
    unmapped = [r for r in final_rows if r.get("status") == "UNMAPPED_ROW"]
    empty_gold = {f"{dataset}/{split}": loaded[dataset]["splits"][split]["empty_gold_questions"]
                  for dataset, config in SOURCES.items() for split in config["splits"]
                  if loaded[dataset]["splits"][split]["empty_gold_questions"]}
    gold_mismatch_n = {f"{dataset}/{split}": len(loaded[dataset]["splits"][split]["gold_mismatches"])
                       for dataset, config in SOURCES.items() for split in config["splits"]}
    shared_problems = [c for c in shared_check if c["n_differing"]]
    status = "pass" if (final_rows and not stale_files and not point_problems
                        and not n_problems and not ci_problems and not unmapped and not missing_files
                        and not shared_problems and not any(gold_mismatch_n.values())
                        ) else "differences_found"
    report = {
        "script": "scripts/zhang_audit_main_results.py",
        "gold_caliber": f"official-v2 ({gold_base}) for MMLongBench-Doc; dual baseline {args.dual_ref}",
        "gold_dual_current": dual_impact,
        "n_boot": args.n_boot, "seed": args.seed, "status": status,
        "common_scope": {f"{d}/{s}": info for (d, s), info in scope.items()},
        "coverage": coverage_rows,
        "gold_mismatch_n": gold_mismatch_n,
        "empty_gold_questions": empty_gold,
        "main_table": main_rows,
        "shared_retrieval_consistency": shared_check,
        "hit5_saturation": saturation,
        "bootstrap_replay": {path: {k: v for k, v in item.items() if k not in ("replayed", "differences")}
                             for path, item in replay.items()},
        "bootstrap_replay_differences": {path: item.get("differences", [])
                                         for path, item in replay.items() if item.get("differences")},
        "final_table": final_rows,
        "final_table_problems": {"point": point_problems, "n": n_problems, "ci": ci_problems,
                                 "unmapped": unmapped},
        "gold_v1_v2": impact,
    }
    with (outdir / "main_results_crosscheck.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    check_fields = ["dataset", "method", "status", "n_published", "n_recomputed"]
    for metric in METRICS:
        check_fields += [f"{metric}_published", f"{metric}_recomputed",
                         f"{metric}_ci_published", f"{metric}_ci_replayed"]
    check_rows = []
    for r in final_rows:
        flat = {"dataset": r["dataset"], "method": r.get("method"), "status": r.get("status"),
                "n_published": r.get("n_published"), "n_recomputed": r.get("n_recomputed")}
        for metric in METRICS:
            c = r.get("metrics", {}).get(metric, {})
            flat[f"{metric}_published"] = c.get("published_point")
            flat[f"{metric}_recomputed"] = c.get("recomputed_point")
            flat[f"{metric}_ci_published"] = json.dumps(c.get("published_ci95"))
            flat[f"{metric}_ci_replayed"] = json.dumps(c.get("replayed_ci95"))
        check_rows.append(flat)
    write_csv(tables / "final_table_check.csv", check_fields, check_rows)
    impact_rows = []
    for dataset, entry in impact.items():
        for split, item in entry["splits"].items():
            for q in item["changed_questions"]:
                impact_rows.append({
                    "dataset": dataset, "split": split, "doc_id": q["doc_id"], "question": q["question"],
                    "evidence_pages": json.dumps(q["evidence_pages"]), "gold_v1": json.dumps(q["gold_v1"]),
                    "gold_v2": json.dumps(q["gold_v2"]), "disjoint": q["disjoint"],
                    "hit1_v1_v2": json.dumps(q["hit1_v1_v2"])})
    write_csv(tables / "gold_v1_v2_impact.csv", [
        "dataset", "split", "doc_id", "question", "evidence_pages", "gold_v1", "gold_v2",
        "disjoint", "hit1_v1_v2"], impact_rows)
    impact_rows = []
    for dataset, entry in dual_impact.items():
        for split, item in entry["splits"].items():
            for q in item["changed_questions"]:
                impact_rows.append({
                    "dataset": dataset, "split": split, "doc_id": q["doc_id"], "question": q["question"],
                    "evidence_pages": json.dumps(q["evidence_pages"]), "gold_dual": json.dumps(q["gold_v1"]),
                    "gold_current": json.dumps(q["gold_v2"]), "disjoint": q["disjoint"],
                    "hit1_dual_current": json.dumps(q["hit1_v1_v2"])})
    write_csv(tables / "gold_dual_current_impact.csv", [
        "dataset", "split", "doc_id", "question", "evidence_pages", "gold_dual", "gold_current",
        "disjoint", "hit1_dual_current"], impact_rows)

    # ---- markdown summary ----
    L = [f"# 固定切片主表独立复核（MMLongBench-Doc 当前主表口径 {gold_base}）", "",
         "由 `scripts/zhang_audit_main_results.py` 从逐题结果重新计算，再与仓库已发布的汇总逐格比对；"
         "脚本只读实验输出，不改写任何结果。完整检查项见 `main_results_crosscheck.json`，"
         f"bootstrap 次数 {args.n_boot}，随机种子 {args.seed}。", "",
         f"**总体状态：`{status}`**", "",
         "## 1. 覆盖与分母", "",
         "| 数据集 | split | 计划 | 共同题目 | 文档数 | 各管线实际评测 | 跨管线金标不一致 | 空金标题 |",
         "| --- | --- | ---: | ---: | ---: | --- | ---: | ---: |"]
    for (dataset, split), info in scope.items():
        audit = loaded[dataset]["splits"][split]
        evaluated = "，".join(f"{p}={i['evaluated_n']}" for p, i in audit["pipelines"].items())
        L.append(f"| {SOURCES[dataset]['label']} | {split} | {audit['planned_n']} | {info['n']} | "
                 f"{info['n_docs']} | {evaluated} | {len(audit['gold_mismatches'])} | "
                 f"{len(audit['empty_gold_questions'])} |")
    if shared_check:
        L += ["", "同一个检索方法（BM25 / TF-IDF / RRF）被写进了多个结果文件。它们的逐题指标应当完全相同，"
              "否则并排比较时取自不同文件的行就不可比。", "",
              "| 数据集 | split | 方法 | 所在文件 | 比较题数 | 逐题不一致 |",
              "| --- | --- | --- | --- | ---: | ---: |"]
        for c in shared_check:
            L.append(f"| {SOURCES[c['dataset']]['label']} | {c['split']} | {METHOD_LABELS[c['method']]} | "
                     f"{'、'.join(c['files'])} | {c['n_compared']} | {c['n_differing']} |")
    L += ["", "## 2. 共同题目主表（test）", "",
          "所有方法在同一组题目上计算；MMLongBench 与 QASPER 的证据单位不同，不合并。", ""]
    for (dataset, split), info in scope.items():
        if split != "test":
            continue
        L += [f"### {SOURCES[dataset]['label']}（n={info['n']}）", "",
              "| 方法 | 答案槽 | Hit@1 | Hit@5 | MRR |", "| --- | --- | ---: | ---: | ---: |"]
        for method in MAIN_METHODS:
            if method not in info["methods"]:
                continue
            row = next(r for r in main_rows if r["dataset"] == dataset and r["split"] == split
                       and r["method"] == method)
            L.append(f"| {METHOD_LABELS[method]} | {ANSWER_SLOTS[method]} | {float(row['hit1']):.4f} | "
                     f"{float(row['hit5']):.4f} | {float(row['mrr']):.4f} |")
        L.append("")
    L += ["## 3. 与 `results/final_main_results.csv` 的逐格比对", ""]
    if not final_rows:
        L.append("未找到 `final_main_results.csv`，跳过。")
    else:
        L += [f"- 点估计：{len(final_rows) - len(unmapped)} 行 × 3 个指标中，与逐题重算不一致 **{len(point_problems)}** 处"
              f"（按发布时的三位小数比较）。",
              f"- 样本数 n：不一致 **{len(n_problems)}** 行。",
              f"- 置信区间：与“用当前逐题结果重跑 s19 得到的区间”不一致 **{len(ci_problems)}** 处。", ""]
        if ci_problems:
            L += ["| 行 | 数据集 | 方法 | 指标 | 发布的 CI | 按当前结果应为 | 来源 bootstrap 文件 |",
                  "| ---: | --- | --- | --- | --- | --- | --- |"]
            for c in ci_problems:
                L.append(f"| {c['line']} | {c['dataset']} | {c['method']} | {c['metric']} | "
                         f"{c['published_ci95']} | {c['replayed_ci95']} | `{c['ci_file']}` |")
            L.append("")
    L += ["## 4. bootstrap 文件回放", "",
          "用项目自己的 `s19_bootstrap_ci.py` / `s30_compare_methods_ci.py` 算法、相同种子和调用顺序，"
          "对各 CI 文件对应的当前逐题结果重新运行。`ok`：与存档完全相同；`STALE`：点估计都对不上，"
          "说明评测重跑后这个 CI 文件没有重新生成，以它为来源的区间全部失效；`CI_DIFFERS`：点估计一致、"
          "只有区间端点有微小差别（随机流位置不同），不影响结论。", "",
          "| bootstrap 文件 | 对应的逐题结果 | 状态 | 不一致的单元格数 |", "| --- | --- | --- | ---: |"]
    for path, item in replay.items():
        L.append(f"| `{path}` | `{item.get('eval_file', '')}` | {item['status']} | "
                 f"{item.get('difference_n', 0)} |")
    L.append("")
    L += ["## 5. 关键配对比较（test）", "",
          "差值 = 前者 − 后者；方括号内为 95% bootstrap 区间，题目级按题重采样，文档聚类按 doc_id 整篇重采样。", ""]
    for (dataset, split), info in scope.items():
        if split != "test" or not SOURCES[dataset]["pairwise"]:
            continue
        L += [f"### {SOURCES[dataset]['label']}（n={info['n']}）", "",
              "| 比较 | ΔHit@1 [题目级] | ΔHit@1 [文档聚类] | ΔMRR [题目级] | ΔHit@5 [题目级] |",
              "| --- | --- | --- | --- | --- |"]
        for method, reference, title in KEY_COMPARISONS:
            if method not in info["methods"] or reference not in info["methods"]:
                continue
            cells = []
            for metric, mode in (("hit1", "question"), ("hit1", "doc_cluster"), ("mrr", "question"),
                                 ("hit5", "question")):
                row = next(r for r in pairwise_rows if r["dataset"] == dataset and r["split"] == split
                           and r["method"] == method and r["reference"] == reference and r["metric"] == metric)
                cells.append(f"{float(row['delta']):+.4f} "
                             f"{interval_text(float(row[f'{mode}_ci95_low']), float(row[f'{mode}_ci95_high']))}")
            L.append(f"| {title} | " + " | ".join(cells) + " |")
        L.append("")
    if saturation:
        L += ["Hit@5 的区分度（test）：", ""]
        for s in saturation:
            if s["split"] != "test":
                continue
            L.append(f"- {SOURCES[s['dataset']]['label']}：{METHOD_LABELS[s['a']]} 与 {METHOD_LABELS[s['b']]} 的 "
                     f"Hit@5 在 {s['hit5_identical_n']}/{s['n']} 题上相同"
                     f"（{s['hit5_identical_rate']:.0%}）。")
        L += ["", ""]
    L += ["## 6. 答案槽与 oracle（test，仅供参考）", "",
          "gen 槽是运行时设置（模型看到自己生成的答案）；none 槽不看答案；gold oracle 槽把金标答案喂给模型，"
          "只在 dev/test 上作为上限参考，不是运行时方法，不能进入主表。", "",
          "| 数据集 | 方法 | Hit@1 | Hit@5 | MRR |", "| --- | --- | ---: | ---: | ---: |"]
    for (dataset, split), info in scope.items():
        if split != "test":
            continue
        for method in ("zeroshot_none", "zeroshot_oracle", "qasper_only_none", "qasper_only_gen",
                       "mixed_none", "mixed_gen"):
            if method not in info["methods"]:
                continue
            row = next(r for r in main_rows if r["dataset"] == dataset and r["split"] == split
                       and r["method"] == method)
            L.append(f"| {SOURCES[dataset]['label']} | {METHOD_LABELS[method]} | {float(row['hit1']):.4f} | "
                     f"{float(row['hit5']):.4f} | {float(row['mrr']):.4f} |")
    def impact_section(heading, intro, blocks):
        out = ["", f"## {heading}", "", intro, ""]
        for dataset, entry in blocks.items():
            if entry["status"] != "verified":
                out += [f"- **{SOURCES[dataset]['label']}**：未验证（{entry['reason']}）"]
                continue
            for split, item in entry["splits"].items():
                size = item["gold_pages_per_question"]
                out += [f"### {SOURCES[dataset]['label']} {split}（比较 {item['n_compared']} 题）", "",
                        f"- 金标变化 **{item['gold_changed_n']}** 题；与当前金标完全无交集 "
                        f"**{item['gold_disjoint_n']}** 题；与官方证据页原值无交集 "
                        f"**{item['v1_disjoint_with_official_pages_as_indexed_n']}** 题。",
                        f"- 每题金标页数：基线口径平均 **{size['v1_mean']}** 页（最多 {size['v1_max']} 页），"
                        f"当前口径平均 **{size['v2_mean']}** 页（最多 {size['v2_max']} 页）。",
                        "", "| 方法 | n | 基线 Hit@1 → 当前 | 基线 Hit@5 → 当前 | 基线 MRR → 当前 | Hit@1 翻转题数 |",
                        "| --- | ---: | --- | --- | --- | --- |"]
                for m in item["methods"]:
                    out.append(f"| {METHOD_LABELS[m['method']]} | {m['n']} | {m['v1_hit1']:.4f} → {m['v2_hit1']:.4f} | "
                               f"{m['v1_hit5']:.4f} → {m['v2_hit5']:.4f} | {m['v1_mrr']:.4f} → {m['v2_mrr']:.4f} | "
                               f"{m['hit1_changed_questions']} |")
                out.append("")
        return out

    L += impact_section(
        f"7. gold 口径 v1 → 当前口径（MMLongBench-Doc 为 {gold_base}）的影响",
        f"v1 文件取自 git 历史 `{args.v1_ref}`，当前口径为工作区结果（冻结协议 "
        f"`mmlongbench_gold_base: {gold_base}`）；QASPER 的金标口径没有变过。“金标变化”指该题金标页集合不同，"
        "“完全无交集”指两种口径的金标没有任何共同页；“与官方证据页原值无交集”指 v1 金标与数据集 "
        "`evidence_pages` 的数字直接当作页号比较。", impact)
    L += impact_section(
        f"7b. dual → 当前口径（{gold_base}）的影响（MMLongBench-Doc）",
        f"dual 文件取自 git 历史 `{args.dual_ref}`，当时主表采用 dual（官方证据页及其前一页都算金标）；"
        f"当前主表只保留官方页的前一页（{gold_base}）。这是主表数字在 2026-12-08 前后不同的原因。", dual_impact)
    L += ["逐题变化清单见本地 `results/tables/gold_v1_v2_impact.csv` 与 `gold_dual_current_impact.csv`。",
          "", "## 8. 需要处理", ""]
    notes = []
    for path, count in stale_files.items():
        notes.append(f"- bootstrap 文件 `{path}` 与当前逐题结果不一致（{count} 个单元格）：评测重跑后没有重新生成，"
                     "以它为来源的 CI 都不能继续使用。")
    if point_problems:
        notes.append(f"- `final_main_results.csv` 有 {len(point_problems)} 处点估计与逐题重算不一致，见上表。")
    if ci_problems:
        notes.append(f"- `final_main_results.csv` 有 {len(ci_problems)} 个 CI 需要按上表“应为”一列更正"
                     "（先重新生成对应的 bootstrap 文件，再运行 `s25_build_final_results.py`）。")
    for name, questions in empty_gold.items():
        for q in questions:
            notes.append(f"- {name} 有一题金标为空（`{q['doc_id']}`：“{q['question']}”，官方证据页 "
                         f"{q['evidence_pages']}）：任何方法都无法命中，却计入分母；应作为数据异常单独说明。")
    for name, count in gold_mismatch_n.items():
        if count:
            notes.append(f"- {name} 有 {count} 题在不同管线中的金标不一致，需要先统一金标再比较。")
    if unmapped:
        notes.append(f"- `final_main_results.csv` 有 {len(unmapped)} 行的方法名无法对应到任何结果文件，"
                     "请更新本脚本 FINAL_METHODS / FINAL_SOURCE。")
    for path in missing_files:
        notes.append(f"- 找不到 `{path}` 或它对应的评测文件，无法回放。")
    sides_notes = defaultdict(list)
    for c in shared_problems:
        sides_notes[(c["dataset"], c["split"], " / ".join("、".join(g) for g in c["sides"]))].append(
            f"{METHOD_LABELS[c['method']]} {c['n_differing']}")
    for (dataset, split, sides), items in sides_notes.items():
        notes.append(f"- {SOURCES[dataset]['label']} {split}：同一检索方法在不同结果文件中的逐题指标不同"
                     f"（{sides} 两批文件；" + "、".join(items) + " 题不同），并排比较时应统一取同一批文件。")
    L += notes or ["- 未发现不一致。"]
    L.append("")
    (outdir / "main_results_crosscheck.md").write_text("\n".join(L), encoding="utf-8")
    print(json.dumps({
        "status": status,
        "output_dir": str(outdir), "tables_dir": str(tables),
        "common_n": {f"{d}/{s}": info["n"] for (d, s), info in scope.items()},
        "main_rows": len(main_rows), "pairwise_rows": len(pairwise_rows),
        "stale_bootstrap_files": stale_files,
        "ci_noise_bootstrap_files": ci_noise_files,
        "shared_retrieval_differences": [
            f"{c['dataset']}/{c['split']}/{c['method']}: {c['n_differing']}" for c in shared_problems],
        "final_table_point_problems": len(point_problems),
        "final_table_ci_problems": len(ci_problems),
        "gold_v1_v2": {d: {s: {"changed": i["gold_changed_n"], "disjoint": i["gold_disjoint_n"],
                               "n": i["n_compared"]}
                           for s, i in e["splits"].items() if e["status"] == "verified"}
                       for d, e in impact.items()},
        "gold_dual_current": {d: {s: {"changed": i["gold_changed_n"], "disjoint": i["gold_disjoint_n"],
                                      "n": i["n_compared"]}
                              for s, i in e["splits"].items() if e["status"] == "verified"}
                          for d, e in dual_impact.items()},
        "gold_base": gold_base,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
