#!/usr/bin/env python3
"""Paired paper-cluster analysis for the Qwen3 end-to-end reranker add-on."""
import argparse
import csv
import json
import os
import random
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s36_score_answer_quality import extract_answer, score, tier_of
from s38_answer_retrieval_linkage import percentile


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def parse_identity(row):
    parts = row["qid"].split("::")
    if len(parts) < 5:
        raise ValueError(f"Unexpected qid format: {row['qid']}")
    doc_id = parts[3]
    question_id = str(row.get("question_id") or parts[-1])
    return f"{doc_id}::{question_id}", doc_id


def bootstrap_delta(left, right, clusters, repetitions=2000, seed=20261220):
    by_doc = defaultdict(list)
    for key in left.keys() & right.keys():
        by_doc[clusters[key]].append(left[key] - right[key])
    docs = sorted(by_doc)
    n = sum(len(by_doc[doc]) for doc in docs)
    if not docs or not n:
        return 0.0, 0.0, 0.0
    point = sum(sum(by_doc[doc]) for doc in docs) / n
    rng = random.Random(seed)
    draws = []
    for _ in range(repetitions):
        sampled = [rng.choice(docs) for _ in docs]
        values = [value for doc in sampled for value in by_doc[doc]]
        draws.append(sum(values) / len(values) if values else 0.0)
    return point, percentile(draws, 0.025), percentile(draws, 0.975)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("answers")
    ap.add_argument("outdir")
    ap.add_argument("--bootstrap", type=int, default=2000)
    args = ap.parse_args()

    manifest_rows = read_jsonl(args.manifest)
    answer_rows = read_jsonl(args.answers)
    manifest = {row["qid"]: row for row in manifest_rows}
    if len(manifest) != len(manifest_rows):
        raise ValueError("Manifest has duplicate qids")
    answers = {row["qid"]: row for row in answer_rows}

    outcomes = defaultdict(dict)
    clusters = {}
    for qid, row in manifest.items():
        pair_key, doc_id = parse_identity(row)
        config = row["config"]
        if pair_key in outcomes[config]:
            raise ValueError(f"Duplicate question for {config}: {pair_key}")
        answer_row = answers.get(qid, {})
        answer = extract_answer(answer_row.get("gen_answer"))
        answered = not answer_row.get("failed") and bool(answer) and tier_of(answer) == "answered"
        lenient, em = score(row.get("answer", ""), row.get("answer_format", "Str"), answer) if answered else (0, 0)
        gold = {int(page) for page in (row.get("gold_pages") or [])}
        top5 = [int(page) for page in (row.get("retrieval_top5") or [])[:5]]
        hit5 = int(bool(gold.intersection(top5)))
        outcomes[config][pair_key] = {
            "answered": int(answered),
            "all_request_em": int(em),
            "all_request_lenient": int(lenient),
            "hit5": hit5,
        }
        clusters[pair_key] = doc_id

    qwen = outcomes.get("qwen3_reranker")
    if not qwen:
        raise ValueError("No qwen3_reranker rows found")
    target_configs = [name for name in ("bm25", "rrf", "zs_ce", "mixed") if name in outcomes]
    if not target_configs:
        raise ValueError("No paired baseline rows found")

    aggregate_rows = []
    for config in ["qwen3_reranker", *target_configs]:
        values = outcomes[config]
        aggregate_rows.append({
            "config": config,
            "n_questions": len(values),
            "answer_rate": sum(v["answered"] for v in values.values()) / max(len(values), 1),
            "all_request_em": sum(v["all_request_em"] for v in values.values()) / max(len(values), 1),
            "all_request_lenient": sum(v["all_request_lenient"] for v in values.values()) / max(len(values), 1),
            "hit5": sum(v["hit5"] for v in values.values()) / max(len(values), 1),
        })

    pair_rows = []
    for index, baseline in enumerate(target_configs):
        common = qwen.keys() & outcomes[baseline].keys()
        if len(common) != len(qwen):
            raise ValueError(f"Unpaired questions: qwen3={len(qwen)}, {baseline}={len(common)}")
        cluster_subset = {key: clusters[key] for key in common}
        row = {"comparison": f"qwen3_reranker - {baseline}", "n_questions": len(common),
               "n_documents": len(set(cluster_subset.values()))}
        for metric in ("all_request_lenient", "all_request_em", "hit5"):
            left = {key: qwen[key][metric] for key in common}
            right = {key: outcomes[baseline][key][metric] for key in common}
            point, low, high = bootstrap_delta(
                left, right, cluster_subset, args.bootstrap, 20261220 + index * 7 + len(metric)
            )
            row[f"{metric}_delta"] = point
            row[f"{metric}_ci_low"] = low
            row[f"{metric}_ci_high"] = high
        pair_rows.append(row)

    os.makedirs(args.outdir, exist_ok=True)
    for filename, rows in (("qwen3_e2e_summary.csv", aggregate_rows),
                           ("qwen3_e2e_paired.csv", pair_rows)):
        with open(os.path.join(args.outdir, filename), "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    lines = [
        "# Qwen3-Reranker 端到端补充比较", "",
        f"同一 200 题、同一 Qwen2.5-7B-Instruct 生成协议；配对差异按论文聚类 bootstrap（{args.bootstrap:,} 次）。",
        "本结果为后续补充实验，不替换冻结的主实验。全请求正确率将弃答和生成失败计为错误。", "",
        "| 配置 | 题数 | 作答率 | 全请求 EM | 全请求宽松命中 | Hit@5 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in aggregate_rows:
        lines.append(f"| {row['config']} | {row['n_questions']} | {row['answer_rate']:.3f} | "
                     f"{row['all_request_em']:.3f} | {row['all_request_lenient']:.3f} | {row['hit5']:.3f} |")
    lines += ["", "## Qwen3 减基线：同题配对差值 [95% CI]", "",
              "| 比较 | n | 论文数 | 全请求宽松命中 | 全请求 EM | Hit@5 |",
              "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for row in pair_rows:
        def ci(metric):
            return (f"{row[metric + '_delta']:+.3f} "
                    f"[{row[metric + '_ci_low']:+.3f}, {row[metric + '_ci_high']:+.3f}]")
        lines.append(f"| {row['comparison']} | {row['n_questions']} | {row['n_documents']} | "
                     f"{ci('all_request_lenient')} | {ci('all_request_em')} | {ci('hit5')} |")
    output_path = os.path.join(args.outdir, "qwen3_e2e_paired.md")
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
