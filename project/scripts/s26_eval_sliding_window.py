#!/usr/bin/env python3
"""Evaluate a low-cost page-text sliding-window variant on MMLongBench.

The frozen main result remains the ordinary first-3500-character page input.
This auxiliary pass splits each candidate page into overlapping character
windows, scores each window with the same trained reranker, and aggregates a
page score by max pooling.  It targets the observed long-document failure mode
without changing the main protocol or adding labels.
"""
import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runtime_limits
if __name__ == "__main__":
    runtime_limits.prepare_host()
import lib_cf as L


def hit_metrics(order, gold):
    return (
        int(any(p in gold for p in order[:1])),
        int(any(p in gold for p in order[:5])),
        next((1.0 / i for i, p in enumerate(order, 1) if p in gold), 0.0),
    )


def qid(split, row):
    return f"gen_ev::mm::{split}::{row['doc_id']}::{L.norm(row['question'])[:40]}"


def chunks(text, width, stride):
    if len(text) <= width:
        return [text]
    out = []
    start = 0
    while start < len(text):
        out.append(text[start:start + width])
        if start + width >= len(text):
            break
        start += stride
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("checkpoint")
    ap.add_argument("base_model")
    ap.add_argument("eval_path")
    ap.add_argument("pages_dir")
    ap.add_argument("baseline_json")
    ap.add_argument("outdir")
    ap.add_argument("--device", default="npu")
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--topk", type=int, default=20)
    ap.add_argument("--window-chars", type=int, default=1200)
    ap.add_argument("--stride-chars", type=int, default=900)
    ap.add_argument("--baseline-method", default="finetuned_gen",
                    help="method key used in baseline_json for paired comparison")
    args = ap.parse_args()
    runtime_limits.configure_device(args.device)

    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    checkpoint = args.checkpoint
    if os.path.isdir(checkpoint) and os.path.exists(os.path.join(checkpoint, "config.json")):
        # Also support a plain local HF directory for the zero-shot control.
        tok = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True)
        net = AutoModelForSequenceClassification.from_pretrained(checkpoint, local_files_only=True)
    else:
        tok = AutoTokenizer.from_pretrained(args.base_model, local_files_only=True)
        net = AutoModelForSequenceClassification.from_pretrained(args.base_model, local_files_only=True)
    if os.path.isdir(checkpoint) and not os.path.exists(os.path.join(checkpoint, "config.json")):
        pts = glob.glob(os.path.join(checkpoint, "epoch*.pt"))
        checkpoint = max(pts, key=lambda p: int(re.search(r"epoch(\d+)", p).group(1)))
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
        if isinstance(state, dict) and "state_dict" in state:
            state = state["state_dict"]
        net.load_state_dict(state)
    net.to(args.device).eval()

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
    base = json.load(open(args.baseline_json, encoding="utf-8"))
    base_rows = {r["qid"]: r for r in base["rows"]}
    rows = []
    skipped = 0
    for split in ("dev", "test"):
        for r in ev.get(split, []):
            pages = L.load_pages(args.pages_dir, r["doc_id"])
            if not pages or not L.corpus_pages(pages):
                skipped += 1
                continue
            gold, gold_src = L.gold_pages_by_answer(
                pages, r["answer"], r.get("evidence_pages", []))
            _, _, rrf = L.retrieve(pages, r["question"])
            cand = rrf[:args.topk]
            generated = base_rows.get(qid(split, r), {}).get("generated_answer", "insufficient information")
            query = f"Question: {r['question']}\nAnswer: {generated}"
            pairs = []
            owners = []
            for page in cand:
                for window in chunks(pages[page], args.window_chars, args.stride_chars):
                    pairs.append((query, window))
                    owners.append(page)
            values = score(pairs)
            page_scores = {page: max(v for owner, v in zip(owners, values) if owner == page)
                           for page in cand}
            order = sorted(cand, key=lambda p: -page_scores[p])
            rows.append({
                "split": split,
                "qid": qid(split, r),
                "doc_id": r["doc_id"],
                "gold": gold,
                "gold_src": gold_src,
                "document_pages": len(pages),
                "metrics": {"baseline_finetuned_gen": base_rows.get(qid(split, r), {}).get("metrics", {}).get(args.baseline_method),
                             "sliding_finetuned_gen": hit_metrics(order, gold)},
                "sliding_top5": order[:5],
                "candidate_pages": cand,
            })
        if "questions" in ev and "dev" not in ev:
            break

    metrics = {}
    for split in ("dev", "test"):
        rs = [r for r in rows if r["split"] == split]
        vals = [r["metrics"]["sliding_finetuned_gen"] for r in rs]
        metrics[split] = {"n": len(vals),
                          "hit1": round(sum(v[0] for v in vals) / max(len(vals), 1), 4),
                          "hit5": round(sum(v[1] for v in vals) / max(len(vals), 1), 4),
                          "mrr": round(sum(v[2] for v in vals) / max(len(vals), 1), 4)}
        for label, pred in [("short_le20", lambda r: r["document_pages"] <= 20),
                            ("medium_21_100", lambda r: 21 <= r["document_pages"] <= 100),
                            ("long_gt100", lambda r: r["document_pages"] > 100)]:
            sub = [r for r in rs if pred(r)]
            sv = [r["metrics"]["sliding_finetuned_gen"] for r in sub]
            metrics[split][label] = {"n": len(sv),
                                     "hit1": round(sum(v[0] for v in sv) / max(len(sv), 1), 4),
                                     "hit5": round(sum(v[1] for v in sv) / max(len(sv), 1), 4)}
    result = {"checkpoint": checkpoint, "eval_path": args.eval_path,
              "window_chars": args.window_chars, "stride_chars": args.stride_chars,
              "aggregation": "max page score across overlapping windows",
              "skipped_missing_pages": skipped, "metrics": metrics, "rows": rows}
    os.makedirs(args.outdir, exist_ok=True)
    with open(os.path.join(args.outdir, "sliding_window_eval.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"metrics": metrics, "skipped_missing_pages": skipped}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
