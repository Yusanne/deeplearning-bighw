#!/usr/bin/env python
"""S47: Qwen3-Reranker-8B zero-shot reranking via the IAH gateway /v1/rerank.

Mirrors s29 exactly: RRF Top-20 candidate pool, none answer slot
("Question: ...\\nAnswer: [NO_ANSWER]"), page text capped at 3500 chars,
strict evidence-page gold, same skip rules.  Output JSON is compatible with
s19 (per-method CI) and s30 (paired CI).

Env: IAH_BASE_URL (default https://llm.ruciah.com/v1), IAH_API_KEY.

Usage:
  python -I s47_rerank_qwen3.py data_splits/eval_main80.json data/pages \
      results/raw/qwen3_reranker_mm --splits dev,test
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_cf as L

import httpx

TOPK = 20
MAX_CHARS = 3500
CA = os.path.expanduser("~/.config/iah/ca-bundle.crt")


def metrics(order, gold):
    return (int(any(p in gold for p in order[:1])),
            int(any(p in gold for p in order[:5])),
            next((1.0 / i for i, p in enumerate(order, 1) if p in gold), 0.0))


def rerank(client, base, model, query, docs):
    for attempt in range(4):
        try:
            r = client.post(f"{base}/rerank",
                            json={"model": model, "query": query, "documents": docs},
                            timeout=180)
            r.raise_for_status()
            data = r.json()["results"]
            # results[].index maps back to the input document order
            return [item["index"] for item in data]
        except Exception as exc:
            if attempt == 3:
                raise
            print(f"rerank retry {attempt+1}: {exc}", flush=True)
            time.sleep(3 * (attempt + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eval_path")
    ap.add_argument("pages_dir")
    ap.add_argument("outdir")
    ap.add_argument("--model", default="Qwen3-Reranker-8B")
    ap.add_argument("--splits", default="dev,test")
    args = ap.parse_args()

    base = os.environ.get("IAH_BASE_URL", "https://llm.ruciah.com/v1")
    key = os.environ.get("IAH_API_KEY")
    if not key:
        sys.exit("IAH_API_KEY not set")
    client = httpx.Client(headers={"Authorization": f"Bearer {key}",
                                   "Content-Type": "application/json"},
                          verify=CA if os.path.exists(CA) else True)

    ev = json.load(open(args.eval_path, encoding="utf-8"))
    rows, agg = [], {}
    for split in [s for s in args.splits.split(",") if s]:
        questions = ev.get(split) or ev.get("questions") or []
        bucket = {"bm25": [], "tfidf_proxy": [], "rrf": [], "zs_none": []}
        rows_split = []
        for idx, r in enumerate(questions, 1):
            pages = L.load_pages(args.pages_dir, r["doc_id"])
            if not pages or not L.corpus_pages(pages):
                continue
            if ev.get("strict_evidence"):
                gold = [int(p) for p in r["evidence_pages"] if int(p) in pages]
                gold_src = "strict-field"
            else:
                gold, gold_src = L.gold_pages_by_answer(
                    pages, r["answer"], r.get("evidence_pages", []))
            bm, tf, rrf = L.retrieve(pages, r["question"])
            cand = rrf[:TOPK]
            q = f"Question: {r['question']}\nAnswer: [NO_ANSWER]"
            order_idx = rerank(client, base, args.model, q,
                               [pages[p][:MAX_CHARS] for p in cand])
            zs = [cand[i] for i in order_idx]
            orders = {"bm25": bm, "tfidf_proxy": tf, "rrf": rrf, "zs_none": zs}
            row_metrics = {name: metrics(order_, gold) for name, order_ in orders.items()}
            for name in bucket:
                bucket[name].append(row_metrics[name])
            rows.append({"split": split,
                         "dataset": "qasper" if "qasper" in os.path.basename(args.eval_path) else "mmlongbench_doc",
                         "qid": f"gen_ev::{'qasper' if 'qasper' in os.path.basename(args.eval_path) else 'mm'}::{split}::{r['doc_id']}::{r.get('question_id') or L.norm(r['question'])[:40]}",
                         "gold": gold, "gold_src": gold_src, "metrics": row_metrics,
                         "zs_none_top5": zs[:5]})
            if idx % 25 == 0:
                print(f"{split}: {idx}/{len(questions)}", flush=True)
        agg[split] = {name: {"hit1": round(sum(v[0] for v in vals) / max(len(vals), 1), 4),
                             "hit5": round(sum(v[1] for v in vals) / max(len(vals), 1), 4),
                             "mrr": round(sum(v[2] for v in vals) / max(len(vals), 1), 4),
                             "n": len(vals)}
                      for name, vals in bucket.items()}
        rows.extend(rows_split)
        print(split, json.dumps(agg[split], ensure_ascii=False), flush=True)

    result = {"model": args.model, "eval_path": args.eval_path,
              "pages_dir": args.pages_dir, "answer_slot": "none",
              "metrics": {s: {k: v for k, v in d.items() if not k.startswith("_")}
                          for s, d in agg.items()},
              "rows": rows,
              "note": "Qwen3-Reranker-8B zero-shot via IAH gateway /v1/rerank; mirrors s29 candidate/gold protocol"}
    out = args.outdir
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "expanded_zeroshot_rerank.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("written", os.path.join(out, "expanded_zeroshot_rerank.json"))


if __name__ == "__main__":
    main()
