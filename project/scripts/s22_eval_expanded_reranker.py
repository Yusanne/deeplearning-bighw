#!/usr/bin/env python
"""Evaluate a trained reranker on the expanded QASPER test set.

This pass intentionally uses only the runtime-safe ``[NO_ANSWER]`` slot.
The frozen 20-question slice remains the place where the generated-answer
slot is reported; this expanded run measures evidence ranking at scale.
"""
import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_cf as L


MAX_CHARS = 3500


def hit_metrics(order, gold):
    return (
        int(any(p in gold for p in order[:1])),
        int(any(p in gold for p in order[:5])),
        next((1.0 / i for i, p in enumerate(order, 1) if p in gold), 0.0),
    )


def load_model(checkpoint, base_model, device):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    if os.path.isdir(checkpoint):
        candidates = glob.glob(os.path.join(checkpoint, "epoch*.pt"))
        if candidates:
            checkpoint = max(candidates, key=lambda p: int(re.search(r"epoch(\d+)", p).group(1)))
    tok = AutoTokenizer.from_pretrained(base_model, local_files_only=True)
    net = AutoModelForSequenceClassification.from_pretrained(base_model, local_files_only=True)
    state = torch.load(checkpoint, map_location="cpu")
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
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--topk", type=int, default=20)
    args = ap.parse_args()

    import torch
    torch.set_num_threads(min(8, os.cpu_count() or 1))
    net, tok, resolved = load_model(args.checkpoint, args.base_model, args.device)

    @torch.no_grad()
    def score(pairs):
        values = []
        for start in range(0, len(pairs), args.batch_size):
            batch = tok(pairs[start:start + args.batch_size], padding=True,
                        truncation=True, max_length=args.max_length,
                        return_tensors="pt").to(args.device)
            values.extend(net(**batch).logits.squeeze(-1).detach().cpu().tolist())
        return values

    ev = json.load(open(args.eval_path, encoding="utf-8"))
    questions = ev["test"]
    rows = []
    bucket = {"bm25": [], "tfidf_proxy": [], "rrf": [], "finetuned_none": []}
    for idx, r in enumerate(questions, 1):
        pages = L.load_pages(args.pages_dir, r["doc_id"])
        if not pages or not L.corpus_pages(pages):
            continue
        gold = [int(p) for p in r["evidence_pages"] if int(p) in pages]
        bm, tf, rrf = L.retrieve(pages, r["question"])
        cand = rrf[:args.topk]
        q = f"Question: {r['question']}\nAnswer: [NO_ANSWER]"
        scores = score([(q, pages[p][:MAX_CHARS]) for p in cand])
        order = [cand[i] for i in sorted(range(len(cand)), key=lambda j: -scores[j])]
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
