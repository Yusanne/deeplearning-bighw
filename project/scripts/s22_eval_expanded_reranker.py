#!/usr/bin/env python
"""Evaluate a trained reranker on the expanded QASPER test set.

This pass intentionally uses only the runtime-safe ``[NO_ANSWER]`` slot.
The frozen 20-question slice remains the place where the generated-answer
slot is reported; this expanded run measures evidence ranking at scale.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runtime_limits
if __name__ == "__main__":
    runtime_limits.prepare_host()
import lib_cf as L
from reranker_core import gold_indices, hit_metrics, latest_epoch, rank



def load_model(checkpoint, base_model, device):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    checkpoint = latest_epoch(checkpoint)
    tok = AutoTokenizer.from_pretrained(base_model, local_files_only=True)
    net = AutoModelForSequenceClassification.from_pretrained(base_model, local_files_only=True)
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    if isinstance(state, dict) and "state_dict" in state:
        state = state["state_dict"]
    net.load_state_dict(state)
    net.to(device).eval()
    return net, tok, checkpoint


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("checkpoint")
    ap.add_argument("eval_path")
    ap.add_argument("pages_dir")
    ap.add_argument("outdir")
    ap.add_argument("--base-model", default="cross-encoder/ms-marco-MiniLM-L6-v2")
    ap.add_argument("--device", default="npu")
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--topk", type=int, default=20)
    args = ap.parse_args()
    runtime_limits.configure_device(args.device)

    net, tok, resolved = load_model(args.checkpoint, args.base_model, args.device)

    ev = json.load(open(args.eval_path, encoding="utf-8"))
    questions = ev["test"]
    rows = []
    bucket = {"bm25": [], "tfidf_proxy": [], "rrf": [], "finetuned_none": []}
    for idx, r in enumerate(questions, 1):
        pages = L.load_pages(args.pages_dir, r["doc_id"])
        if not pages or not L.corpus_pages(pages):
            continue
        gold, _ = gold_indices(pages, r, True)
        bm, tf, rrf = L.retrieve(pages, r["question"])
        cand = rrf[:args.topk]
        order = rank(net, tok, pages, cand, r["question"], args.device,
                     args.max_length, args.batch_size)
        orders = {"bm25": bm, "tfidf_proxy": tf, "rrf": rrf,
                  "finetuned_none": order}
        metrics = {name: hit_metrics(value, gold) for name, value in orders.items()}
        for name in bucket:
            bucket[name].append(metrics[name])
        rows.append({"split": "test", "dataset": "qasper",
                     "qid": f"gen_ev::qasper::test::{r['doc_id']}::{r['question_id']}",
                     "gold": gold, "metrics": metrics,
                     "finetuned_none_top5": order[:5]})
        if idx % 100 == 0:
            print(f"test: {idx}/{len(questions)} questions", flush=True)

    metrics = {name: {"hit1": round(sum(v[0] for v in values) / max(len(values), 1), 4),
                      "hit5": round(sum(v[1] for v in values) / max(len(values), 1), 4),
                      "mrr": round(sum(v[2] for v in values) / max(len(values), 1), 4),
                      "n": len(values)} for name, values in bucket.items()}
    result = {"checkpoint": resolved, "eval_path": args.eval_path,
              "pages_dir": args.pages_dir, "answer_slot": "none",
              "metrics": {"test": metrics}, "rows": rows,
              "note": "Expanded QASPER official test; evidence-only auxiliary evaluation; generated-answer slot is not used."}
    os.makedirs(args.outdir, exist_ok=True)
    with open(os.path.join(args.outdir, "expanded_reranker_eval.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps({"n": len(rows), "metrics": metrics}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
