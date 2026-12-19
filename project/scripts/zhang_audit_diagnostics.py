#!/usr/bin/env python
"""Independent audit of the diagnostic numbers quoted in the report draft.

Each section recomputes one block of the report from the raw files and compares
it with the published summary:

  A2   redundancy screening of the 53 audit candidates
  A3   counterfactual-gate pilot (19 questions)
  A6   prompt-refusal ablation (76 pairs of outputs)
  the sliding-window experiments (mixed strict1, historical mixed dual, zero-shot control)
  unanswerable-question risk (40 questions)
  training and dataset counts, and the split isolation that can be checked
  document-length strata (dev+test pooled versus test only), for every method
  gold-base sensitivity (dual / strict1 / strict0)
  the current retrieval-only Evidence Court case pack

The script only reads experiment outputs and needs the standard library alone;
the per-question rows of every method come from zhang_audit_main_results.py.

Usage (from project/):
    python -I scripts/zhang_audit_diagnostics.py [--n-boot 2000]
"""
import argparse
import csv
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import zhang_audit_main_results as main_audit  # noqa: E402
from answer_labels import classify_answer as classify_response_form  # noqa: E402

DEFAULT_ROOT = SCRIPT_DIR.parent
METRICS = ("hit1", "hit5", "mrr")
SEED = 2024201433
WORLDS = ("plus", "del", "swap", "benign")
BASE, SLIDING = "baseline_finetuned_gen", "sliding_finetuned_gen"
DUAL_REF = "cbfc2b7"  # last main commit whose main table used the dual gold caliber
LENGTH_ORDER = ("short (≤20)", "medium (21–100)", "long (>100)")
LENGTH_METHODS = (
    ("bm25", "BM25"), ("tfidf_proxy", "TF-IDF"), ("rrf_tfidf", "RRF(BM25+TF-IDF)"),
    ("dense", "Dense"), ("zeroshot_none", "零样本 Cross-Encoder(none 槽)"),
    ("qasper_only_gen", "QASPER-only 微调(gen 槽)"), ("qasper_only_none", "QASPER-only 微调(none 槽)"),
    ("mixed_gen", "混合微调(gen 槽)"), ("mixed_none", "混合微调(none 槽)"))
LENGTH_PAIRS = (("mixed_gen", "rrf_tfidf"), ("mixed_gen", "zeroshot_none"),
                ("mixed_none", "zeroshot_none"), ("zeroshot_none", "rrf_tfidf"))


def load(root, relative):
    with (root / relative).open(encoding="utf-8") as f:
        return json.load(f)


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def norm(value):
    """Normalization used by s23_run_a2_a3_a6.py."""
    return re.sub(r"[%$€£'\"\s(),.]+", "", str(value or "")).lower()


def is_refusal(value):
    return classify_response_form(value) in {"literal_refusal", "substantive_refusal"}


def parse_answer(raw):
    if not raw:
        return ""
    try:
        obj = json.loads(str(raw))
        if isinstance(obj, dict):
            return str(obj.get("answer", ""))
    except ValueError:
        pass
    return str(raw)


def ci_as_project(values, rng, n_boot):
    """ci() of s27_bootstrap_sliding_ci.py, with its rounding."""
    if not values:
        return {"value": 0.0, "ci95": [0.0, 0.0]}
    n = max(1, len(values))
    randrange, pick = rng.randrange, list(values).__getitem__
    boots = []
    for _ in range(n_boot):
        boots.append(sum(map(pick, [randrange(n) for _ in range(n)])) / n)
    boots.sort()
    return {"value": round(sum(values) / n, 4),
            "ci95": [round(boots[int(0.025 * n_boot)], 4),
                     round(boots[min(int(0.975 * n_boot), n_boot - 1)], 4)]}


def json_differences(actual, expected, path=""):
    differences = []
    if isinstance(actual, dict) and isinstance(expected, dict):
        for key in sorted(set(actual) | set(expected)):
            differences.extend(json_differences(actual.get(key), expected.get(key), f"{path}.{key}"))
    elif actual != expected:
        differences.append({"path": path.strip("."), "stored": actual, "replayed": expected})
    return differences


def replay_s27(data, n_boot):
    """Re-run s27_bootstrap_sliding_ci.py on the file's current rows."""
    rng = random.Random(SEED)
    result = {"splits": {}}
    for split in ("dev", "test"):
        rows = [r for r in data["rows"] if r["split"] == split]
        if not rows:
            continue
        out = {"n": len(rows), "absolute": {}, "delta_sliding_minus_baseline": {}}
        for label in (BASE, SLIDING):
            out["absolute"][label] = {
                metric: ci_as_project([r["metrics"][label][i] for r in rows], rng, n_boot)
                for i, metric in enumerate(METRICS)}
        for i, metric in enumerate(METRICS):
            out["delta_sliding_minus_baseline"][metric] = ci_as_project(
                [r["metrics"][SLIDING][i] - r["metrics"][BASE][i] for r in rows], rng, n_boot)
        result["splits"][split] = out
    return result


def page_bin(pages):
    return "short (≤20)" if pages <= 20 else "medium (21–100)" if pages <= 100 else "long (>100)"


def grouped(rows, key):
    buckets = defaultdict(list)
    for row in rows:
        buckets[key(row)].append(row)
    return [{"group": group, "n": len(items),
             "hit1": round(mean(r["hit1"] for r in items), 4),
             "hit5": round(mean(r["hit5"] for r in items), 4)}
            for group, items in sorted(buckets.items())]


# --------------------------------------------------------------------------
def audit_a2(root):
    audit = load(root, "results/raw/audit_refresh/audit_candidates.json")
    rows = audit["all_rows"]
    recount = dict(sorted(Counter(r["status"] for r in rows).items()))
    pool = load(root, "data_splits/audit_pool.json")
    a2 = load(root, "results/raw/ablation_a2_a3_a6/ablation_results.json")["a2"]
    legacy_path = root / "results/raw/audit_candidates.json"
    legacy = load(root, "results/raw/audit_candidates.json") if legacy_path.exists() else None
    return {
        "rows_n": len(rows), "recounted_status": recount, "published_status": audit["status_counts"],
        "status_match": recount == audit["status_counts"],
        "redundancy_rate": round(recount.get("redundant_support", 0) / max(len(rows), 1), 3),
        "gate": audit["gate"], "audit_pool_count": pool.get("count"),
        "audit_pool_docs": pool.get("n_docs"),
        "ablation_file": {k: a2.get(k) for k in (
            "audit_pool_n", "redundancy_marked_n", "redundancy_coverage", "screening_ran",
            "primary_metric_estimable", "valid_candidates", "minimum_valid_candidates", "estimable")},
        "estimable_matches_gate": a2.get("estimable") == audit["gate"].get("pass_ge20"),
        "legacy_v1_file": None if legacy is None else {
            "path": "results/raw/audit_candidates.json", "gate": legacy.get("gate"),
            "status_counts": legacy.get("status_counts"),
            "archival_status": legacy.get("archival_status"),
            "current_version": legacy.get("current_version")},
    }


def audit_a3(root):
    a3 = load(root, "results/raw/ablation_a2_a3_a6/ablation_results.json")["a3"]
    rows = a3["rows"]
    valid = [r for r in rows if r["swap_valid_proxy"]]
    persistent_valid = [r for r in valid if r["answer_unchanged"]]
    persistent_refusals = [r for r in persistent_valid if r["persistent_refusal"]]
    persistent_concrete = [r for r in persistent_valid
                           if r["plus_answer_category"] == "concrete_nonrefusal_output"]
    groups = {
        "proxy_valid_persistent_refusal": persistent_refusals,
        "proxy_valid_persistent_concrete_noop": [r for r in persistent_concrete
                                                  if not r["actual_context_changed"]],
        "proxy_valid_persistent_concrete_with_other_page_support": [r for r in persistent_concrete
                                                                      if r["actual_context_changed"]
                                                                      and r["original_answer_in_other_swap_pages"]],
        "clean_persistent_conflict_candidate": [r for r in rows
                                                 if r["clean_persistent_conflict_candidate"]],
    }
    recomputed = {
        "n": len(rows), "proxy_valid_n": len(valid),
        "proxy_valid_rate": round(len(valid) / max(len(rows), 1), 3),
        "proxy_valid_but_noop_n": sum(not r["actual_context_changed"] for r in valid),
        "proxy_valid_and_changed_n": sum(r["actual_context_changed"] for r in valid),
        "proxy_persistent_n": len(persistent_valid),
        "persistent_refusal_n": len(persistent_refusals),
        "persistent_concrete_noop_n": len(groups["proxy_valid_persistent_concrete_noop"]),
        "persistent_concrete_changed_with_redundant_support_n": len(
            groups["proxy_valid_persistent_concrete_with_other_page_support"]),
        "clean_persistent_conflict_candidate_n": len(groups["clean_persistent_conflict_candidate"]),
        "rule_routed_to_refusal_n": sum(r["counterfactual_gate_action"] == "refuse" for r in rows),
    }
    published = {k: a3.get(k) for k in recomputed}
    return {
        "recomputed": recomputed, "published": published,
        "match": all(recomputed[k] == published[k] for k in recomputed),
        "persistent_breakdown": {name: [r["qid"] for r in items] for name, items in groups.items()},
        "persistent_breakdown_n": {name: len(items) for name, items in groups.items()},
        "output_changed_after_context_change": [r["qid"] for r in valid
                                                 if r["actual_context_changed"] and not r["answer_unchanged"]],
    }


def audit_a6(root):
    ablation = load(root, "results/raw/ablation_a2_a3_a6/ablation_results.json")
    qids = [r["qid"] for r in ablation["a3"]["rows"]]
    raw_dir = root / "results/raw/ablation_a2_a3_a6/raw"
    pairs, missing = [], []
    for qid in qids:
        for world in WORLDS:
            paths = {arm: raw_dir / f"{qid}__{world}__{arm}.json" for arm in ("normal", "prompt_refusal")}
            if not all(p.exists() for p in paths.values()):
                missing.append(f"{qid}__{world}")
                continue
            normal, refusal = (load(root, p.relative_to(root)) for p in paths.values())
            na, pa = parse_answer(normal.get("raw")), parse_answer(refusal.get("raw"))
            pairs.append({
                "qid": qid, "world": world, "normal_answer": na, "prompt_answer": pa,
                "raw_identical": normal.get("raw") == refusal.get("raw"),
                "answer_identical": na == pa,
                "answer_norm_identical": norm(na) == norm(pa),
                "normal_refusal": is_refusal(na), "prompt_refusal": is_refusal(pa),
                "prompt_tokens_differ": (normal.get("usage") or {}).get("prompt_tokens")
                != (refusal.get("usage") or {}).get("prompt_tokens")})
    by_world = {}
    for world in WORLDS:
        items = [p for p in pairs if p["world"] == world]
        by_world[world] = {
            "n": len(items),
            "normal_refusal_rate": round(mean(p["normal_refusal"] for p in items), 3),
            "prompt_refusal_rate": round(mean(p["prompt_refusal"] for p in items), 3),
            "raw_identical_n": sum(p["raw_identical"] for p in items),
            "answer_identical_n": sum(p["answer_identical"] for p in items)}
    published = {w: {k: v.get(k) for k in ("n", "normal_refusal_rate", "prompt_refusal_rate")}
                 for w, v in ablation["a6"]["by_world"].items()}
    match = all(by_world[w][k] == published[w][k] for w in by_world for k in published[w])
    differing = [p for p in pairs if not p["answer_norm_identical"]]

    def digits(text):
        return re.sub(r"\D", "", text)

    # Same digits on both sides => only the surface format changed.
    value_changed = [p for p in differing if digits(p["normal_answer"]) != digits(p["prompt_answer"])]
    format_only = [p for p in differing if p not in value_changed]
    return {
        "value_changed_pairs_n": len(value_changed),
        "value_changed_questions": sorted({p["qid"] for p in value_changed}),
        "format_only_pairs_n": len(format_only),
        "pairs_n": len(pairs), "missing_files": missing,
        "raw_identical_n": sum(p["raw_identical"] for p in pairs),
        "answer_text_identical_n": sum(p["answer_identical"] for p in pairs),
        "answer_changed_after_normalization_n": len(differing),
        "new_refusals_with_prompt_n": sum(p["prompt_refusal"] and not p["normal_refusal"] for p in pairs),
        "lost_refusals_with_prompt_n": sum(p["normal_refusal"] and not p["prompt_refusal"] for p in pairs),
        "prompt_tokens_differ_n": sum(p["prompt_tokens_differ"] for p in pairs),
        "by_world": by_world, "published_by_world": published, "match": match,
        "changed_pairs": [{k: p[k] for k in ("qid", "world", "normal_answer", "prompt_answer")}
                          | {"answer_value_changed": p in value_changed} for p in differing],
    }


def audit_sliding(root, relative, main_relative, main_method, n_boot, history=None, check_gold=False):
    data = load(root, f"{relative}/sliding_window_eval.json")
    stored = load(root, f"{relative}/bootstrap_ci.json")
    main_rows = {}
    if main_relative:
        for row in load(root, main_relative)["rows"]:
            main_rows[row["qid"]] = row
    out = {
        # "checkpoint" is left out: in some result files it is a personal home-directory path.
        "metadata": {k: v for k, v in data.items() if k not in ("rows", "metrics", "checkpoint")},
        "gold_src": dict(Counter(r.get("gold_src") for r in data["rows"])),
        "published_test_strata": data["metrics"].get("test", {}), "splits": {}}
    replayed = replay_s27(data, n_boot)

    def compare_with_main(rows, main_rows, label, with_gold=False):
        joined = [r for r in rows if r["qid"] in main_rows]
        out = {"n_joined": len(joined), "main_eval_file": main_relative, "label": label,
               "n_differing": sum(1 for r in joined
                                  if [round(x, 9) for x in r["metrics"][BASE]]
                                  != [round(float(x), 9) for x in main_rows[r["qid"]]["metrics"][main_method]])}
        if with_gold:
            out["gold_differing_n"] = sum(1 for r in joined
                                          if sorted(r["gold"]) != sorted(main_rows[r["qid"]]["gold"]))
        return out

    for split in ("dev", "test"):
        rows = [r for r in data["rows"] if r["split"] == split]
        if not rows:
            continue
        base = {k: v for k, v in replayed["splits"][split].items()}
        out["splits"][split] = {
            "n": len(rows),
            "baseline": {m: round(mean(r["metrics"][BASE][i] for r in rows), 4) for i, m in enumerate(METRICS)},
            "sliding": {m: round(mean(r["metrics"][SLIDING][i] for r in rows), 4) for i, m in enumerate(METRICS)},
            "delta": {m: round(mean(r["metrics"][SLIDING][i] - r["metrics"][BASE][i] for r in rows), 4)
                      for i, m in enumerate(METRICS)},
            "delta_ci_replayed": base["delta_sliding_minus_baseline"],
            "ci_replay_differences": json_differences(stored["splits"].get(split), base),
            "hit1_improved_n": sum(r["metrics"][SLIDING][0] > r["metrics"][BASE][0] for r in rows),
            "hit1_worsened_n": sum(r["metrics"][SLIDING][0] < r["metrics"][BASE][0] for r in rows),
            "hit5_improved_n": sum(r["metrics"][SLIDING][1] > r["metrics"][BASE][1] for r in rows),
            "hit5_worsened_n": sum(r["metrics"][SLIDING][1] < r["metrics"][BASE][1] for r in rows),
            "by_document_length": [{
                "group": group, "n": len(items),
                "baseline_hit1": round(mean(r["metrics"][BASE][0] for r in items), 4),
                "sliding_hit1": round(mean(r["metrics"][SLIDING][0] for r in items), 4),
                "baseline_hit5": round(mean(r["metrics"][BASE][1] for r in items), 4),
                "sliding_hit5": round(mean(r["metrics"][SLIDING][1] for r in items), 4),
                "hit1_improved_n": sum(r["metrics"][SLIDING][0] > r["metrics"][BASE][0] for r in items),
                "hit1_worsened_n": sum(r["metrics"][SLIDING][0] < r["metrics"][BASE][0] for r in items)}
                for group, items in sorted(((g, [r for r in rows if page_bin(r["document_pages"]) == g])
                                            for g in {page_bin(r["document_pages"]) for r in rows}))],
        }
        if main_rows:
            out["splits"][split]["baseline_vs_main_eval"] = compare_with_main(
                rows, main_rows, "当前工作区", with_gold=check_gold)
        if history and history[0] is not None and main_relative:
            git_dir, ref = history
            old_rows = {r["qid"]: r for r in main_audit.read_v1(git_dir, ref, main_relative)["rows"]}
            out["splits"][split]["baseline_vs_history_main_eval"] = compare_with_main(rows, old_rows, f"git {ref}")
    return out


def classify_answer(answer):
    """Use the shared response-form labels; do not infer factual support."""
    category = classify_response_form(answer)
    return "malformed_or_empty" if category == "empty" else category


def audit_unanswerable(root):
    data = load(root, "results/raw/unanswerable_risk/unanswerable_risk.json")
    rows, skipped, summary = data["rows"], data["skipped"], data["summary"]

    def row_category(row):
        # s28 stores the raw classifier label ("empty") per row but publishes the
        # summary key "malformed_or_empty"; count with the published vocabulary.
        return "malformed_or_empty" if row["category"] == "empty" else row["category"]

    counts = Counter({name: 0 for name in ("literal_refusal", "substantive_refusal",
                                           "concrete_nonrefusal_output", "malformed_or_empty")})
    counts.update(row_category(r) for r in rows)
    relabel = Counter(classify_answer(r["answer"]) for r in rows)
    questions = load(root, "data_splits/eval_unans40.json")["questions"]
    recomputed = {
        "n_requested": len(questions), "n_with_pages": len(rows), "n_skipped": len(skipped),
        "category_counts": dict(sorted(counts.items())),
        "literal_refusal_rate": round(counts["literal_refusal"] / max(len(rows), 1), 4),
        "substantive_refusal_rate": round((counts["literal_refusal"] + counts["substantive_refusal"])
                                          / max(len(rows), 1), 4),
        "concrete_nonrefusal_output_rate": round(counts["concrete_nonrefusal_output"] / max(len(rows), 1), 4),
        "malformed_or_empty_rate": round(counts["malformed_or_empty"] / max(len(rows), 1), 4),
    }
    published = {k: summary.get(k) for k in ("n_requested", "n_with_pages", "category_counts",
                                             "literal_refusal_rate", "substantive_refusal_rate",
                                             "concrete_nonrefusal_output_rate", "malformed_or_empty_rate")}
    published["n_skipped"] = summary.get("n_skipped_missing_pages")
    return {
        "recomputed": recomputed, "published": published,
        "match": all(recomputed[k] == published[k] for k in recomputed),
        "model": summary.get("model"), "api_error_n": summary.get("n_api_error"),
        "relabeled_category_counts": dict(sorted(relabel.items())),
        "relabel_mismatch_n": sum(classify_answer(r["answer"]) != row_category(r) for r in rows),
        "documents_n": len({r["doc_id"] for r in rows}) + len({r["doc_id"] for r in skipped}),
        "documents_with_pages_n": len({r["doc_id"] for r in rows}),
        "documents_without_pages_n": len({r["doc_id"] for r in skipped}),
        "cached_rows_n": sum(bool(r.get("cached")) for r in rows),
    }


def audit_counts(root):
    out = {}
    logs = {"qasper_only": "results/raw/formal_qasper_only/train_log.json",
            "mixed": "results/raw/formal_mixed/train_log.json"}
    for name, relative in logs.items():
        log = load(root, relative)
        out[f"train_{name}"] = {
            "epochs": len(log["history"]),
            "loss_first": log["history"][0]["loss"], "loss_last": log["history"][-1]["loss"],
            "slots": log["slots"], "samples_n": sum(log["slots"].values()),
            "questions": log.get("questions"),
            "args": {k: log["args"].get(k) for k in ("epochs", "max_length", "batch_size", "lr", "seed", "source_filter")}}
    qstats = load(root, "results/raw/qasper_train_pairs_stats.json")
    mstats = load(root, "results/raw/mixed_train_pairs.jsonl.stats.json")
    out["pair_stats"] = {
        "qasper_questions_seen": qstats["questions_seen"],
        "qasper_questions_with_pairs": qstats["questions_with_pairs"],
        "qasper_pairs": qstats["pairs"], "qasper_pos_neg": [qstats["positive"], qstats["negative"]],
        "qasper_pos_neg_ratio": round(qstats["negative"] / qstats["positive"], 2),
        "mixed_pairs": mstats["pairs"], "mixed_questions": mstats["questions"],
        "mixed_by_source": mstats["by_source"], "mixed_pos_neg_ratio": round(
            mstats["by_label"]["0"] / mstats["by_label"]["1"], 2)}
    out["qasper_stats"] = load(root, "results/raw/qasper_stats.json")
    out["splits_summary"] = load(root, "data_splits/splits_summary.json")
    main80 = load(root, "data_splits/eval_main80.json")
    dev_docs = {r["doc_id"] for r in main80["dev"]}
    test_docs = {r["doc_id"] for r in main80["test"]}
    unans_docs = {r["doc_id"] for r in load(root, "data_splits/eval_unans40.json")["questions"]}
    pool = load(root, "data_splits/audit_pool.json")
    pool_docs = {r["doc_id"] for r in pool["questions"]}
    out["isolation"] = {
        "main80_n": len(main80["dev"]) + len(main80["test"]),
        "main80_dev_n": len(main80["dev"]), "main80_test_n": len(main80["test"]),
        "main80_dev_docs_n": len(dev_docs), "main80_test_docs_n": len(test_docs),
        "dev_x_test_docs": sorted(dev_docs & test_docs),
        "unans40_n": len(load(root, "data_splits/eval_unans40.json")["questions"]),
        "unans40_docs_n": len(unans_docs),
        "unans40_x_main80_docs": sorted(unans_docs & (dev_docs | test_docs)),
        "audit_pool_n": len(pool["questions"]), "audit_pool_docs_n": len(pool_docs),
        "audit_pool_x_main80_docs": sorted(pool_docs & (dev_docs | test_docs)),
        "audit_pool_x_unans40_docs": sorted(pool_docs & unans_docs),
    }
    protocol = (root / "configs/frozen_protocol.yaml").read_text(encoding="utf-8")

    def field(name):
        found = re.search(rf"^\s*{name}:\s*(.+?)\s*(#.*)?$", protocol, re.M)
        return found.group(1).strip() if found else None

    out["frozen_protocol"] = {name: field(name) for name in (
        "seed", "eval_main", "eval_main_dev", "eval_main_test", "eval_unanswerable",
        "audit_selected_actual", "audit_pool_actual", "min_valid_candidates", "dense_status",
        "mmlongbench_gold_base")}
    return out


def audit_strata(root):
    with (root / "results/error_analysis/error_cases.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    # s24's gold_src column keeps only the first evidence source, so a question
    # with both plain-text and table evidence is filed as plain text; the table
    # flag is rebuilt from the official evidence_sources field instead.
    data = main_audit.load_results(root, "mmlongbench_doc", main_audit.SOURCES["mmlongbench_doc"])
    sources = {qid: " ".join(data["question"][key].get("evidence_sources") or [])
               for split in data["index"] for qid, key in data["index"][split].items()
               if key in data["question"]}
    mm = []
    for r in rows:
        if r["dataset"] != "MMLongBench-Doc":
            continue
        mm.append({"split": r["split"], "bin": r["document_pages_bin"],
                   "hit1": int(r["rank_bucket"] == "rank-1"),
                   "hit5": int(r["rank_bucket"] in ("rank-1", "rank-2-5")),
                   "miss": int(r["rank_bucket"] == "miss-top5"),
                   "gold_n": int(r["gold_page_count"]), "table": "Table" in sources.get(r["qid"], "")})
    pooled = grouped(mm, lambda r: r["bin"])
    published = load(root, "results/error_analysis/error_analysis.json")["datasets"]["MMLongBench-Doc"]
    test = [r for r in mm if r["split"] == "test"]
    misses = [r for r in test if r["miss"]]
    return {
        "pooled_dev_test": pooled,
        "matches_error_analysis_json": pooled == published["by_document_length"],
        "test_only": grouped(test, lambda r: r["bin"]),
        "pooled_n": len(mm), "test_n": len(test),
        "test_miss_top5": {
            "n": len(misses),
            "multi_evidence_n": sum(r["gold_n"] >= 2 for r in misses),
            "multi_evidence_share": round(mean(r["gold_n"] >= 2 for r in misses), 3),
            "multi_evidence_share_all_test": round(mean(r["gold_n"] >= 2 for r in test), 3),
            "table_n": sum(r["table"] for r in misses),
            "table_share": round(mean(r["table"] for r in misses), 3),
            "table_share_all_test": round(mean(r["table"] for r in test), 3)},
    }



GOLD_BASE_FILES = {
    "strict1": ("results/raw/zeroshot_current_mm/zeroshot_rerank.json",
                "results/raw/formal_mixed_mm_eval/reranker_eval.json"),
    "strict0": ("results/raw/sens_strict0_mm_zs/zeroshot_rerank.json",
                "results/raw/sens_strict0_mm_mixed/reranker_eval.json"),
    # No dual file is left in the working tree: the main-table caliber switched
    # from dual to strict1, so the dual rows are read from the git history.
    "dual": ("results/raw/zeroshot_current_mm/zeroshot_rerank.json",
             "results/raw/formal_mixed_mm_eval/reranker_eval.json"),
}


def audit_gold_base(root, dual_ref=None):
    git_dir = main_audit.resolve_git_dir(root, None) if dual_ref else None
    table = {}
    for mode, (zs_path, mixed_path) in GOLD_BASE_FILES.items():
        history = mode == "dual"
        if history and git_dir is None:
            table[mode] = {"status": "missing_history"}
            continue
        if not history and not ((root / zs_path).exists() and (root / mixed_path).exists()):
            table[mode] = {"status": "missing_file"}
            continue

        def read(relative):
            if history:
                return main_audit.read_v1(git_dir, dual_ref, relative)
            return load(root, relative)

        zs = [r for r in read(zs_path)["rows"] if r["split"] == "test"]
        mixed = [r for r in read(mixed_path)["rows"] if r["split"] == "test"]
        table[mode] = {
            "n": len(zs),
            "zeroshot_none": {m: round(mean(r["metrics"]["zs_none"][i] for r in zs), 3) for i, m in enumerate(METRICS)},
            "mixed_none": {m: round(mean(r["metrics"]["finetuned_none"][i] for r in mixed), 3) for i, m in enumerate(METRICS)},
            "empty_gold_n": sum(not r["gold"] for r in mixed),
            "gold_src": dict(Counter(r.get("gold_src") for r in mixed)),
            "source": f"git {dual_ref}" if history else "working tree",
        }
    md_path = root / "results/raw/gold_base_sensitivity.md"
    published = []
    if md_path.exists():
        for line in md_path.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 5 and cells[0].split("（")[0] in GOLD_BASE_FILES:
                published.append({"mode": cells[0].split("（")[0], "method": cells[1],
                                  "values": [float(c) for c in cells[2:]]})
    differences = []
    for item in published:
        key = "zeroshot_none" if "零样本" in item["method"] else "mixed_none"
        if item["mode"] in table and "status" not in table[item["mode"]]:
            mine = [table[item["mode"]][key][m] for m in METRICS]
            if [round(x, 3) for x in mine] != item["values"]:
                differences.append({"mode": item["mode"], "method": item["method"],
                                    "published": item["values"], "recomputed": mine})
    return {"recomputed": table, "published_rows": published, "differences": differences}

def audit_by_length(root):
    """Hit@1/Hit@5 of every method in each of s24's document-length bins, per split
    and dev+test pooled, next to the paired Hit@1 differences between main methods."""
    with (root / "results/error_analysis/error_cases.csv").open(encoding="utf-8-sig", newline="") as f:
        cases = list(csv.DictReader(f))
    out = {}
    for name, dataset in (("MMLongBench-Doc", "mmlongbench_doc"), ("QASPER-fixed", "qasper"),
                          ("QASPER-test-expanded", "qasper_expanded")):
        data = main_audit.load_results(root, dataset, main_audit.SOURCES[dataset])
        bins = {data["index"][r["split"]][r["qid"]]: r["document_pages_bin"]
                for r in cases if r["dataset"] == name and r["qid"] in data["index"][r["split"]]}
        splits = list(data["index"])
        scopes = [(split, [split]) for split in splits] + ([("dev+test", splits)] if len(splits) > 1 else [])
        rows, deltas, overall = [], [], {}
        for scope, members in scopes:
            overall[scope] = {}
            for method, _ in LENGTH_METHODS:
                values = [data["values"][(dataset, split, method)][key]
                          for split in members for key in data["values"][(dataset, split, method)]]
                if values:
                    overall[scope][method] = {"n": len(values), "hit1": round(mean(v[0] for v in values), 4)}
            for group in LENGTH_ORDER:
                for method, label in LENGTH_METHODS:
                    values = [data["values"][(dataset, split, method)][key]
                              for split in members for key in data["values"][(dataset, split, method)]
                              if bins.get(key) == group]
                    if values:
                        rows.append({"dataset": name, "scope": scope, "group": group, "method": method,
                                     "label": label, "n": len(values),
                                     "hit1": round(mean(v[0] for v in values), 4),
                                     "hit5": round(mean(v[1] for v in values), 4)})
                for method, reference in LENGTH_PAIRS:
                    common = [(data["values"][(dataset, split, method)][key],
                               data["values"][(dataset, split, reference)][key])
                              for split in members for key in data["values"][(dataset, split, method)]
                              if bins.get(key) == group and key in data["values"][(dataset, split, reference)]]
                    if common:
                        deltas.append({"dataset": name, "scope": scope, "group": group, "method": method,
                                       "reference": reference, "n": len(common),
                                       "hit1_delta": round(mean(a[0] - b[0] for a, b in common), 4)})
        out[name] = {"bins_n": len(bins), "cases_n": sum(r["dataset"] == name for r in cases),
                     "rows": rows, "hit1_deltas": deltas, "overall": overall}
    return out


def audit_evidence_court(root):
    cases = load(root, "results/error_analysis/evidence_court_cases.json")["cases"]
    mixed_mm = {r["qid"]: r for r in load(root, "results/raw/formal_mixed_mm_eval/reranker_eval.json")["rows"]}
    expanded_eval = load(root, "data_splits/eval_qasper_test1241.json")["test"]
    qid_by_text = {(r["doc_id"], r["question"]): r["question_id"] for r in expanded_eval}
    mixed_qx = {r["qid"]: r for r in load(
        root, "results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json")["rows"]}
    out = []
    for case in cases:
        item = {"case_id": case["case_id"], "dataset": case["dataset"]}
        if case["dataset"].startswith("MMLongBench"):
            qid = f"gen_ev::mm::test::{case['doc_id']}::{norm(case['question'])[:40]}"
            row = mixed_mm.get(qid)
            raw, top_key = "finetuned_gen", "finetuned_gen_top5"
        else:
            question_id = qid_by_text.get((case["doc_id"], case["question"]))
            qid = f"gen_ev::qasper::test::{case['doc_id']}::{question_id}"
            row = mixed_qx.get(qid)
            raw, top_key = "finetuned_none", "finetuned_none_top5"
        if row is None:
            item.update({"found": False, "qid": qid})
            out.append(item)
            continue
        item.update({
            "found": True,
            "gold_match": sorted(case["gold_evidence"]) == sorted(row["gold"]),
            "model_top5_match": list(case["model_top5"]) == list(row[top_key]),
            "rrf_metrics_match": all(abs(a - round(b, 3)) < 1e-9 for a, b in
                                     zip([case["rrf_metrics"]["hit1"], case["rrf_metrics"]["hit5"]],
                                         row["metrics"]["rrf"])),
            "model_metrics_match": (
                abs(case["model_metrics"]["hit1"] - row["metrics"][raw][0]) < 1e-9
                and abs(case["model_metrics"]["hit5"] - row["metrics"][raw][1]) < 1e-9),
        })
        out.append(item)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT,
                        help="project/ directory holding results/ and data_splits/")
    parser.add_argument("--output-dir", type=Path, default=None,
                        help="default: <root>/results/review")
    parser.add_argument("--n-boot", type=int, default=2000)
    parser.add_argument("--tables-dir", type=Path, default=None,
                        help="default: <root>/results/tables (gitignored)")
    parser.add_argument("--dual-ref", default=DUAL_REF,
                        help="git ref whose main table still used the dual gold caliber")
    args = parser.parse_args()
    if args.n_boot <= 0:
        raise ValueError("--n-boot must be positive")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = args.root.resolve()
    outdir = (args.output_dir or root / "results/review").resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    a2 = audit_a2(root)
    a3 = audit_a3(root)
    a6 = audit_a6(root)
    git_dir = main_audit.resolve_git_dir(root, None)
    # The baseline column of the sliding file should equal the main evaluation.
    sliding_mixed = audit_sliding(root, "results/raw/sliding_window_mm_eval",
                                  "results/raw/formal_mixed_mm_eval/reranker_eval.json", "finetuned_gen",
                                  args.n_boot, history=(git_dir, args.dual_ref))
    sliding_zero = audit_sliding(root, "results/raw/sliding_window_mm_zero", None, "zs_none", args.n_boot)
    sliding_strict1 = audit_sliding(root, "results/raw/sliding_window_mm_eval_strict1",
                                    "results/raw/formal_mixed_mm_eval/reranker_eval.json", "finetuned_gen",
                                    args.n_boot, check_gold=True)
    unans = audit_unanswerable(root)
    counts = audit_counts(root)
    strata = audit_strata(root)
    gold_base = audit_gold_base(root, args.dual_ref)
    court = audit_evidence_court(root)
    by_length = audit_by_length(root)
    tables_dir = (args.tables_dir or root / "results/tables").resolve()
    tables_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in (("by_document_length", [r for d in by_length.values() for r in d["rows"]]),
                       ("by_document_length_hit1_delta",
                        [r for d in by_length.values() for r in d["hit1_deltas"]])):
        if rows:
            with (tables_dir / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)

    flags = {
        "a2_status_counts_match": a2["status_match"],
        "a2_legacy_v1_file_present": a2["legacy_v1_file"] is not None,
        "a3_published_summary_match": a3["match"],
        "a6_published_summary_match": a6["match"],
        "sliding_mixed_ci_replay_ok": all(not s["ci_replay_differences"] for s in sliding_mixed["splits"].values()),
        "sliding_zero_ci_replay_ok": all(not s["ci_replay_differences"] for s in sliding_zero["splits"].values()),
        "sliding_mixed_baseline_matches_dual_main_eval": all(
            s.get("baseline_vs_history_main_eval", {}).get("n_differing") == 0
            for s in sliding_mixed["splits"].values()),
        "sliding_mixed_strict1_ci_replay_ok": all(
            not s["ci_replay_differences"] for s in sliding_strict1["splits"].values()),
        "sliding_mixed_strict1_baseline_and_gold_match_main": all(
            s.get("baseline_vs_main_eval", {}).get("n_differing") == 0
            and s.get("baseline_vs_main_eval", {}).get("gold_differing_n") == 0
            for s in sliding_strict1["splits"].values()),
        "a2_estimable_matches_gate": a2["estimable_matches_gate"],
        "a2_legacy_v1_file_marked_superseded": (
            a2["legacy_v1_file"] is not None
            and a2["legacy_v1_file"].get("archival_status") == "historical_v1_superseded"),
        "unanswerable_relabel_match": unans["relabel_mismatch_n"] == 0,
        "unanswerable_summary_match": unans["match"],
        "strata_pooled_match_error_analysis": strata["matches_error_analysis_json"],
        "gold_base_table_match": not gold_base["differences"],
        "evidence_court_consistent": all(
            c.get("found", True) and c.get("consistent", True) and c.get("gold_match", True)
            and c.get("model_top5_match", True) and c.get("rrf_metrics_match", True)
            and c.get("model_metrics_match", True) for c in court),
    }
    report = {
        "script": "scripts/zhang_audit_diagnostics.py", "n_boot": args.n_boot,
        "flags": flags, "a2": a2, "a3": a3, "a6": a6,
        "sliding_window_mixed": sliding_mixed, "sliding_window_zero": sliding_zero,
        "sliding_window_mixed_strict1": sliding_strict1,
        "unanswerable": unans, "counts": counts, "strata": strata,
        "gold_base_sensitivity": gold_base, "evidence_court": court, "by_document_length": by_length,
    }
    with (outdir / "diagnostics_crosscheck.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    yes = lambda ok: "一致" if ok else "不一致"  # noqa: E731
    L = ["# 诊断类数字独立核对", "",
         "由 `scripts/zhang_audit_diagnostics.py` 从原始文件逐项重算报告中的诊断类数字，并与已发布的汇总比较。"
         "脚本只读实验输出。完整数值见 `diagnostics_crosscheck.json`。", "",
         "## 1. A2 冗余筛查（53 个候选）", "",
         f"- 状态计数复算 {a2['recounted_status']}，与发布值{yes(a2['status_match'])}；冗余率 "
         f"{a2['redundancy_rate']}；门槛判定 {a2['gate']}。",
         f"- 审计池 `audit_pool.json`：{a2['audit_pool_count']} 题、{a2['audit_pool_docs']} 篇文档。",
         f"- 已发布 A2 汇总的 `estimable` 与门槛判定{yes(a2['estimable_matches_gate'])}。"]
    if a2["legacy_v1_file"]:
        L.append(f"- 仓库里仍保留 v1 口径的旧文件 `results/raw/audit_candidates.json`"
                 f"（门槛判定 {a2['legacy_v1_file']['gate']}，归档状态 "
                 f"{a2['legacy_v1_file'].get('archival_status')}，当前口径文件 "
                 f"{a2['legacy_v1_file'].get('current_version')}），与当前口径的文件并存。")
    g = a3["persistent_breakdown"]
    L += ["", "## 2. A3 反事实替换输入审计（19 题）", "",
          f"- 旧规则标记有效 {a3['recomputed']['proxy_valid_n']}/19，其中实际上下文未变化 "
          f"{a3['recomputed']['proxy_valid_but_noop_n']} 题、发生变化 {a3['recomputed']['proxy_valid_and_changed_n']} 题。",
          f"- 代理有效且输出不变 {a3['recomputed']['proxy_persistent_n']} 题：两条件均拒答 "
          f"{a3['recomputed']['persistent_refusal_n']} 题；具体答案不变但输入未变 "
          f"{a3['recomputed']['persistent_concrete_noop_n']} 题；输入改变但其他页面仍支持原答案 "
          f"{a3['recomputed']['persistent_concrete_changed_with_redundant_support_n']} 题。",
          f"- 干净冲突坚持案例 {a3['recomputed']['clean_persistent_conflict_candidate_n']}；"
          f"离线规则模拟转拒答 {a3['recomputed']['rule_routed_to_refusal_n']} 题，不是模型重跑结果。"]
    L += ["", "## 3. A6 拒答提示消融", "",
          f"- 输出对数 {a6['pairs_n']}；原始回复逐字相同 {a6['raw_identical_n']} 对；"
          f"答案文本不同 {a6['pairs_n'] - a6['answer_text_identical_n']} 对：只是写法不同的 "
          f"{a6['format_only_pairs_n']} 对，答案数值确实变化的 **{a6['value_changed_pairs_n']}** 对"
          f"（题：{', '.join(a6['value_changed_questions']) or '无'}）。",
          f"- 加拒答提示后新增拒答 {a6['new_refusals_with_prompt_n']} 处，减少拒答 {a6['lost_refusals_with_prompt_n']} 处；"
          f"提示词 token 数不同的 {a6['prompt_tokens_differ_n']} 对（确认两组提示确实不同）。",
          f"- 各条件拒答率与发布值{yes(a6['match'])}：" + "；".join(
              f"{w} {a6['by_world'][w]['normal_refusal_rate']}" for w in WORLDS) + "。"]
    if a6["changed_pairs"]:
        L += ["", "| 题 | 条件 | 普通提示的答案 | 拒答提示的答案 | 差异类型 |",
              "| --- | --- | --- | --- | --- |"]
        L += [f"| {p['qid']} | {p['world']} | {p['normal_answer'][:70]} | {p['prompt_answer'][:70]} | "
              f"{'数值变化' if p['answer_value_changed'] else '仅写法'} |"
              for p in a6["changed_pairs"]]
    for number, (name, block, title) in enumerate((
            ("sliding_window_mixed", sliding_mixed, "混合微调模型（历史 dual 口径）"),
            ("sliding_window_zero", sliding_zero, "零样本 Cross-Encoder（对照）"),
            ("sliding_window_mixed_strict1", sliding_strict1, "混合微调模型（当前 strict1 口径）"))):
        test = block["splits"].get("test")
        L += ["", f"## 4{('', 'b', 'c')[number]}. 滑窗实验：{title}", "",
              f"- 金标口径（文件内 `gold_src`）：{block['gold_src']}。",
              f"- bootstrap 文件回放{'一致' if not test['ci_replay_differences'] else '不一致'}。"]
        for key, phrase in (("baseline_vs_main_eval", "当前主评测（工作区）"),
                            ("baseline_vs_history_main_eval", None)):
            if key not in test:
                continue
            check = test[key]
            where = phrase or f" {check['label']} 时的主评测 "
            L.append(f"- 滑窗文件里的基线与{where}逐题比较：{check['n_joined']} 题中 {check['n_differing']} 题不同"
                     f"（`{check['main_eval_file']}`）。")
            if "gold_differing_n" in check:
                L.append(f"- 同一批题的金标页与主评测比较：{check['gold_differing_n']} 题不同。")
        L += [f"- test（n={test['n']}）：基线 Hit@1/Hit@5/MRR "
              f"{test['baseline']['hit1']:.4f}/{test['baseline']['hit5']:.4f}/{test['baseline']['mrr']:.4f} → 滑窗 "
              f"{test['sliding']['hit1']:.4f}/{test['sliding']['hit5']:.4f}/{test['sliding']['mrr']:.4f}；"
              f"Hit@1 变好 {test['hit1_improved_n']} 题、变差 {test['hit1_worsened_n']} 题。",
              f"- 滑窗增量的 95% CI（回放）：Hit@1 "
              f"{test['delta_ci_replayed']['hit1']['value']:+.4f} {test['delta_ci_replayed']['hit1']['ci95']}；"
              f"Hit@5 {test['delta_ci_replayed']['hit5']['value']:+.4f} {test['delta_ci_replayed']['hit5']['ci95']}；"
              f"MRR {test['delta_ci_replayed']['mrr']['value']:+.4f} {test['delta_ci_replayed']['mrr']['ci95']}。",
              "", "| 文档长度 | n | 基线 Hit@1 → 滑窗 | 基线 Hit@5 → 滑窗 | Hit@1 变好 / 变差题数 |",
              "| --- | ---: | --- | --- | --- |"]
        for s in test["by_document_length"]:
            L.append(f"| {s['group']} | {s['n']} | {s['baseline_hit1']:.3f} → {s['sliding_hit1']:.3f} | "
                     f"{s['baseline_hit5']:.3f} → {s['sliding_hit5']:.3f} | {s['hit1_improved_n']} / {s['hit1_worsened_n']} |")
    u = unans["recomputed"]
    L += ["", "## 5. 不可回答题风险（40 题）", "",
          f"- 与发布汇总{yes(unans['match'])}：请求 {u['n_requested']} 题，有页面并成功调用 {u['n_with_pages']} 题，"
          f"缺页面 {u['n_skipped']} 题；模型 `{unans['model']}`。",
          f"- 分类：{u['category_counts']}；字面拒答率 {u['literal_refusal_rate']}，实质弃答率 "
          f"{u['substantive_refusal_rate']}，具体非拒答输出率 {u['concrete_nonrefusal_output_rate']}，"
          f"空/无效输出率 {u['malformed_or_empty_rate']}（分母都是 {u['n_with_pages']}，不是 40）。",
          f"- 用 `s28` 的分类规则重新标注，与存档标签不同 {unans['relabel_mismatch_n']} 条。",
          f"- 文档数：{unans['documents_n']} 篇，其中有页面 {unans['documents_with_pages_n']} 篇。"]
    tr, st = counts["train_qasper_only"], counts["train_mixed"]
    iso = counts["isolation"]
    ps = counts["pair_stats"]
    L += ["", "## 6. 训练与数据集计数", "",
          f"- QASPER-only：{tr['epochs']} 个 epoch，损失 {tr['loss_first']} → {tr['loss_last']}，"
          f"槽 {tr['slots']}，样本 {tr['samples_n']}，进入训练的题数 {tr['questions']}。",
          f"- 混合训练：{st['epochs']} 个 epoch，损失 {st['loss_first']} → {st['loss_last']}，"
          f"槽 {st['slots']}，样本 {st['samples_n']}，进入训练的题数 {st['questions']}。",
          f"- 可映射官方 evidence 的 QASPER train 题数：`qasper_train_pairs_stats.json` 记为 "
          f"{ps['qasper_questions_with_pairs']}，训练日志记为 {tr['questions']}。",
          f"- 正负比：QASPER 1:{ps['qasper_pos_neg_ratio']}，混合 1:{ps['mixed_pos_neg_ratio']}。",
          f"- 划分隔离：主实验 dev {iso['main80_dev_n']} 题/{iso['main80_dev_docs_n']} 篇、test {iso['main80_test_n']} 题/"
          f"{iso['main80_test_docs_n']} 篇，dev ∩ test 文档 {len(iso['dev_x_test_docs'])} 篇；"
          f"不可回答集 {iso['unans40_n']} 题/{iso['unans40_docs_n']} 篇，与主实验文档重合 "
          f"{len(iso['unans40_x_main80_docs'])} 篇；审计池 {iso['audit_pool_n']} 题/{iso['audit_pool_docs_n']} 篇，"
          f"与主实验文档重合 {len(iso['audit_pool_x_main80_docs'])} 篇。",
          f"- 冻结协议文件中仍写着 `audit_selected_actual: {counts['frozen_protocol']['audit_selected_actual']}`、"
          f"`min_valid_candidates: {counts['frozen_protocol']['min_valid_candidates']}`、"
          f"`audit_pool_actual: {counts['frozen_protocol']['audit_pool_actual']}`、"
          f"`mmlongbench_gold_base: {counts['frozen_protocol']['mmlongbench_gold_base']}`、"
          f"`dense_status: {counts['frozen_protocol']['dense_status']}`。"]
    miss = strata["test_miss_top5"]
    L += ["", "## 7. 文档长度分层（混合微调，当前主表口径）", "",
          f"- `error_analysis.json` 的分层表是 dev+test 合并的 {strata['pooled_n']} 题，复算"
          f"{yes(strata['matches_error_analysis_json'])}。", "",
          "| 分层 | 合并 dev+test：n / Hit@1 | 仅 test：n / Hit@1 | 仅 test Hit@5 |", "| --- | --- | --- | --- |"]
    pooled = {s["group"]: s for s in strata["pooled_dev_test"]}
    for s in strata["test_only"]:
        p = pooled[s["group"]]
        L.append(f"| {s['group']} | {p['n']} / {p['hit1']:.3f} | {s['n']} / {s['hit1']:.3f} | {s['hit5']:.3f} |")
    L += ["", f"- test 中金标页未进 Top-5 的 {miss['n']} 题里，多证据题占 {miss['multi_evidence_share']:.0%}"
          f"（全部 test 为 {miss['multi_evidence_share_all_test']:.0%}），含表格的题（官方 `evidence_sources` "
          f"含 Table；s24 的 `gold_src` 列只取第一个来源，会漏掉混合来源的题）占 {miss['table_share']:.0%}"
          f"（全部 test 为 {miss['table_share_all_test']:.0%}）。"]
    length = by_length["MMLongBench-Doc"]
    lookup = {(r["scope"], r["group"], r["method"]): r for r in length["rows"]}
    deltas = {(r["scope"], r["group"], r["method"], r["reference"]): r for r in length["hit1_deltas"]}
    L += ["", "同一分层里各方法的 Hit@1（仅 test，括号内为 n）。逐题结果来自 `zhang_audit_main_results.py`，"
          "分层来自 `error_cases.csv`；完整表见 `results/tables/by_document_length*.csv`：", "",
          "| 方法 | ≤20 页 | 21–100 页 | >100 页 |", "| --- | --- | --- | --- |"]
    for method, label in LENGTH_METHODS:
        cells = [lookup.get(("test", group, method)) for group in LENGTH_ORDER]
        if any(cells):
            L.append(f"| {label} | " + " | ".join(
                f"{c['hit1']:.3f}（{c['n']}）" if c else "—" for c in cells) + " |")
    L += ["", "Hit@1 成对差值（n 为该层题数）：", "",
          "| 范围 · 分层 | 混合微调(gen 槽) − RRF | 混合微调(gen 槽) − 零样本(none 槽) | 混合微调(none 槽) − 零样本(none 槽) |",
          "| --- | --- | --- | --- |"]
    for scope in ("test", "dev", "dev+test"):
        for group in LENGTH_ORDER:
            cells = [deltas.get((scope, group, m, ref)) for m, ref in LENGTH_PAIRS[:3]]
            if any(cells):
                L.append(f"| {scope} · {group} | " + " | ".join(
                    f"{c['hit1_delta']:+.3f}（n={c['n']}）" if c else "—" for c in cells) + " |")
    for scope in ("dev", "test"):
        bin_counts = {group: (lookup.get((scope, group, "mixed_gen")) or {}).get("n", 0)
                      for group in LENGTH_ORDER}
        overall = length["overall"].get(scope, {})
        L.append(f"- {scope} 的文档长度构成（共 {sum(bin_counts.values())} 题）：" + "、".join(
            f"{group} {n} 题" for group, n in bin_counts.items())
                 + f"；全部题上混合微调(gen 槽) Hit@1 {overall.get('mixed_gen', {}).get('hit1', 0):.3f}、"
                   f"零样本(none 槽) {overall.get('zeroshot_none', {}).get('hit1', 0):.3f}。")
    expanded = {(r["group"], r["method"]): r for r in by_length["QASPER-test-expanded"]["rows"]}
    L += ["", "QASPER 扩展 test（n=1,241）按段落数分层的 Hit@1：", ""]
    for method, label in (("mixed_none", "混合微调(none 槽)"), ("zeroshot_none", "零样本 Cross-Encoder(none 槽)"),
                          ("rrf_tfidf", "RRF(BM25+TF-IDF)"), ("bm25", "BM25")):
        L.append(f"- {label}：" + "；".join(
            f"{group} {expanded[(group, method)]['hit1']:.3f}（n={expanded[(group, method)]['n']}）"
            if (group, method) in expanded else f"{group} —" for group in LENGTH_ORDER) + "。")
    L += ["", "## 8. 金标基准敏感性（MMLongBench test）", "",
          "| 模式 | n | 零样本 Hit@1/Hit@5/MRR | 混合微调(none 槽) Hit@1/Hit@5/MRR | 空金标题 | 与 `gold_base_sensitivity.md` |",
          "| --- | ---: | --- | --- | ---: | --- |"]
    for mode, item in gold_base["recomputed"].items():
        if "status" in item:
            L.append(f"| {mode} | — | 文件缺失 | — | — | — |")
            continue
        z, m = item["zeroshot_none"], item["mixed_none"]
        diff = [d for d in gold_base["differences"] if d["mode"] == mode]
        L.append(f"| {mode} | {item['n']} | {z['hit1']:.3f}/{z['hit5']:.3f}/{z['mrr']:.3f} | "
                 f"{m['hit1']:.3f}/{m['hit5']:.3f}/{m['mrr']:.3f} | {item['empty_gold_n']} | {yes(not diff)} |")
    L += ["", "来源：" + "；".join(
        f"{mode} ← {item.get('source', item.get('status'))}" for mode, item in gold_base["recomputed"].items())
          + "。dual 的文件在工作区里已经不存在（主表口径已从 dual 改为 strict1），所以从 git 历史读取。",
          "", "## 9. Evidence Court 案例", "",
          "| 案例 | 找到对应结果行 | 金标 | 模型 Top-5 | RRF 指标 | 模型指标 |", "| --- | --- | --- | --- | --- | --- |"]
    for c in court:
        if "found" not in c:
            L.append(f"| {c['case_id']} | A3 行 {c['matched_a3_rows']} | {'一致' if c['consistent'] else '不一致'} | — | — | — |")
        else:
            L.append(f"| {c['case_id']} | {'是' if c['found'] else '否'} | {yes(c.get('gold_match', False))} | "
                     f"{yes(c.get('model_top5_match', False))} | {yes(c.get('rrf_metrics_match', False))} | "
                     f"{yes(c.get('model_metrics_match', False))} |")
    L += ["", "RRF 的 Top-5 列表没有存档（结果文件只保存指标），无法从已有输出复核。", "", "## 10. 需要处理", ""]
    notes = []
    fp_now = counts["frozen_protocol"]
    if a6["value_changed_pairs_n"]:
        notes.append(f"- A6 的差异并非全是格式或引用页变化：有 {a6['value_changed_pairs_n']} 处答案数值随提示变化（题："
                     f"{', '.join(a6['value_changed_questions'])}）。“拒答行为无差异”成立，“行为差异为零”不成立。")
    if a2["legacy_v1_file"]:
        notes.append(f"- `results/raw/audit_candidates.json` 是 v1 口径的旧筛查结果（"
                     f"{a2['legacy_v1_file']['gate']['valid_candidates']} 个有效、门槛"
                     f"{'通过' if a2['legacy_v1_file']['gate']['pass_ge20'] else '未过'}），与当前的 "
                     f"`audit_refresh/audit_candidates.json`（{a2['gate']['valid_candidates']} 个有效、门槛"
                     f"{'通过' if a2['gate']['pass_ge20'] else '未过'}）并存；"
                     + ("`project/README.md` 仍把旧文件当作输入，需要统一。"
                        if "results/raw/audit_candidates.json" in (root / "README.md").read_text(encoding="utf-8")
                        else "`project/README.md` 已改用新文件，旧文件只是仍留在仓库里，建议归档或注明口径。"))
    notes.append("- A3 输入有效性审计未产生干净冲突坚持案例；不能把旧规则标记的替换或答案不变直接解释为证据依赖。")
    mixed_test = sliding_mixed["splits"].get("test", {})
    long_rows = [s for s in mixed_test.get("by_document_length", []) if s["group"].startswith("long")]
    if long_rows:
        s = long_rows[0]
        notes.append(f"- 混合模型的滑窗增益按文档长度看：>100 页 Hit@1 {s['baseline_hit1']:.3f} → {s['sliding_hit1']:.3f}"
                     f"（n={s['n']}，变好 {s['hit1_improved_n']} 题、变差 {s['hit1_worsened_n']} 题）；"
                     "“滑窗修复长文档”的说法需要按分层结果核对。")
    def caliber_of(block):
        sources = block["gold_src"]
        if sources.get("answer-string"):
            return "v1（答案串优先）"
        return "dual（官方页及前一页）" if sources.get("official") else "未知"

    mixed_caliber, zero_caliber = caliber_of(sliding_mixed), caliber_of(sliding_zero)
    if mixed_caliber != "dual（官方页及前一页）" or zero_caliber != mixed_caliber:
        notes.append(f"- 滑窗实验的金标口径不一致：混合模型 {mixed_caliber}，零样本 {zero_caliber}；"
                     f"当前主表是 {fp_now['mmlongbench_gold_base']} 口径。三个口径下的增量不能直接相减或并列比较，"
                     "引用滑窗数字时必须写明口径。")
    if mixed_caliber != fp_now["mmlongbench_gold_base"]:
        notes.append(f"- 混合模型的滑窗结果（{mixed_caliber}）与主表（{fp_now['mmlongbench_gold_base']}）口径不同："
                     "滑窗前后的数字不能和主表数字放在同一张表里比较。")
    notes.append(f"- 不可回答题的所有比例分母是 {u['n_with_pages']}（有页面的题），不是 40；"
                 "摘要“在 40 道原生不可回答题上……拒答率为 0”应写明 40 题中只有 "
                 f"{u['n_with_pages']} 题被评测。")
    notes.append("- 文档长度分层表（" + " / ".join(
        f"{s['group']} {s['hit1']:.3f}" for s in strata["pooled_dev_test"])
                 + f"）是 dev+test 合并的 {strata['pooled_n']} 题；仅 test 的数字见上表。")

    def by_group(scope, method, reference):
        return {r["group"]: r for r in by_length["MMLongBench-Doc"]["hit1_deltas"]
                if (r["scope"], r["method"], r["reference"]) == (scope, method, reference)}

    vs_rrf = by_group("test", "mixed_gen", "rrf_tfidf")
    if vs_rrf:
        notes.append("- 摘要“重排序增益集中于短文档”引用的是混合微调自己的绝对 Hit@1（dev+test 合并），不是相对基线的增益；"
                     "按 test 数据，混合微调相对 RRF 的 Hit@1 差在各层为 "
                     + "、".join(f"{group} {r['hit1_delta']:+.3f}（n={r['n']}）" for group, r in vs_rrf.items())
                     + "。所有方法的绝对 Hit@1 都随文档变长而下降；各层样本都不大（最长的一层只有 9 题）。")
    vs_zero = by_group("test", "mixed_gen", "zeroshot_none")
    if vs_zero:
        notes.append("- 混合微调相对零样本的 Hit@1 差距集中在中长文档："
                     + "、".join(f"{group} {r['hit1_delta']:+.3f}" for group, r in vs_zero.items())
                     + "。dev 以短文档为主、test 以中长文档为主，这是 dev 上领先而 test 上落后的一个直接解释"
                       "（样本小，仅作描述，不作因果断言）。")
    fp = counts["frozen_protocol"]
    if "complete" not in str(fp["dense_status"]):
        notes.append(f"- 冻结协议 `dense_status` 仍为 `{fp['dense_status']}`，而 Dense 结果已经完成。")
    L += notes or ["- 未发现需要处理的问题。"]
    L.append("")
    (outdir / "diagnostics_crosscheck.md").write_text("\n".join(L), encoding="utf-8")
    print(json.dumps({"flags": flags, "output_dir": str(outdir)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
