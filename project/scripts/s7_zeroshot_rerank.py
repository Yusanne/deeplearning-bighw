#!/usr/bin/env python
"""S7: zero-shot reranker scoring on eval candidates (public Cross-Encoder, no training).
Scores RRF top-20 candidates per eval question with two answer slots (oracle-gold / none) and
reports Hit@1/Hit@5/MRR for BM25 / TF-IDF / RRF / ZeroShot(oracle) / ZeroShot(no-answer).

This historical script reports the TF-IDF proxy. See S46 for actual Qwen3 embeddings.

Env: RERANK_MODEL (default cross-encoder/ms-marco-MiniLM-L6-v2), HF_ENDPOINT for mirrors.
Usage: python -I s7_zeroshot_rerank.py <eval_main80.json> <pages_dir> <outdir>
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
from reranker_core import MAX_CHARS, gold_indices, hit_metrics

TOPK = 20

def eval_qid(ev, split, row):
    """Use the same stable question IDs as the formal evaluator (S17)."""
    if ev.get("strict_evidence") or row.get("question_id"):
        return f"gen_ev::qasper::{split}::{row['doc_id']}::{row['question_id']}"
    return f"gen_ev::mm::{split}::{row['doc_id']}::{L.norm(row['question'])[:40]}"


def main(eval_path, pages_dir, outdir, device="npu"):
    runtime_limits.configure_device(device)
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    model_name = os.environ.get("RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L6-v2")
    tok = AutoTokenizer.from_pretrained(model_name)
    net = AutoModelForSequenceClassification.from_pretrained(model_name)
    net.to(device).eval()

    @torch.no_grad()
    def score(pairs):
        out = []
        B = 16
        for i in range(0, len(pairs), B):
            batch = tok(pairs[i:i + B], padding=True, truncation=True, max_length=512,
                        return_tensors="pt").to(device)
            logits = net(**batch).logits.squeeze(-1)
            out.extend(torch.sigmoid(logits).cpu().tolist())
        return out

    ev = json.load(open(eval_path, encoding="utf-8"))
    rows, agg = [], {}
    for split in ("dev", "test"):
        qs = ev.get(split) or ev["questions"]
        m = {"bm25": [], "tfidf": [], "rrf": [], "zs_oracle": [], "zs_none": []}
        skipped = 0
        for r in qs:
            pages = L.load_pages(pages_dir, r["doc_id"])
            # The frozen MMLongBench-Doc split contains a small number of
            # scanned/missing page files. Keep the denominator aligned with
            # the formal reranker and dense evaluations by skipping them.
            if not pages or not L.corpus_pages(pages):
                skipped += 1
                continue
            corpus = L.corpus_pages(pages)
            gold, src = gold_indices(pages, r, ev.get("strict_evidence"))
            bm, tf, rrf = L.retrieve(pages, r["question"])
            cand = rrf[:TOPK]
            q_oracle = f"Question: {r['question']}\nAnswer: {r['answer']}"
            q_none = f"Question: {r['question']}\nAnswer: [NO_ANSWER]"
            s_or = score([(q_oracle, pages[p][:MAX_CHARS]) for p in cand])
            s_no = score([(q_none, pages[p][:MAX_CHARS]) for p in cand])
            zs_or = [cand[i] for i in sorted(range(len(cand)), key=lambda j: -s_or[j])]
            zs_no = [cand[i] for i in sorted(range(len(cand)), key=lambda j: -s_no[j])]
            for name, order in (("bm25", bm), ("tfidf", tf), ("rrf", rrf),
                                ("zs_oracle", zs_or), ("zs_none", zs_no)):
                m[name].append(hit_metrics(order, gold))
            rows.append({"split": split,
                         "qid": eval_qid(ev, split, r),
                         "gold": gold, "gold_src": src,
                         "metrics": {name: hit_metrics(order, gold) for name, order in
                                     (("bm25", bm), ("tfidf", tf), ("rrf", rrf),
                                      ("zs_oracle", zs_or), ("zs_none", zs_no))},
                         "zs_oracle_top5": zs_or[:5], "zs_none_top5": zs_no[:5]})
        agg[split] = {name: {"hit1": round(sum(x[0] for x in v) / len(v), 3),
                             "hit5": round(sum(x[1] for x in v) / len(v), 3),
                             "mrr": round(sum(x[2] for x in v) / len(v), 3),
                             "n": len(v)}
                      for name, v in m.items()}
        agg[split]["_meta"] = {"skipped_missing_pages": skipped}
        if "questions" in ev and "dev" not in ev:
            break
    os.makedirs(outdir, exist_ok=True)
    json.dump({"model": model_name, "device": device, "note": "TF-IDF proxy only. See S46 for embeddings.",
               "metrics": agg, "rows": rows},
              open(os.path.join(outdir, "zeroshot_rerank.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({"model": model_name, "metrics": agg}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("eval_path")
    parser.add_argument("pages_dir")
    parser.add_argument("outdir")
    parser.add_argument("--device", default="npu")
    main(**vars(parser.parse_args()))
