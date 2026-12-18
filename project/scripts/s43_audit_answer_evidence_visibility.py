#!/usr/bin/env python3
"""Audit whether annotated QASPER paragraphs were fully present in Top-5 text.

This is a passage-completeness proxy. QASPER provides paragraph IDs rather than
answer-span offsets, so this script does not claim that the answer-bearing span
or all sufficient evidence was visible.
"""
import csv
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

PAGE_CHARS = 1500


def main(manifest_path, pages_dir, output_path):
    page_cache = {}
    stats = defaultdict(lambda: defaultdict(int))
    with open(manifest_path, encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            config = row["config"]
            if config == "direct":
                continue
            qid = row["qid"]
            parts = qid.split("::")
            doc_id = parts[3]
            if doc_id not in page_cache:
                path = Path(pages_dir) / f"{doc_id}.json"
                page_cache[doc_id] = json.loads(path.read_text(encoding="utf-8"))
            pages = page_cache[doc_id]
            gold = {int(x) for x in row.get("gold_pages", [])}
            top5 = [int(x) for x in row.get("retrieval_top5", [])[:5]]
            hits = [p for p in top5 if p in gold]
            full_hits = [p for p in hits if len(str(pages.get(str(p), ""))) <= PAGE_CHARS]
            partial_hits = [p for p in hits if len(str(pages.get(str(p), ""))) > PAGE_CHARS]
            st = stats[config]
            st["requested"] += 1
            st["annotated_hit5"] += int(bool(hits))
            st["hit5_with_full_passage"] += int(bool(full_hits))
            st["hit5_with_partial_only"] += int(bool(hits) and not bool(full_hits))
            st["matched_gold_units"] += len(hits)
            st["matched_gold_units_full"] += len(full_hits)
            st["matched_gold_units_truncated"] += len(partial_hits)

    rows = []
    for config, st in sorted(stats.items()):
        n = st["requested"]
        h = st["annotated_hit5"]
        rows.append({
            "config": config,
            "requested": n,
            "annotated_hit5_questions": h,
            "hit5_with_full_gold_passage": st["hit5_with_full_passage"],
            "hit5_with_partial_only": st["hit5_with_partial_only"],
            "full_gold_units_in_top5": st["matched_gold_units_full"],
            "truncated_gold_units_in_top5": st["matched_gold_units_truncated"],
            "full_passage_rate_given_hit5": st["hit5_with_full_passage"] / max(h, 1),
        })

    out_dir = os.path.dirname(output_path) or "."
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.splitext(output_path)[0] + ".csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    lines = [
        "# Top-5 金标段落可见性审计", "",
        f"生成上下文为每个段落保留前 {PAGE_CHARS} 个字符。本审计统计标注段落是否完整进入上下文；QASPER 未提供答案片段的字符级起止位置，因此完整段落可见不等于答案句可见或证据充分。", "",
        "| 配置 | 请求题数 | 标注段落 Hit@5 题数 | 命中且至少一个金标段落完整可见 | 命中但只见截断段落 | Top-5 内完整金标段落数 | Top-5 内被截断金标段落数 | 完整段落可见率（Hit@5 条件下） |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append(f"| {row['config']} | {row['requested']} | {row['annotated_hit5_questions']} | "
                     f"{row['hit5_with_full_gold_passage']} | {row['hit5_with_partial_only']} | "
                     f"{row['full_gold_units_in_top5']} | {row['truncated_gold_units_in_top5']} | "
                     f"{row['full_passage_rate_given_hit5']:.3f} |")
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: s43_audit_answer_evidence_visibility.py MANIFEST PAGES_DIR OUTPUT_MD")
    main(*sys.argv[1:])
