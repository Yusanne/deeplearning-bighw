#!/usr/bin/env python3
"""Merge Qwen3 answers with the same-run BM25/Mixed controls for paired analysis.

The frozen five-config experiment remains separate. The default output contains
600 rows from the exact same 200 questions and Qwen2.5 inference environment.
Duplicate answer records are resolved by keeping the last record for each qid,
matching the existing scoring scripts' behavior.
"""
import argparse
import json
import os
from collections import Counter


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSON in {path}:{line_no}: {exc}") from exc
    return rows


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def question_key(row):
    parts = row["qid"].split("::")
    if len(parts) < 5:
        raise ValueError(f"Unexpected qid: {row['qid']}")
    return parts[3], str(row.get("question_id") or parts[-1])


def unique_by_qid(rows, source):
    by_qid = {}
    for row in rows:
        qid = row["qid"]
        if qid in by_qid:
            raise ValueError(f"Duplicate manifest qid in {source}: {qid}")
        by_qid[qid] = row
    return by_qid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-manifest", default="results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aq_manifest_matched_controls.jsonl")
    ap.add_argument("--base-answers", default="results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aqx_answers_controls_qwen7b.jsonl")
    ap.add_argument("--addon-manifest", default="results/raw/aq_expanded_200_qwen3_e2e/aq_manifest_qwen3_e2e.jsonl")
    ap.add_argument("--addon-answers", default="results/raw/aq_expanded_200_qwen3_e2e/aqx_answers_qwen3_qwen7b.jsonl")
    ap.add_argument("--outdir", default="results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged")
    args = ap.parse_args()

    base_rows = read_jsonl(args.base_manifest)
    addon_rows = read_jsonl(args.addon_manifest)
    base = unique_by_qid(base_rows, args.base_manifest)
    addon = unique_by_qid(addon_rows, args.addon_manifest)
    base_pairs = {question_key(row) for row in base_rows if row.get("config") == "bm25"}
    addon_pairs = {question_key(row) for row in addon_rows}
    if len(base_pairs) != 200 or len(addon_pairs) != 200 or base_pairs != addon_pairs:
        raise ValueError(
            f"Question mismatch: base={len(base_pairs)}, addon={len(addon_pairs)}, "
            f"same_set={base_pairs == addon_pairs}"
        )
    if any(row.get("config") != "qwen3_reranker" for row in addon_rows):
        raise ValueError("Addon manifest contains a configuration other than qwen3_reranker")

    manifest_rows = base_rows + addon_rows
    all_qids = [row["qid"] for row in manifest_rows]
    if len(all_qids) != len(set(all_qids)):
        raise ValueError("Base and addon manifests contain colliding qids")

    answer_by_qid = {}
    answer_lines = Counter()
    answer_duplicates = Counter()
    for label, path in (("base", args.base_answers), ("addon", args.addon_answers)):
        for row in read_jsonl(path):
            qid = row.get("qid")
            if qid not in set(all_qids):
                continue
            answer_lines[label] += 1
            if qid in answer_by_qid:
                answer_duplicates[label] += 1
            answer_by_qid[qid] = row

    os.makedirs(args.outdir, exist_ok=True)
    manifest_path = os.path.join(args.outdir, "aq_manifest_merged.jsonl")
    answers_path = os.path.join(args.outdir, "aq_answers_merged.jsonl")
    write_jsonl(manifest_path, manifest_rows)
    write_jsonl(answers_path, [answer_by_qid[qid] for qid in all_qids if qid in answer_by_qid])
    config_counts = Counter(row["config"] for row in manifest_rows)
    meta = {
        "purpose": "Post-hoc same-stack paired comparison: BM25/Mixed controls plus Qwen3 on the same 200 questions",
        "base_questions": len(base_pairs),
        "addon_questions": len(addon_pairs),
        "manifest_rows": len(manifest_rows),
        "config_rows": dict(config_counts),
        "unique_answer_records": len(answer_by_qid),
        "missing_answer_records": len(all_qids) - len(answer_by_qid),
        "answer_lines_read": dict(answer_lines),
        "duplicate_answer_lines_dropped": dict(answer_duplicates),
        "duplicate_policy": "last record per qid, consistent with s36/s38 scoring",
        "question_pairing": "doc_id + question_id; exact same 200 questions required",
        "outputs": {"manifest": manifest_path, "answers": answers_path},
    }
    with open(os.path.join(args.outdir, "merge_meta.json"), "w", encoding="utf-8") as handle:
        json.dump(meta, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
