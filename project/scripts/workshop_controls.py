#!/usr/bin/env python3
"""Run two retrieval controls holding the question and paper fixed.

1. Change only first-stage RRF inputs, with a fixed reranking budget.
2. Change the aggregation rule for the identical candidate blocks of a paper.
"""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L
from reranker_core import MAX_CHARS, hit_metrics, query
from workshop_common import (CFG, MM, QASPER, RESULTS, check_ids, content_id, index, load,
                             question_id, save, sha256, write_text)
from workshop_rank import HISTORICAL, descending, runtime, score_many
from workshop_retrieval import ROOT, read_pages
from workshop_stats import Clusters, fmt

SPEC = Path("configs/candidate_controls_v1.json")
OUT = RESULTS / "controls"


def blocks(order, corpus, size):
    """Disjoint blocks of original paragraph indices. Membership uses all indexed paragraphs."""
    parts = {p//size: [] for p in order}
    for p in corpus:
        if p//size in parts:
            parts[p//size].append(p)
    if not all(parts.values()):
        raise ValueError("Empty candidate block")
    return parts


def build(ds, source=ROOT):
    spec = load(SPEC)
    size = spec["granularity"]["block_size"]
    questions = {question_id(r): r for r in load(QASPER if ds == "qasper" else MM)["test"]}
    pool = load(source / f"{ds}_pool.json")
    ranks = index(load(source / f"{ds}_dense.json")["rows"])
    rows, pairs = [], []
    for r in pool["rows"]:
        if r["ocr"]:
            continue
        key = r["qid"]
        q = query(questions[key]["question"])
        text, _ = read_pages(ds, r["doc"])
        if content_id(text) != pool["text_sha256"][r["doc"]]:
            raise ValueError("Candidate texts changed")
        s, h = r["rrf"], ranks[key]["qwen_hybrid"]
        corpus = L.corpus_pages(text)
        if len(h) != len(s) or set(h) - set(corpus):
            raise ValueError("Candidate budgets differ")
        parts = blocks(s, corpus, size) if ds == "qasper" else {}
        unit_ids = list(dict.fromkeys(s + h + [p for members in parts.values() for p in members]))
        offsets = {p: len(pairs)+j for j, p in enumerate(unit_ids)}
        pairs.extend((q, text[p]) for p in unit_ids)
        group_ids = {}
        for block, members in parts.items():
            group_ids[block] = len(pairs)
            pairs.append((q, "\n\n".join(text[p] for p in members)))
        rows.append((key, s, h, parts, offsets, group_ids))
    check_ids(ranks, (row[0] for row in rows))
    return rows, pairs


def predict(ds, threads, models, out, source=ROOT):
    from transformers import AutoTokenizer
    cfg, spec = load(CFG), load(SPEC)
    rows, pairs = build(ds, source)
    tok = AutoTokenizer.from_pretrained(cfg["model"], revision=cfg["revision"])
    truncated = set()
    # Count both the pre-tokenization cap and token cap. Inputs are unchanged by this audit.
    for start in range(0, len(pairs), 512):
        chunk = pairs[start:start+512]
        enc = tok([(q, t[:MAX_CHARS]) for q, t in chunk], truncation=False)
        for j, ids in enumerate(enc["input_ids"]):
            if len(ids) > cfg["train"]["max_length"] or len(chunk[j][1]) > MAX_CHARS:
                truncated.add(start+j)
    methods = {m: None if m == "zero" else HISTORICAL[m] for m in models}
    for name, digest, scores in score_many(pairs, methods, threads):
        results = {}
        for key, s, h, parts, offsets, group_ids in rows:
            entry = {method: descending(order, [scores[offsets[p]] for p in order])
                     for method, order in (("sparse", s), ("hybrid", h))}
            if parts:
                entry["max_member"] = descending(list(parts), [
                    max(scores[offsets[p]] for p in members) for members in parts.values()])
                entry["concatenated"] = descending(list(parts), [scores[i] for i in group_ids.values()])
                entry["members"] = sum(map(len, parts.values()))
                entry["truncated_members"] = sum(offsets[p] in truncated for v in parts.values() for p in v)
                entry["truncated_blocks"] = [g for g, i in group_ids.items() if i in truncated]
            results[key] = entry
        save(out / f"{ds}_{name}.json", {"dataset": ds, "model": name, "weights": digest,
             "runtime": runtime(), "revision": cfg["revision"], "spec_sha256": sha256(SPEC), "pairs": len(pairs),
             "pool_sha256": sha256(source / f"{ds}_pool.json"), "dense_sha256": sha256(source / f"{ds}_dense.json"),
             "rankings": results}, compact=True)
        print(ds, name, len(results), flush=True)


def comparisons(arrays, contrasts, docs):
    ci = Clusters(docs, **load(CFG)["inference"])
    return {"n": len(docs), "papers": len(set(docs)),
            "means": {k: v.mean(axis=0).round(6).tolist() for k, v in arrays.items()},
            "paired": {name: ci.intervals(sum(w*arrays[key] for key, w in weights.items()))
                       for name, weights in contrasts.items()}}


def summarize(ds, source=ROOT, predictions=OUT):
    cfg = load(SPEC)
    pool_path, dense_path = source / f"{ds}_pool.json", source / f"{ds}_dense.json"
    pool = index(r for r in load(pool_path)["rows"] if not r["ocr"])
    dense = index(load(dense_path)["rows"])
    check_ids(pool, dense)
    if any((r["doc"], sorted(r["gold"])) != (pool[k]["doc"], sorted(pool[k]["gold"]))
           or len(set(r["qwen_hybrid"])) != len(pool[k]["rrf"]) for k, r in dense.items()):
        raise ValueError("Inconsistent document, reference or candidate budget for dense ranking")
    ids = list(pool)
    docs = [pool[k]["doc"] for k in ids]
    candidates = {k: {"sparse": pool[k]["rrf"], "hybrid": dense[k]["qwen_hybrid"]} for k in ids}
    arrays, ratios, block_scores = {}, {}, {}
    size = cfg["granularity"]["block_size"]

    def metrics(rankings):
        if len(rankings) != len(ids):
            raise ValueError("Missing candidates")
        return np.array([hit_metrics(v, pool[k]["gold"]) for k, v in zip(ids, rankings)])

    def block_metrics(rankings):
        if len(rankings) != len(ids):
            raise ValueError("Missing blocks")
        return np.array([hit_metrics(v, {p//size for p in pool[k]["gold"]}) for k, v in zip(ids, rankings)])

    original = [list(dict.fromkeys(p//size for p in pool[k]["rrf"])) for k in ids]
    if ds == "qasper":
        block_scores["first_occurrence"] = block_metrics(original)
    for strategy in ("sparse", "hybrid"):
        arrays[strategy] = metrics([candidates[k][strategy] for k in ids])
    for model in cfg["candidate_pool"]["models"]:
        output = load(predictions / f"{ds}_{model}.json")
        if (output["spec_sha256"] != sha256(SPEC) or output["model"] != model
                or output["pool_sha256"] != sha256(pool_path) or output["dense_sha256"] != sha256(dense_path)
                or output["weights"] != load(source / f"{ds}_{model}.json")["checkpoint_sha256"]):
            raise ValueError(f"Control inputs changed for {model}")
        r = output["rankings"]
        check_ids(r, ids)
        for strategy in ("sparse", "hybrid"):
            if any(sorted(r[k][strategy]) != sorted(candidates[k][strategy]) for k in ids):
                raise ValueError("Changed sparse or dense candidate pool")
            arrays[f"{model}_{strategy}"] = metrics([r[k][strategy] for k in ids])
        if ds != "qasper":
            continue
        for method in ("max_member", "concatenated"):
            if any(sorted(r[k][method]) != sorted(g) for k, g in zip(ids, original)):
                raise ValueError("Mismatched block candidates")
            block_scores[f"{model}_{method}"] = block_metrics([r[k][method] for k in ids])
        ratios[model] = {
            "members": sum(r[k]["members"] for k in ids),
            "truncated_members": sum(r[k]["truncated_members"] for k in ids),
            "blocks": sum(len(g) for g in original),
            "truncated_blocks": sum(len(r[k]["truncated_blocks"]) for k in ids),
            "queries_with_truncated_blocks": sum(bool(r[k]["truncated_blocks"]) for k in ids)}
    diffs = {"hybrid - sparse": {"hybrid": 1, "sparse": -1},
             "mixed_hybrid - zero_hybrid": {"mixed_hybrid": 1, "zero_hybrid": -1}}
    for model in cfg["candidate_pool"]["models"]:
        diffs[model + " hybrid - sparse"] = {model + "_hybrid": 1, model + "_sparse": -1}
    result = {"dataset": ds, "metrics": ["hit1", "hit5", "mrr20"],
              "pool": comparisons(arrays, diffs, docs), "candidate_hit20": {}}
    hits = {name: (arrays[name][:, 2] > 0).astype(int) for name in ("sparse", "hybrid")}
    delta = hits["hybrid"] - hits["sparse"]
    result["candidate_hit20"] = {
        "sparse": int(hits["sparse"].sum()), "hybrid": int(hits["hybrid"].sum()),
        "gained": int((delta > 0).sum()), "lost": int((delta < 0).sum()),
        "delta": Clusters(docs, **load(CFG)["inference"]).intervals(delta)[0]}
    if ds == "qasper":
        diffs = {"mixed - zero (max)": {"mixed_max_member": 1, "zero_max_member": -1},
                 "mixed - zero (concat)": {"mixed_concatenated": 1, "zero_concatenated": -1},
                 "interaction": {"mixed_concatenated": 1, "zero_concatenated": -1,
                                 "mixed_max_member": -1, "zero_max_member": 1}}
        for model in cfg["granularity"]["models"]:
            diffs[model + " max - concat"] = {model + "_max_member": 1, model + "_concatenated": -1}
        result["blocks"] = comparisons(block_scores, diffs, docs)
        result["truncation"] = ratios
    return result


def render(result):
    c = result["candidate_hit20"]
    lines = ["# 固定文档和问题的检索对照", "",
             f"共 {result['pool']['n']} 题。BM25 与 TF-IDF 融合时前 20 个候选命中 {c['sparse']} 题，"
             f"把 TF-IDF 换为 Qwen3 嵌入后命中 {c['hybrid']} 题。新命中 {c['gained']} 题，失去 {c['lost']} 题。"
             f"候选命中率差值为 {fmt(c['delta'])}。"]
    for k, heading in (("pool", "每题固定 20 个候选的重排预算"), ("blocks", "每三个连续段落分为一组")):
        if k not in result:
            continue
        lines.extend(["", "## " + heading, "", "| 排序 | Hit@1 | Hit@5 | MRR@20 |",
                      "|---|---:|---:|---:|"])
        for name, mean in result[k]["means"].items():
            lines.append(f"| {name} | " + " | ".join(f"{v:.4f}" for v in mean) + " |")
        lines += ["", "| 配对差值 | Δ Hit@1 | Δ Hit@5 | Δ MRR@20 |", "|---|---:|---:|---:|"]
        for name, delta in result[k]["paired"].items():
            lines.append(f"| {name} | " + " | ".join(map(fmt, delta)) + " |")
    if "blocks" in result:
        t = result["truncation"]["mixed"]
        lines += ["", f"分组只使用稀疏候选触及的组。最大值聚合需单独打分 {t['members']} 段，"
                  f"其中 {t['truncated_members']} 段被截断。整组拼接需打分 {t['blocks']} 组，其中 "
                  f"{t['truncated_blocks']} 组被截断。命中组只要求组内包含金标段，不能视作精确定位原段。",
                  "交互项是拼接时原混合模型相对零样本的提升减去最大值聚合时的对应提升。"
                  "拼接和最大值聚合固定了候选组，二者的计算量和截断程度仍有差异。"]
    lines += ["", "以上为探索性分析。所有区间均为同题配对、按文档重采样的 95% 区间。"]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("predict", "summarize"))
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--models", nargs="+", choices=("zero", "mixed"), default=["zero", "mixed"])
    ap.add_argument("--dataset", nargs="+", choices=("mm", "qasper"), default=["mm", "qasper"])
    ap.add_argument("--out", type=Path)
    ap.add_argument("--stable", action="store_true", help="Use the explicit tie-breaking sensitivity pools")
    args = ap.parse_args()
    source = RESULTS / "portability/stable" if args.stable else ROOT
    predictions = source / "controls" if args.stable else OUT
    dest = args.out or predictions
    for ds in args.dataset:
        if args.stage == "predict":
            predict(ds, args.threads, args.models, dest, source)
        else:
            result = summarize(ds, source, predictions)
            save(dest / f"{ds}_summary.json", result)
            write_text(dest / f"{ds}_summary.md", render(result))


if __name__ == "__main__":
    main()
