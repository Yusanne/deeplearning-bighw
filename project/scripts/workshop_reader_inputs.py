#!/usr/bin/env python3
"""Construct reader requests on papers excluded from the historical 200-question run."""
import argparse
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L
from reranker_core import query
from s37_build_answerquality_expanded_manifest import context_from_paras, PAGE_CHARS
from workshop_common import (CFG, RAW, RESULTS, QASPER, WORK, archived_id, check_ids, content_id,
                             index, load, save, save_lines, sha256, stream)
from workshop_rank import HISTORICAL, descending, score_many

CONTROLS = Path("configs/answer_controls_v1.json")
ORIGINAL = RAW / "aq_expanded_200/aq_manifest_expanded.jsonl"
ARCHIVES = {
    "mixed": (RAW / "formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json", "finetuned_none_top5"),
    "zero": (RAW / "zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json", "zs_none_top5"),
    "qwen3": (RAW / "qwen3_reranker_qasper_test1241/expanded_zeroshot_rerank.json", "zs_none_top5"),
}


def cohort():
    spec = load(CFG)["answer"]
    questions = index(load(QASPER)["test"], "question_id")
    old = index((r for r in stream(ORIGINAL) if r["config"] == "mixed"), "question_id")
    papers = {questions[q]["doc_id"] for q in old}
    if len(old) != 200 or len(papers) != 161:
        raise ValueError("Unexpected historical cohort")
    targets = {k: r for k, r in questions.items() if r["doc_id"] not in papers}
    if len(targets) != spec["questions"] or len({r["doc_id"] for r in targets.values()}) != spec["papers"]:
        raise ValueError("Unexpected paper-disjoint subset")
    return targets


def historical(questions):
    sources = {k: index(load(p)["rows"]) for k, (p, _) in ARCHIVES.items()}
    orders = {}
    for qid, row in questions.items():
        key = archived_id(row, "qasper")
        orders[qid] = {}
        for name, (_, field) in ARCHIVES.items():
            src = sources[name][key]
            if set(src["gold"]) != set(row["evidence_pages"]):
                raise ValueError(f"Misaligned archived ranking for {qid}")
            orders[qid][name] = src[field]
    return orders


def finalize_orders(questions, orders, threads):
    pairs = []
    for qid, row in questions.items():
        pages = L.load_pages("data/qasper_pages", row["doc_id"])
        bm25, _, _ = L.retrieve(pages, row["question"])
        r = orders[qid]
        r["bm25"] = bm25[:5]
        r["mixed_by_bm25"] = sorted(r["mixed"], key=bm25.index)
        pairs.extend((query(row["question"]), pages[p]) for p in r["bm25"])
    _, digest, logits = next(score_many(pairs, {"mixed": HISTORICAL["mixed"]}, threads))
    offset = 0
    for qid in questions:
        ranking = orders[qid]
        bm = ranking["bm25"]
        ranking["bm25_by_mixed"] = descending(bm, logits[offset:offset+len(bm)])
        offset += len(bm)
    if offset != len(logits):
        raise ValueError("Unmatched predictions")
    return digest


def make_requests(questions, orders, methods):
    """No gold, method name, or document ID goes to the reader."""
    spec = load(CFG)["answer"]
    if spec["top_k"] != 5 or spec["chars_per_paragraph"] != PAGE_CHARS:
        raise ValueError("Reader budget differs from the frozen context builder")
    check_ids(orders, questions, "reader questions")
    requests, records = {}, []
    for qid, row in questions.items():
        doc, question = row["doc_id"], row["question"]
        pages = L.load_pages("data/qasper_pages", doc)
        top = orders[qid]
        check_ids(top, methods, "retrieval configurations")
        for method, (source, _) in load(CONTROLS)["cells"].items():
            if method in top and set(top[method]) != set(top[source]):
                raise ValueError(f"Order manipulation changed membership for {qid}/{method}")
        for method in methods:
            chosen = top[method]
            if (len(set(chosen)) != len(chosen) or len(chosen) != min(5, len(L.corpus_pages(pages)))
                    or set(chosen) - set(L.corpus_pages(pages))):
                raise ValueError(f"Invalid top-5 for {qid}/{method}")
            context = context_from_paras(pages, chosen)
            rid = content_id(question, context)
            requests[rid] = {"qid": rid, "question": question, "context_text": context}
            records.append({"question_id": qid, "doc": doc, "config": method, "request": rid,
                            "retrieval_top5": chosen})
    return list(requests.values()), records


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--out", type=Path, default=RESULTS / "answers/validation")
    ap.add_argument("--requests", type=Path, default=WORK / "validation.jsonl")
    ap.add_argument("--rebuild", action="store_true",
                    help="Use published top-5s to reconstruct prompts without model weights")
    args = ap.parse_args()
    questions = cohort()
    control = load(CONTROLS)
    methods = list(control["cells"]) + control["other_orders"]
    assignments = args.out / "assignments.jsonl"
    if args.rebuild:
        orders = {k: {} for k in questions}
        for r in stream(assignments):
            orders[r["question_id"]][r["config"]] = r["retrieval_top5"]
    else:
        orders = historical(questions)
        digest = finalize_orders(questions, orders, args.threads)
    prompts, records = make_requests(questions, orders, methods)
    save_lines(args.requests, prompts)
    if args.rebuild:
        if (records != list(stream(assignments)) or
                sha256(args.requests) != load(args.out / "design.json")["requests_sha256"]):
            raise ValueError("Failed to reconstruct the published inputs")
        print(f"Verified {len(prompts)} prompts")
        return
    save_lines(assignments, records)
    meta = {"questions": len(questions), "documents": len({r["doc"] for r in records}),
            "cells": dict(Counter(r["config"] for r in records)), "requests": len(prompts),
            "assignments_sha256": sha256(assignments), "requests_sha256": sha256(args.requests),
            "checkpoint_sha256": digest,
            "inputs": {str(p): sha256(p) for p in
                       [CFG, CONTROLS, ORIGINAL, QASPER, *(x[0] for x in ARCHIVES.values())]}}
    save(args.out / "design.json", meta)
    print(meta)


if __name__ == "__main__":
    main()
