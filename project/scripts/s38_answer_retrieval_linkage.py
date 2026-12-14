#!/usr/bin/env python
"""Summarize the paired relationship between retrieval and answer quality.

The output is descriptive: it reports retrieval Hit@5, answer coverage,
answer rate, lenient answer accuracy, and answer accuracy conditional on
retrieval Hit@5 or a retrieval miss.  It is intended to answer whether better
evidence localization consistently reaches the endpoint answer.

Usage:
  python -I s38_answer_retrieval_linkage.py \
    results/raw/aq_expanded_200/aq_manifest_expanded.jsonl \
    results/raw/aq_expanded_200/aq_answers_expanded.jsonl \
    results/tables/answer_retrieval_linkage_expanded.md
"""
import csv
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s36_score_answer_quality import extract_answer, score, tier_of


def retrieval_stats(gold_pages, top5):
    gold = {int(page) for page in (gold_pages or [])}
    order = [int(page) for page in (top5 or [])]
    hit1 = int(bool(order) and bool(gold.intersection(order[:1])))
    hit5 = int(bool(gold.intersection(order[:5])))
    rr = 0.0
    for index, page in enumerate(order, 1):
        if page in gold:
            rr = 1.0 / index
            break
    return hit1, hit5, rr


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

    stats = defaultdict(lambda: defaultdict(float))
    for qid, row in manifest.items():
        config = row["config"]
        st = stats[config]
        st["requested"] += 1
        h1, h5, rr = retrieval_stats(row.get("gold_pages"), row.get("retrieval_top5"))
        if config != "direct":
            st["retrieval_hit1"] += h1
            st["retrieval_hit5"] += h5
            st["retrieval_mrr"] += rr
        record = answers.get(qid, {})
        answer = extract_answer(record.get("gen_answer"))
        if record.get("failed") or not answer:
            continue
        st["valid"] += 1
        tier = tier_of(answer)
        if tier != "answered":
            continue
        st["answered"] += 1
        is_hit, _ = score(row.get("answer", ""), row.get("answer_format", "Str"), answer)
        st["lenient"] += is_hit
        if config != "direct":
            if h5:
                st["answered_hit5"] += 1
                st["correct_hit5"] += is_hit
            else:
                st["answered_miss5"] += 1
                st["correct_miss5"] += is_hit

    rows = []
    for config in sorted(stats):
        st = stats[config]
        requested = int(st["requested"])
        valid = int(st["valid"])
        answered = int(st["answered"])
        hit5 = int(st["retrieval_hit5"])
        rows.append({
            "config": config,
            "requested": requested,
            "valid": valid,
            "coverage": valid / max(requested, 1),
            "retrieval_hit1": st["retrieval_hit1"] / max(requested, 1) if config != "direct" else None,
            "retrieval_hit5": hit5 / max(requested, 1) if config != "direct" else None,
            "retrieval_mrr": st["retrieval_mrr"] / max(requested, 1) if config != "direct" else None,
            "answer_rate": answered / max(valid, 1),
            "answered_lenient": st["lenient"] / max(answered, 1),
            "p_answered_hit5": st["answered_hit5"] / max(hit5, 1) if config != "direct" else None,
            "p_correct_hit5": st["correct_hit5"] / max(st["answered_hit5"], 1) if config != "direct" else None,
            "p_correct_miss5": st["correct_miss5"] / max(st["answered_miss5"], 1) if config != "direct" else None,
        })

    output_dir = os.path.dirname(output_path) or "."
    os.makedirs(output_dir, exist_ok=True)
    csv_path = os.path.splitext(output_path)[0] + ".csv"
    columns = list(rows[0].keys()) if rows else ["config"]
    with open(csv_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# 检索—答案配对分析（描述性；统一生成协议）",
        "",
        "该表只在同一道题上配对比较证据定位与答案输出，不将相关性解释为因果效应。`P(correct|Hit@5)` 与 `P(correct|miss)` 仅对已作答题计算。",
        "",
        "| 配置 | 请求 n | 有效 n | 覆盖率 | 检索 Hit@5 | 检索 MRR | 作答率 | 已答宽松命中 | P(作答\u007cHit@5) | P(正确\u007cHit@5) | P(正确\u007cmiss) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        def fmt(value):
            return "—" if value is None else f"{value:.3f}"
        lines.append(
            f"| {row['config']} | {row['requested']} | {row['valid']} | {row['coverage']:.3f} | "
            f"{fmt(row['retrieval_hit5'])} | {fmt(row['retrieval_mrr'])} | {row['answer_rate']:.3f} | "
            f"{row['answered_lenient']:.3f} | {fmt(row['p_answered_hit5'])} | "
            f"{fmt(row['p_correct_hit5'])} | {fmt(row['p_correct_miss5'])} |"
        )
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: s38_answer_retrieval_linkage.py MANIFEST ANSWERS OUTPUT_MD")
    main(*sys.argv[1:])
