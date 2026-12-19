#!/usr/bin/env python3
"""Build a supplementary paired E2E manifest for cached BGE and Qwen3 rankings.

Uses the exact 200 QASPER questions already frozen in
results/raw/aq_expanded_200/aq_manifest_expanded.jsonl. It does not rerank,
resample, or change the existing five-configuration experiment.

Run from the project directory:
  python -I scripts/s49_build_answerquality_modern_e2e_manifest.py
"""
import json
import os
import sys
import argparse
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_cf as L


BASE_MANIFEST = "results/raw/aq_expanded_200/aq_manifest_expanded.jsonl"
RANK_FILES = {
    "bge_reranker": "results/raw/bge_reranker_qasper_test1241/expanded_zeroshot_rerank.json",
    "qwen3_reranker": "results/raw/qwen3_reranker_qasper_test1241/expanded_zeroshot_rerank.json",
}
PAGE_CHARS = 1500


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def read_rankings(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    return {row["qid"]: row for row in data["rows"]}


def make_context(pages, top5):
    return "\n\n".join(
        f"[Paragraph {page}]\n{pages[page][:PAGE_CHARS]}"
        for page in top5
        if page in pages
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", choices=tuple(RANK_FILES), default="qwen3_reranker",
                        help="Build one modern baseline manifest; Qwen3 is the primary add-on.")
    parser.add_argument("--outdir", default=None,
                        help="Output directory (defaults to a config-specific directory).")
    args = parser.parse_args()
    outdir = args.outdir or f"results/raw/aq_expanded_200_{args.config}_e2e"

    base_rows = read_jsonl(BASE_MANIFEST)
    selected = {}
    for row in base_rows:
        if row.get("config") != "bm25":
            continue
        qid = row["qid"]
        prefix = "aqx::bm25::qasper::"
        if not qid.startswith(prefix):
            raise ValueError(f"Unexpected base qid format: {qid}")
        doc_id, question_id = qid[len(prefix):].rsplit("::", 1)
        canonical_qid = f"gen_ev::qasper::test::{doc_id}::{question_id}"
        selected[canonical_qid] = {
            "doc_id": doc_id,
            "question_id": question_id,
            "base": row,
        }
    if len(selected) != 200:
        raise ValueError(f"Expected the frozen 200-question set; found {len(selected)}")

    rankings = {args.config: read_rankings(RANK_FILES[args.config])}
    out_rows, counts = [], Counter()
    for canonical_qid, item in selected.items():
        base = item["base"]
        pages = L.load_pages("data/qasper_pages", item["doc_id"])
        if not pages:
            raise ValueError(f"Missing QASPER pages for {item['doc_id']}")

        for config, rows_by_qid in rankings.items():
            ranked_row = rows_by_qid.get(canonical_qid)
            if ranked_row is None:
                raise ValueError(f"Missing {config} ranking for {canonical_qid}")
            top5 = [int(page) for page in ranked_row.get("zs_none_top5", [])[:5]
                    if int(page) in pages]
            if len(top5) != 5:
                raise ValueError(f"Expected five valid pages for {config}/{canonical_qid}")

            out_rows.append({
                "qid": f"aqx::{config}::qasper::{item['doc_id']}::{item['question_id']}",
                "config": config,
                "dataset": "qasper_expanded_supplementary",
                "question": base["question"],
                "context_text": make_context(pages, top5),
                "answer": base["answer"],
                "answer_format": base.get("answer_format", "Str"),
                "gold_pages": base.get("gold_pages", []),
                "retrieval_top5": top5,
                "question_id": item["question_id"],
                "stratum": base["stratum"],
                "ranking_source_qid": canonical_qid,
            })
            counts[config] += 1

    os.makedirs(outdir, exist_ok=True)
    manifest_path = os.path.join(outdir, f"aq_manifest_{args.config}_e2e.jsonl")
    with open(manifest_path, "w", encoding="utf-8") as handle:
        for row in out_rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    meta = {
        "purpose": "Supplementary E2E evaluation of cached modern reranker outputs",
        "base_manifest": BASE_MANIFEST,
        "questions": len(selected),
        "rows": len(out_rows),
        "config_counts": dict(counts),
        "ranking_files": {args.config: RANK_FILES[args.config]},
        "generator_protocol": "Reuse s40 Qwen2.5-7B-Instruct protocol; same frozen 200 questions and Top-5 context budget",
        "status": "manifest_only_generation_not_run",
        "note": "Post-hoc supplementary comparison; do not merge into the frozen primary E2E table.",
        "output_manifest": manifest_path,
    }
    with open(os.path.join(outdir, "manifest_meta.json"), "w", encoding="utf-8") as handle:
        json.dump(meta, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"manifest": manifest_path, **meta}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
