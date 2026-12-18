#!/usr/bin/env python
"""Unrun Qwen3-Embedding-8B dense retrieval prototype (not part of the results).

Mirrors s18 exactly (standalone dense ranking over the full corpus, same gold
logic, same skip rules, same text cap) so the row is comparable with the
Dense MiniLM / Dense BGE-M3 baselines.  Embeddings are cached on disk per
document so an interrupted run resumes without re-billing.

Env: IAH_BASE_URL (default https://llm.ruciah.com/v1), IAH_API_KEY.

Status: the API attempt on 2026-12-18 returned HTTP 502; no benchmark result was produced.
This script is retained as an optional prototype and is not required by the pipeline.

Usage:
  python -I s46_embed_qwen3.py data_splits/eval_main80.json data/pages \
      results/raw/qwen3_embed_mm_eval
"""
import argparse
import base64
import json
import os
import pickle
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_cf as L

import httpx

TOPK = 20
MAX_CHARS = 3500
CA = os.path.expanduser("~/.config/iah/ca-bundle.crt")
BATCH = 8


def hit_metrics(order, gold):
    h1 = int(any(p in gold for p in order[:1]))
    h5 = int(any(p in gold for p in order[:5]))
    mrr = next((1.0 / i for i, p in enumerate(order, 1) if p in gold), 0.0)
    return h1, h5, mrr


def embed(client, base, model, texts, cache, ckey):
    """Return list of vectors for `texts`; cached per (doc, text-index)."""
    todo = [i for i, t in enumerate(texts) if cache.get(f"{ckey}:{i}") is None]
    for start in range(0, len(todo), BATCH):
        idx = todo[start:start + BATCH]
        payload = [texts[i] or " " for i in idx]
        for attempt in range(4):
            try:
                r = client.post(f"{base}/embeddings",
                                json={"model": model, "input": payload},
                                timeout=120)
                r.raise_for_status()
                data = r.json()["data"]
                # some gateways return sorted-by-index; map explicitly
                for item in data:
                    i = idx[item["index"]]
                    cache[f"{ckey}:{i}"] = item["embedding"]
                break
            except Exception as exc:
                if attempt == 3:
                    raise
                print(f"embed retry {attempt+1}: {exc}", flush=True)
                time.sleep(3 * (attempt + 1))
    return [cache[f"{ckey}:{i}"] for i in range(len(texts))]


def cosine_top(pages_corpus, vecs, qvec):
    import math
    qn = math.sqrt(sum(x * x for x in qvec)) or 1.0
    scored = []
    for p, v in zip(pages_corpus, vecs):
        vn = math.sqrt(sum(x * x for x in v)) or 1.0
        scored.append((sum(a * b for a, b in zip(v, qvec)) / (vn * qn), p))
    scored.sort(key=lambda t: -t[0])
    return [p for _, p in scored]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eval_path")
    ap.add_argument("pages_dir")
    ap.add_argument("outdir")
    ap.add_argument("--model", default="Qwen3-Embedding-8B")
    ap.add_argument("--splits", default="dev,test")
    args = ap.parse_args()

    base = os.environ.get("IAH_BASE_URL", "https://llm.ruciah.com/v1")
    key = os.environ.get("IAH_API_KEY")
    if not key:
        sys.exit("IAH_API_KEY not set")
    client = httpx.Client(headers={"Authorization": f"Bearer {key}",
                                   "Content-Type": "application/json"},
                          verify=CA if os.path.exists(CA) else True)

    os.makedirs(args.outdir, exist_ok=True)
    cache_path = os.path.join(args.outdir, "embed_cache.pkl")
    cache = pickle.load(open(cache_path, "rb")) if os.path.exists(cache_path) else {}

    ev = json.load(open(args.eval_path, encoding="utf-8"))
    rows, agg = [], {}
    for split in [s for s in args.splits.split(",") if s]:
        questions = ev.get(split) or ev.get("questions") or []
        bucket = {"bm25": [], "tfidf_proxy": [], "rrf_tfidf": [],
                  "dense": [], "rrf_dense": []}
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
            corpus = L.corpus_pages(pages)
            ckey = f"{args.pages_dir}:{r['doc_id']}"
            texts = [pages[p][:MAX_CHARS] for p in corpus]
            vecs = embed(client, base, args.model, texts, cache, ckey)
            with open(cache_path, "wb") as f:
                pickle.dump(cache, f)
            qvec = embed(client, base, args.model,
                         [r["question"]], cache, f"{ckey}:q:{idx}")[0]
            dense = cosine_top(corpus, vecs, qvec)
            bm, tf, rrf_tfidf = L.retrieve(pages, r["question"])
            rrf_dense = L.rrf_fuse([bm, dense])
            orders = {"bm25": bm, "tfidf_proxy": tf, "rrf_tfidf": rrf_tfidf,
                      "dense": dense, "rrf_dense": rrf_dense}
            metrics = {name: hit_metrics(order, gold) for name, order in orders.items()}
            for name in bucket:
                bucket[name].append(metrics[name])
            rows_split.append({"split": split,
                               "dataset": "qasper" if "qasper" in os.path.basename(args.eval_path) else "mmlongbench_doc",
                               "qid": f"{r['doc_id']}|{r['question'][:40]}",
                               "gold": gold, "gold_src": gold_src, "metrics": metrics,
                               "dense_top5": dense[:5], "rrf_dense_top5": rrf_dense[:5]})
            if idx % 10 == 0:
                print(f"{split}: {idx}/{len(questions)}", flush=True)
        agg[split] = {name: {"hit1": round(sum(x[0] for x in v) / max(len(v), 1), 3),
                             "hit5": round(sum(x[1] for x in v) / max(len(v), 1), 3),
                             "mrr": round(sum(x[2] for x in v) / max(len(v), 1), 3),
                             "n": len(v)}
                      for name, v in bucket.items()}
        rows.extend(rows_split)
        print(split, json.dumps(agg[split], ensure_ascii=False), flush=True)

    result = {"model": args.model, "eval_path": args.eval_path,
              "pages_dir": args.pages_dir, "metrics": agg, "rows": rows,
              "note": "dense = standalone Qwen3-Embedding cosine ranking over full corpus; mirrors s18"}
    with open(os.path.join(args.outdir, "dense_rerank.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("written", os.path.join(args.outdir, "dense_rerank.json"))


if __name__ == "__main__":
    main()
