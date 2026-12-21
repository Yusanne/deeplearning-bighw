#!/usr/bin/env python3
"""Run the no-answer zero-shot Cross-Encoder on expanded QASPER test."""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runtime_limits
if __name__ == "__main__":
    runtime_limits.prepare_host()
import lib_cf as L


def metrics(order, gold):
    return (int(any(p in gold for p in order[:1])),
            int(any(p in gold for p in order[:5])),
            next((1.0 / i for i, p in enumerate(order, 1) if p in gold), 0.0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eval_path")
    ap.add_argument("pages_dir")
    ap.add_argument("outdir")
    ap.add_argument("--model", default=os.environ.get("RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L6-v2"))
    ap.add_argument("--device", default="npu")
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--topk", type=int, default=20)
    args = ap.parse_args()
    runtime_limits.configure_device(args.device)

    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    net = AutoModelForSequenceClassification.from_pretrained(args.model, local_files_only=True)
    net.to(args.device).eval()

    @torch.no_grad()
    def score(pairs):
        vals = []
        for start in range(0, len(pairs), args.batch_size):
            batch = tok(pairs[start:start + args.batch_size], padding=True,
                        truncation=True, max_length=args.max_length,
                        return_tensors="pt").to(args.device)
            vals.extend(net(**batch).logits.squeeze(-1).detach().cpu().tolist())
        return vals

    ev = json.load(open(args.eval_path, encoding="utf-8"))
    rows, bucket = [], {"bm25": [], "tfidf_proxy": [], "rrf": [], "zs_none": []}
    skipped = 0
    questions = ev["test"]
    for idx, r in enumerate(questions, 1):
        pages = L.load_pages(args.pages_dir, r["doc_id"])
        if not pages or not L.corpus_pages(pages):
            skipped += 1
            continue
        gold = [int(p) for p in r["evidence_pages"] if int(p) in pages]
        bm, tf, rrf = L.retrieve(pages, r["question"])
        cand = rrf[:args.topk]
        q = f"Question: {r['question']}\nAnswer: [NO_ANSWER]"
        scores = score([(q, pages[p][:3500]) for p in cand])
        order = [cand[i] for i in sorted(range(len(cand)), key=lambda j: -scores[j])]
        orders = {"bm25": bm, "tfidf_proxy": tf, "rrf": rrf, "zs_none": order}
        row_metrics = {name: metrics(order_, gold) for name, order_ in orders.items()}
        for name in bucket:
            bucket[name].append(row_metrics[name])
        rows.append({"split": "test", "dataset": "qasper", "qid": f"gen_ev::qasper::test::{r['doc_id']}::{r['question_id']}",
                     "gold": gold, "metrics": row_metrics, "zs_none_top5": order[:5]})
        if idx % 100 == 0:
            print(f"test: {idx}/{len(questions)}", flush=True)
    agg = {name: {"hit1": round(sum(v[0] for v in vals) / max(len(vals), 1), 4),
                  "hit5": round(sum(v[1] for v in vals) / max(len(vals), 1), 4),
                  "mrr": round(sum(v[2] for v in vals) / max(len(vals), 1), 4),
                  "n": len(vals)} for name, vals in bucket.items()}
    result = {"model": args.model, "eval_path": args.eval_path, "pages_dir": args.pages_dir,
              "answer_slot": "none", "skipped_missing_pages": skipped,
              "metrics": {"test": agg}, "rows": rows}
    out = Path(args.outdir); out.mkdir(parents=True, exist_ok=True)
    (out / "expanded_zeroshot_rerank.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"n": len(rows), "skipped": skipped, "metrics": agg}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
