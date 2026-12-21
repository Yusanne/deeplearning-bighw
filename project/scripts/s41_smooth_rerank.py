#!/usr/bin/env python
"""S41: evidence-adjacency smoothed reranking (marginal method variant).

Pre-registered protocol (frozen before the test split is scored):
  score'(p) = max(score(p), gamma * max(score(p-1), score(p+1)))
  * neighbors are restricted to the RRF Top-20 candidate set; single pass,
    no iterative propagation, no model changes.
  * gamma is chosen on the dev split from the frozen grid by dev Hit@1
    (tie-break: MRR); the test split is reported at the chosen gamma, and
    the remaining gammas are kept as a sensitivity block.
  * none answer slot; candidate set, gold (strict evidence pages), pairing
    and skip rules follow s7/s29 exactly.

Usage:
  python -I s41_smooth_rerank.py <eval.json> <pages_dir> <model_dir> <out.json> \
      [--splits dev,test]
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

TOPK = 20
MAX_CHARS = 3500
GRID = (0.2, 0.3, 0.4, 0.5, 0.6)


def hit_metrics(order, gold):
    h1 = int(any(p in gold for p in order[:1]))
    h5 = int(any(p in gold for p in order[:5]))
    mrr = next((1.0 / i for i, p in enumerate(order, 1) if p in gold), 0.0)
    return (h1, h5, mrr)


def smooth_order(cand, scores, gamma):
    """score'(p) = max(score(p), gamma * max(score of candidate neighbors))."""
    sc = dict(zip(cand, scores))
    smoothed = []
    for p in cand:
        neigh = max((sc.get(q, 0.0) for q in (p - 1, p + 1) if q in sc), default=0.0)
        smoothed.append(max(sc[p], gamma * neigh))
    return [cand[i] for i in sorted(range(len(cand)), key=lambda j: -smoothed[j])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eval_path")
    ap.add_argument("pages_dir")
    ap.add_argument("model_dir")
    ap.add_argument("out_path")
    ap.add_argument("--device", default="npu")
    ap.add_argument("--base-model", default="cross-encoder/ms-marco-MiniLM-L6-v2",
                    help="tokenizer/config source when model_dir only holds epoch*.pt")
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--splits", default="dev,test")
    ap.add_argument("--gamma", type=float, default=None,
                    help="force a pre-selected gamma (test-only transfer runs)")
    args = ap.parse_args()
    runtime_limits.configure_device(args.device)

    import glob
    import re
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.base_model)
    net = AutoModelForSequenceClassification.from_pretrained(args.base_model)
    resolved = args.model_dir
    if os.path.exists(os.path.join(args.model_dir, "config.json")):
        net = AutoModelForSequenceClassification.from_pretrained(args.model_dir)
    else:
        cands = glob.glob(os.path.join(args.model_dir, "epoch*.pt"))
        if not cands:
            raise FileNotFoundError(f"no epoch*.pt or config.json in {args.model_dir}")
        pt = max(cands, key=lambda p: int(re.search(r"epoch(\d+)", p).group(1)))
        state = torch.load(pt, map_location="cpu", weights_only=True)
        if isinstance(state, dict) and "state_dict" in state:
            state = state["state_dict"]
        net.load_state_dict(state)
        resolved = pt
    net.to(args.device).eval()

    @torch.no_grad()
    def score(pairs):
        out = []
        for i in range(0, len(pairs), args.batch_size):
            batch = tok(pairs[i:i + args.batch_size], padding=True, truncation=True,
                        max_length=512, return_tensors="pt").to(args.device)
            out.extend(torch.sigmoid(net(**batch).logits.squeeze(-1)).cpu().tolist())
        return out

    ev = json.load(open(args.eval_path, encoding="utf-8"))
    data = {"protocol": {"rule": "max(score(p), gamma*max(score(p-1),score(p+1))), score=sigmoid(logit) per s7 convention",
                         "neighbors": "candidate-set only, single pass",
                         "gamma_grid": list(GRID),
                         "selection": "dev Hit@1, tie-break MRR",
                         "note": "v1 used raw logits; negative logits inverted the gamma discount (gamma-insensitivity exposed it); v2 scales scores to [0,1] with sigmoid before smoothing. Both runs archived.",
                         "model": resolved, "device": args.device},
            "eval_path": args.eval_path, "splits": {}}
    rows_all = {}
    for split in [s for s in args.splits.split(",") if s]:
        qs = ev.get(split) or ev.get("questions") or []
        rows = []
        for r in qs:
            pages = L.load_pages(args.pages_dir, r["doc_id"])
            if not pages or not L.corpus_pages(pages):
                continue
            # Gold口径与 s7 逐字一致：strict_evidence 标志存在时用官方页直取，
            # 否则走 lib_cf.gold_pages_by_answer（内部由 GOLD_BASE_MODE 控制口径，
            # 默认 strict1）。空金标题不跳过——与正式评测保持同分母。
            if ev.get("strict_evidence"):
                gold = [int(p) for p in r["evidence_pages"] if int(p) in pages]
                src = "strict-field"
            else:
                gold, src = L.gold_pages_by_answer(pages, r["answer"], r.get("evidence_pages", []))
            _, _, rrf = L.retrieve(pages, r["question"])
            cand = rrf[:TOPK]
            q = f"Question: {r['question']}\nAnswer: [NO_ANSWER]"
            scores = score([(q, pages[p][:MAX_CHARS]) for p in cand])
            base = [cand[i] for i in sorted(range(len(cand)), key=lambda j: -scores[j])]
            per_gamma = {g: hit_metrics(smooth_order(cand, scores, g), gold)
                         for g in GRID}
            if len(rows) % 100 == 0:
                print(f"{split}: {len(rows)} rows", flush=True)
            rows.append({"split": split,
                         "qid": f"gen_ev::{'qasper' if 'qasper' in os.path.basename(args.eval_path) else 'mm'}::{split}::{r['doc_id']}::{r.get('question_id') or L.norm(r['question'])[:40]}",
                         "gold": gold, "n_gold": len(gold), "gold_src": src,
                         "metrics": {"base": hit_metrics(base, gold),
                                     **{f"smooth_{g}": m for g, m in per_gamma.items()}},
                         "base_top5": base[:5]})
        data["splits"][split] = {"n": len(rows)}
        rows_all[split] = rows
        print(f"{split}: n={len(rows)}", flush=True)

    def agg(rows, key):
        v = [r["metrics"][key] for r in rows]
        return {"hit1": round(sum(x[0] for x in v) / max(len(v), 1), 4),
                "hit5": round(sum(x[1] for x in v) / max(len(v), 1), 4),
                "mrr": round(sum(x[2] for x in v) / max(len(v), 1), 4)}

    # gamma selection on dev (or forced by --gamma for test-only transfer runs)
    dev_rows = rows_all.get("dev") or []
    if args.gamma is not None:
        gamma_best, gamma_source = args.gamma, "forced"
    else:
        gamma_best, best = None, (-1.0, -1.0)
        for g in GRID:
            a = agg(dev_rows, f"smooth_{g}") if dev_rows else {"hit1": 0, "mrr": 0}
            cand_key = (a["hit1"], a["mrr"])
            if cand_key > best:
                best, gamma_best = cand_key, g
        gamma_source = "dev"
    data["gamma_dev_best"] = gamma_best
    data["gamma_source"] = gamma_source
    chosen = f"smooth_{gamma_best}"

    for split, rows in rows_all.items():
        block = {"n": len(rows),
                 "base": agg(rows, "base"),
                 "smooth_dev_gamma": agg(rows, chosen),
                 "sensitivity": {g: agg(rows, f"smooth_{g}") for g in GRID},
                 "strata": {}}
        for tag, flt in (("single", lambda r: r["n_gold"] == 1),
                         ("multi", lambda r: r["n_gold"] >= 2)):
            sub = [r for r in rows if flt(r)]
            if sub:
                block["strata"][tag] = {"n": len(sub),
                                        "base": agg(sub, "base"),
                                        "smooth_dev_gamma": agg(sub, chosen)}
        data["splits"][split] = block
        data.setdefault("rows", []).extend(rows)

    os.makedirs(os.path.dirname(args.out_path) or ".", exist_ok=True)
    with open(args.out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(json.dumps({"gamma_dev_best": gamma_best,
                      "test": data["splits"].get("test")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
