#!/usr/bin/env python
"""Build a fixed-seed expanded end-to-end QASPER manifest.

The fixed answer-quality table uses 20 QASPER questions.  This script creates
an independent secondary endpoint set sampled from the 1,241-question official
QASPER test expansion.  It keeps the comparison paired by question and uses
four reproducible configurations for which expanded Top-5 rankings exist:
BM25, RRF, zero-shot Cross-Encoder, and the mixed supervised reranker.

The generator receives only question text and retrieved context.  Gold answers
and gold evidence are stored as offline scoring metadata in the manifest and
are never inserted into context_text.

Usage:
  python -I s37_build_answerquality_expanded_manifest.py \
    results/raw/aq_expanded_200 --n 200 --seed 20261214
"""
import argparse
import json
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_cf as L

PAGE_CHARS = 1500
DIRECT_CAP = 120000
CONFIGS = ("bm25", "rrf", "zs_ce", "mixed")


def stratum(row):
    count = len(row.get("evidence_pages") or [])
    return "1" if count == 1 else "2" if count == 2 else "3+"


def sample_stratified(rows, n, seed):
    if n >= len(rows):
        return sorted(rows, key=lambda r: (stratum(r), r["question_id"]))
    rng = random.Random(seed)
    groups = defaultdict(list)
    for row in rows:
        groups[stratum(row)].append(row)
    for values in groups.values():
        rng.shuffle(values)

    total = len(rows)
    exact = {key: n * len(values) / total for key, values in groups.items()}
    quotas = {key: min(len(values), int(value)) for key, value in exact.items()}
    remaining = n - sum(quotas.values())
    order = sorted(exact, key=lambda key: exact[key] - quotas[key], reverse=True)
    for key in order:
        if remaining <= 0:
            break
        if quotas[key] < len(groups[key]):
            quotas[key] += 1
            remaining -= 1

    selected = []
    for key in sorted(groups):
        selected.extend(groups[key][:quotas[key]])
    rng.shuffle(selected)
    return selected[:n]


def load_rows(path):
    data = json.load(open(path, encoding="utf-8"))
    return data["test"]


def load_expanded_rows(path, field):
    data = json.load(open(path, encoding="utf-8"))
    return {row["qid"]: row.get(field, []) for row in data["rows"]}


def context_from_paras(pages, order):
    return "\n\n".join(
        f"[Paragraph {page}]\n{pages[page][:PAGE_CHARS]}"
        for page in order[:5]
        if page in pages
    )


def direct_context(pages):
    full = "\n\n".join(f"[Paragraph {page}]\n{pages[page]}" for page in sorted(pages))
    if len(full) <= DIRECT_CAP:
        return full
    half = DIRECT_CAP // 2
    return full[:half] + "\n\n[TRUNCATED_PARAGRAPHS]\n\n" + full[-half:]


def qid_for(config, row):
    return f"aqx::{config}::qasper::{row['doc_id']}::{row['question_id']}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("outdir", nargs="?", default="results/raw/aq_expanded_200")
    parser.add_argument("--n", type=int, default=200)
    parser.add_argument("--seed", type=int, default=20261214)
    args = parser.parse_args()
    if args.n < 1:
        raise SystemExit("--n must be positive")

    questions = load_rows("data_splits/eval_qasper_test1241.json")
    selected = sample_stratified(questions, min(args.n, len(questions)), args.seed)
    mixed_path = "results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json"
    zs_path = "results/raw/zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json"
    mixed = json.load(open(mixed_path, encoding="utf-8"))["rows"]
    zs = json.load(open(zs_path, encoding="utf-8"))["rows"]
    mixed_by_qid = {row["qid"]: row for row in mixed}
    zs_by_qid = {row["qid"]: row for row in zs}

    os.makedirs(args.outdir, exist_ok=True)
    output = []
    skipped = Counter()
    for question in selected:
        doc_id = question["doc_id"]
        pages = L.load_pages("data/qasper_pages", doc_id)
        if pages is None or not L.corpus_pages(pages):
            skipped["missing_pages"] += 1
            continue
        bm25, _, rrf = L.retrieve(pages, question["question"])
        expanded_qid = f"gen_ev::qasper::test::{doc_id}::{question['question_id']}"
        mixed_row = mixed_by_qid.get(expanded_qid)
        zs_row = zs_by_qid.get(expanded_qid)
        if mixed_row is None or zs_row is None:
            skipped["missing_rank"] += 1
            continue
        rankings = {
            "bm25": bm25[:5],
            "rrf": rrf[:5],
            "zs_ce": zs_row.get("zs_none_top5", [])[:5],
            "mixed": mixed_row.get("finetuned_none_top5", [])[:5],
        }
        for config in CONFIGS:
            top5 = [int(page) for page in rankings[config] if int(page) in pages]
            if not top5:
                skipped[f"empty_{config}"] += 1
                continue
            output.append({
                "qid": qid_for(config, question),
                "config": config,
                "dataset": "qasper_expanded",
                "question": question["question"],
                "context_text": context_from_paras(pages, top5),
                "answer": question["answer"],
                "answer_format": question.get("answer_format", "Str"),
                "gold_pages": question.get("evidence_pages", []),
                "retrieval_top5": top5,
                "question_id": question["question_id"],
                "stratum": stratum(question),
            })
        output.append({
            "qid": qid_for("direct", question),
            "config": "direct",
            "dataset": "qasper_expanded",
            "question": question["question"],
            "context_text": direct_context(pages),
            "answer": question["answer"],
            "answer_format": question.get("answer_format", "Str"),
            "gold_pages": question.get("evidence_pages", []),
            "retrieval_top5": [],
            "question_id": question["question_id"],
            "stratum": stratum(question),
        })

    manifest_path = os.path.join(args.outdir, "aq_manifest_expanded.jsonl")
    with open(manifest_path, "w", encoding="utf-8") as handle:
        for row in output:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    meta = {
        "source": "data_splits/eval_qasper_test1241.json",
        "requested_questions": len(selected),
        "questions_written": len({row["question_id"] for row in output}),
        "rows_written": len(output),
        "configs": list(CONFIGS) + ["direct"],
        "seed": args.seed,
        "strata": dict(Counter(stratum(row) for row in selected)),
        "skipped": dict(skipped),
        "protocol": "paired QASPER endpoint secondary set; same generator, temperature 0, Top-5 retrieved paragraphs",
    }
    with open(os.path.join(args.outdir, "aq_manifest_expanded_meta.json"), "w", encoding="utf-8") as handle:
        json.dump(meta, handle, ensure_ascii=False, indent=2)
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
