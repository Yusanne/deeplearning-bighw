#!/usr/bin/env python3
"""Extract paired BM25 and Mixed controls for the Qwen3 E2E add-on."""
import argparse
import json
import os
from collections import Counter


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="results/raw/aq_expanded_200/aq_manifest_expanded.jsonl")
    ap.add_argument("--outdir", default="results/raw/aq_expanded_200_qwen3_e2e/matched_controls")
    args = ap.parse_args()

    source = read_jsonl(args.source)
    selected = [row for row in source if row.get("config") in {"bm25", "mixed"}]
    counts = Counter(row["config"] for row in selected)
    if counts != {"bm25": 200, "mixed": 200}:
        raise ValueError(f"Expected 200 BM25 and 200 Mixed rows, found {dict(counts)}")
    keys = {
        config: {f"{row['qid'].split('::')[3]}::{row['question_id']}"
                 for row in selected if row["config"] == config}
        for config in ("bm25", "mixed")
    }
    if keys["bm25"] != keys["mixed"] or len(keys["bm25"]) != 200:
        raise ValueError("BM25 and Mixed rows are not paired on the same 200 questions")

    os.makedirs(args.outdir, exist_ok=True)
    manifest_path = os.path.join(args.outdir, "aq_manifest_matched_controls.jsonl")
    with open(manifest_path, "w", encoding="utf-8") as handle:
        for row in selected:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    meta = {
        "purpose": "Same-run generator controls for the post-hoc Qwen3 end-to-end comparison",
        "source_manifest": args.source,
        "questions": 200,
        "rows": len(selected),
        "config_counts": dict(counts),
        "pairing": "BM25 and Mixed each cover the exact same 200 document-question pairs as the Qwen3 add-on",
        "status": "manifest_only_generation_not_run",
        "output_manifest": manifest_path,
    }
    with open(os.path.join(args.outdir, "manifest_meta.json"), "w", encoding="utf-8") as handle:
        json.dump(meta, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
