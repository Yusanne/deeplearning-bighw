#!/usr/bin/env python
"""Summarize retrieval-to-answer outcomes on paired questions.

In addition to conditional lenient-match rates among answered outputs, this script treats
refusals and failed generations as incorrect for an all-request endpoint rate.
Configuration differences are paired by question and bootstrapped by paper.
"""
import csv
import json
import os
import random
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s36_score_answer_quality import extract_answer, score, tier_of


def retrieval_stats(gold_pages, top5):
    gold = {int(page) for page in (gold_pages or [])}
    order = [int(page) for page in (top5 or [])]
    hit1 = int(bool(order) and bool(gold.intersection(order[:1])))
    hit5 = int(bool(gold.intersection(order[:5])))
    rr = next((1.0 / i for i, page in enumerate(order, 1) if page in gold), 0.0)
    return hit1, hit5, rr


def question_key(row):
    return str(row.get("question_id") or row["qid"].rsplit("::", 1)[-1])


def document_key(row):
    parts = row["qid"].split("::")
    return parts[3] if len(parts) >= 5 else row["qid"]


def percentile(values, q):
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = (len(ordered) - 1) * q
    lo, hi = int(index), min(int(index) + 1, len(ordered) - 1)
    frac = index - lo
    return ordered[lo] * (1 - frac) + ordered[hi] * frac


def paired_cluster_bootstrap(left, right, clusters, repetitions=2000, seed=20261218):
    """CI for left-right all-request correctness difference, resampling papers."""
    by_doc = defaultdict(list)
    for qid in left.keys() & right.keys():
        by_doc[clusters[qid]].append(left[qid] - right[qid])
    docs = sorted(by_doc)
    n = sum(map(len, by_doc.values()))
    if not docs or not n:
        return 0.0, 0.0, 0.0
    point = sum(sum(by_doc[d]) for d in docs) / n
    rng = random.Random(seed)
    draws = []
    for _ in range(repetitions):
        sampled = [rng.choice(docs) for _ in docs]
        values = [x for d in sampled for x in by_doc[d]]
        draws.append(sum(values) / len(values) if values else 0.0)
    return point, percentile(draws, 0.025), percentile(draws, 0.975)


def main(manifest_path, answers_path, output_path):
    manifest = {}
    with open(manifest_path, encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            manifest[row["qid"]] = row
    answers = {}
    with open(answers_path, encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            answers[row["qid"]] = row

    aggregates = defaultdict(lambda: defaultdict(float))
    paired = defaultdict(dict)
    clusters = {}
    per_question = {}
    for qid, row in manifest.items():
        config = row["config"]
        key = question_key(row)
        clusters[key] = document_key(row)
        h1, h5, rr = retrieval_stats(row.get("gold_pages"), row.get("retrieval_top5"))
        record = answers.get(qid, {})
        answer = extract_answer(record.get("gen_answer"))
        tier = "empty" if record.get("failed") or not answer else tier_of(answer)
        is_answered = tier == "answered"
        lenient, em = (score(row.get("answer", ""), row.get("answer_format", "Str"), answer)
                       if is_answered else (0, 0))
        st = aggregates[config]
        st["requested"] += 1
        st["hit1"] += h1
        st["hit5"] += h5
        st["rr"] += rr
        st["valid"] += int(tier != "empty")
        st["answered"] += int(is_answered)
        st["literal_refusal"] += int(tier == "literal_refusal")
        st["substantive_refusal"] += int(tier == "substantive_abstain")
        st["failed"] += int(tier == "empty")
        st["em"] += em
        st["lenient"] += lenient
        st["all_request_em"] += em
        st["all_request_lenient"] += lenient
        if config != "direct":
            st["answered_hit5"] += int(h5 and is_answered)
            st["correct_hit5"] += int(h5 and is_answered and lenient)
            st["answered_miss5"] += int(not h5 and is_answered)
            st["correct_miss5"] += int(not h5 and is_answered and lenient)
        paired[config][key] = {"em": em, "lenient": lenient, "h5": h5}
        per_question[(key, config)] = {"em": em, "lenient": lenient, "answered": is_answered}

    summary = []
    for config in sorted(aggregates):
        st = aggregates[config]
        requested = int(st["requested"])
        answered = int(st["answered"])
        row = {
            "config": config,
            "requested": requested,
            "valid": int(st["valid"]),
            "coverage": st["valid"] / max(requested, 1),
            "answer_rate": answered / max(requested, 1),
            "literal_refusal_rate": st["literal_refusal"] / max(requested, 1),
            "substantive_refusal_rate": st["substantive_refusal"] / max(requested, 1),
            "failed_rate": st["failed"] / max(requested, 1),
            "answered_em": st["em"] / max(answered, 1),
            "answered_lenient": st["lenient"] / max(answered, 1),
            "all_request_em": st["all_request_em"] / max(requested, 1),
            "all_request_lenient": st["all_request_lenient"] / max(requested, 1),
            "retrieval_hit1": st["hit1"] / max(requested, 1) if config != "direct" else None,
            "retrieval_hit5": st["hit5"] / max(requested, 1) if config != "direct" else None,
            "retrieval_mrr": st["rr"] / max(requested, 1) if config != "direct" else None,
            "p_answered_hit5": st["answered_hit5"] / max(st["hit5"], 1) if config != "direct" else None,
            "p_lenient_hit5_answered": st["correct_hit5"] / max(st["answered_hit5"], 1) if config != "direct" else None,
            "p_lenient_miss5_answered": st["correct_miss5"] / max(st["answered_miss5"], 1) if config != "direct" else None,
        }
        summary.append(row)

    configs = sorted(paired)
    pairs = []
    for baseline in ("bm25", "rrf", "zs_ce"):
        if "mixed" not in paired or baseline not in paired:
            continue
        common = paired["mixed"].keys() & paired[baseline].keys()
        left_lenient = {q: paired["mixed"][q]["lenient"] for q in common}
        right_lenient = {q: paired[baseline][q]["lenient"] for q in common}
        left_em = {q: paired["mixed"][q]["em"] for q in common}
        right_em = {q: paired[baseline][q]["em"] for q in common}
        cluster_subset = {q: clusters[q] for q in common}
        d_len, lo_len, hi_len = paired_cluster_bootstrap(left_lenient, right_lenient, cluster_subset)
        d_em, lo_em, hi_em = paired_cluster_bootstrap(left_em, right_em, cluster_subset, seed=20261219)
        pairs.append({"comparison": f"mixed - {baseline}", "n_questions": len(common),
                      "n_documents": len(set(cluster_subset.values())),
                      "delta_all_request_lenient": d_len, "lenient_ci_low": lo_len, "lenient_ci_high": hi_len,
                      "delta_all_request_em": d_em, "em_ci_low": lo_em, "em_ci_high": hi_em})

    output_dir = os.path.dirname(output_path) or "."
    os.makedirs(output_dir, exist_ok=True)
    csv_path = os.path.splitext(output_path)[0] + ".csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)
    pair_path = os.path.splitext(output_path)[0] + "_paired.csv"
    with open(pair_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(pairs[0].keys()) if pairs else ["comparison"])
        writer.writeheader()
        writer.writerows(pairs)

    lines = [
        "# 检索—答案配对分析（修正版评分；描述性统一生成协议）", "",
        "已答准确率以已作答题为分母；全请求准确率将拒答、空输出与生成失败计为错误。条件概率只描述已作答子集，不作因果解释。配置间全请求差值按相同问题配对，并按论文文档聚类 bootstrap（2,000 次）。", "",
        "| 配置 | 请求 n | 覆盖率 | 作答率 | 字面拒答率 | 实质弃答率 | 失败率 | 已答 EM | 已答宽松命中 | 全请求 EM | 全请求宽松命中 | Hit@5 | MRR |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    ]
    for row in summary:
        def f(value): return "—" if value is None else f"{value:.3f}"
        lines.append("| " + " | ".join([row["config"], str(row["requested"]),
            f"{row['coverage']:.3f}", f"{row['answer_rate']:.3f}",
            f"{row['literal_refusal_rate']:.3f}", f"{row['substantive_refusal_rate']:.3f}",
            f"{row['failed_rate']:.3f}", f"{row['answered_em']:.3f}",
            f"{row['answered_lenient']:.3f}", f"{row['all_request_em']:.3f}",
            f"{row['all_request_lenient']:.3f}", f(row['retrieval_hit5']),
            f(row['retrieval_mrr'])]) + " |")
    lines += ["", "## 同题配对差值：混合微调减基线", "",
              "| 比较 | 题数 | 论文数 | 全请求宽松命中差 [95% CI] | 全请求 EM 差 [95% CI] |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for row in pairs:
        lines.append(f"| {row['comparison']} | {row['n_questions']} | {row['n_documents']} | "
                     f"{row['delta_all_request_lenient']:+.3f} [{row['lenient_ci_low']:+.3f}, {row['lenient_ci_high']:+.3f}] | "
                     f"{row['delta_all_request_em']:+.3f} [{row['em_ci_low']:+.3f}, {row['em_ci_high']:+.3f}] |")
    lines += ["", "## 检索命中条件下的描述性比例", "",
              "| 配置 | P(已作答∣Hit@5) | P(宽松命中∣Hit@5，已作答) | P(宽松命中∣未命中，已作答) |",
              "| --- | ---: | ---: | ---: |"]
    for row in summary:
        if row["config"] == "direct":
            continue
        lines.append(f"| {row['config']} | {row['p_answered_hit5']:.3f} | "
                     f"{row['p_lenient_hit5_answered']:.3f} | {row['p_lenient_miss5_answered']:.3f} |")
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: s38_answer_retrieval_linkage.py MANIFEST ANSWERS OUTPUT_MD")
    main(*sys.argv[1:])
