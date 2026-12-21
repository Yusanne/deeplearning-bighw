#!/usr/bin/env python3
"""Test sensitivity to sparse ranking order with fixed weights and document texts."""
import argparse
from collections import Counter
import math
from pathlib import Path
import sys

import numpy as np
from rank_bm25 import BM25Okapi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L
import s46_embed_qwen3 as dense
import workshop_controls as controls
from reranker_core import hit_metrics
from workshop_common import CFG, RESULTS, WORK, check_ids, index, load, save, sha256, write_text
from workshop_retrieval import ROOT, prepare
from workshop_stats import Clusters, fmt
from workshop_tables import estimate, per_method, pool_and_rankings

SPEC = Path("configs/portability_v1.json")
OUT = RESULTS / "portability"
STABLE = OUT / "stable"


def dense_replay(out, cache, native=True):
    """Re-use exactly the same float32 vectors, without contacting the service."""
    if native and np.__version__ != "1.26.4":
        raise ValueError("Native replay requires NumPy 1.26.4")
    cfg, spec = load(dense.DENSE), load(SPEC)
    if cfg["rrf_k0"] != spec["rrf_constant"] or L.GOLD_BASE_MODE != "strict1":
        raise ValueError("Inconsistent fusion or gold policy")
    with dense.open_cache(cache, True) as db:
        for ds in ("mm", "qasper"):
            if native:
                dest = WORK / "rebuilt_pool"
                dense.run(ds, db, None, dense.DEFAULT_URL, cfg, 24, dest)
                save(out / f"{ds}_numpy126_dense.json", load(dest / f"{ds}_dense.json"), compact=True)
            dense.run(ds, db, None, dense.DEFAULT_URL, cfg, 24, out / "stable",
                      ranker=stable_sparse, decimals=spec["decimals"])


def stable_sparse(pages, question):
    corpus = L.corpus_pages(pages)
    if not corpus:
        return [], [], []
    spec = load(SPEC)
    docs = [L.toks(pages[i]) for i in corpus]
    q = L.toks(question)
    bm_scores = BM25Okapi(docs).get_scores(q)
    df = Counter(w for doc in docs for w in set(doc))
    idf = {w: 1.0 + math.log((len(corpus)+1)/(n+1)) for w, n in df.items()}

    def vector(words):
        counts = Counter(words)
        v = {w: counts[w]*idf[w] for w in sorted(counts) if w in idf}
        length = math.sqrt(math.fsum(t*t for t in v.values())) or 1.0
        return {w: t/length for w, t in v.items()}

    query = vector(q)
    # L1 term-frequency normalization cancels under the subsequent cosine normalization.
    sims = [math.fsum(query.get(w, 0.0)*v for w, v in vector(d).items()) for d in docs]

    def order(scores):
        if len(scores) != len(corpus) or not np.isfinite(scores).all():
            raise ValueError("Invalid sparse scores")
        return [p for s, p in sorted(zip(scores, corpus),
                 key=lambda pair: (-round(float(pair[0]), spec["decimals"]), pair[1]))]
    a, b = order(bm_scores), order(sims)
    return a, b, L.rrf_fuse([a, b], spec["rrf_constant"])


def compare(pool, rebuilt):
    if {k: v for k, v in pool.items() if k != "rows"} != {k: v for k, v in rebuilt.items() if k != "rows"}:
        raise ValueError("Input split or document text changed across runs")
    a, b = index(pool["rows"]), index(rebuilt["rows"])
    check_ids(a, b)
    changes = []
    for k, row in a.items():
        other = b[k]
        if any(row[x] != other[x] for x in row if x not in ("bm25", "rrf")):
            raise ValueError("Candidate metadata changed")
        if any(len(set(other[x])) != len(row[x]) or len(other[x]) != len(row[x]) for x in ("bm25", "rrf")):
            raise ValueError("Invalid candidate budget or repeated unit")
        old_hit = bool(set(row["rrf"]) & set(row["gold"]))
        new_hit = bool(set(other["rrf"]) & set(row["gold"]))
        changes.append([row["bm25"] != other["bm25"], row["rrf"] != other["rrf"],
                        set(row["rrf"]) != set(other["rrf"]), int(new_hit)-int(old_hit),
                        *np.subtract(hit_metrics(other["rrf"], row["gold"]),
                                     hit_metrics(row["rrf"], row["gold"]))])
    delta = np.asarray(changes)
    ci = Clusters([r["doc"] for r in a.values()], **load(CFG)["inference"])
    return {"n": len(a), "bm25_order": int(delta[:, 0].sum()), "rrf_order": int(delta[:, 1].sum()),
            "rrf_membership": int(delta[:, 2].sum()), "gained_hit20": int((delta[:, 3] > 0).sum()),
            "lost_hit20": int((delta[:, 3] < 0).sum()), "rrf_change": ci.intervals(delta[:, 4:])}


def compare_dense(first, rebuilt):
    meta = lambda source: {k: v for k, v in source.items() if k not in ("rows", "numeric_policy")}
    if meta(first) != meta(rebuilt) or first["spec_sha256"] != sha256(dense.DENSE):
        raise ValueError("Dense input text, query, split or embedding deployment changed")
    before, after = [index(s["rows"]) for s in (first, rebuilt)]
    check_ids(before, after)
    result = {"n": len(before)}
    for k in before:
        if any(before[k][field] != after[k][field] for field in ("doc", "gold")):
            raise ValueError("Changed document or gold evidence")
    for field in ("qwen_dense", "qwen_hybrid"):
        pairs = [(before[k][field], after[k][field]) for k in before]
        if any(len(a) != len(set(a)) or len(a) != len(b) or len(b) != len(set(b)) for a, b in pairs):
            raise ValueError("Dense replay changed the candidate budget or duplicated a unit")
        result[field] = {"order": sum(a != b for a, b in pairs),
                         "membership": sum(set(a) != set(b) for a, b in pairs)}
    return result


def dense_sensitivity(report, lines):
    report["dense"] = {}
    lines += ["", "## 缓存向量与候选融合", "",
              "使用同一批缓存向量复算，原生页级题不含 OCR。集合变化计入顺序变化。"
              "混合检索保留 BM25，另一条检索从 TF-IDF 换成 Qwen3 嵌入。", "",
              "| 任务 | 环境 | 题数 | 纯向量顺序变化 | 纯向量集合变化 | 融合顺序变化 | 融合集合变化 |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for ds in ("mm", "qasper"):
        item = report["dense"][ds] = {"differences": {}, "controls": {}}
        first = load(ROOT / f"{ds}_dense.json")
        for label, path in (("numpy126", OUT / f"{ds}_numpy126_dense.json"),
                            ("stable", STABLE / f"{ds}_dense.json")):
            after = load(path)
            if label == "stable" and after.get("numeric_policy") != {
                    "precision": "float64", "decimals": load(SPEC)["decimals"], "tie": "ascending_unit"}:
                raise ValueError("Stable dense score policy changed")
            diff = item["differences"][label] = compare_dense(first, after)
            a, b = diff["qwen_dense"], diff["qwen_hybrid"]
            lines.append(f"| {ds} | {label} | {diff['n']} | {a['order']} | {a['membership']} | "
                         f"{b['order']} | {b['membership']} |")
        for name, rankdir, dest in (("frozen", ROOT, controls.OUT), ("stable", STABLE, STABLE / "controls")):
            stats = controls.summarize(ds, rankdir, dest)
            item["controls"][name] = {"hit20": stats["candidate_hit20"],
                                      "mixed": stats["pool"]["paired"]["mixed hybrid - sparse"]}
    lines += ["", "固定历史混合重排器，分别在原候选和显式同分规则下比较融合检索相对稀疏检索的变化。"
              "稠密得分在显式同分版本中用双精度累加，舍入后按单元编号处理同分。", "",
              "| 任务 | 排名规则 | 候选 Δ Hit@20 | 重排 Δ Hit@5 | 重排 Δ Hit@1 |", "|---|---|---:|---:|---:|"]
    for ds, item in report["dense"].items():
        for label, values in item["controls"].items():
            lines.append(f"| {ds} | {label} | {fmt(values['hit20']['delta'])} | "
                         f"{fmt(values['mixed'][1])} | {fmt(values['mixed'][0])} |")


def summarize(out):
    report = {"protocol_sha256": sha256(SPEC), "pools": {}, "primary_comparison": {}}
    lines = ["# 稀疏检索排序的环境敏感性", "",
             "固定原文、问题、证据标签和候选上限。主分析使用发布的原始候选，保留与历史对照可比的输入。"
             "两次重新检索分别沿用原程序和显式处理同分的版本。页级比较含 OCR 补回的 12 题。", "",
             "| 任务 | 重建方式 | 题数 | BM25 前 20 顺序变化 | RRF 前 20 顺序变化 | RRF 集合变化 | 新命中 | 失去命中 |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for ds in load(SPEC)["sets"]:
        pool = load(ROOT / f"{ds}_pool.json")
        report["pools"][ds] = {}
        for label, path in (("numpy126", OUT / f"{ds}_numpy126_pool.json"), ("stable", STABLE / f"{ds}_pool.json")):
            diff = compare(pool, load(path))
            report["pools"][ds][label] = diff
            lines.append(f"| {ds} | {label} | {diff['n']} | {diff['bm25_order']} | {diff['rrf_order']} | "
                         f"{diff['rrf_membership']} | {diff['gained_hit20']} | {diff['lost_hit20']} |")
    lines += ["", "## 使用同一组权重比较两种候选", "",
              "页级主分析限原生可读的 48 题。每种候选都在同一版本的昇腾环境上独立重排。", "",
              "| 任务 | 候选 | 严格混合减等量 QASPER 的 Hit@1 | 严格混合减零样本的 Hit@1 |",
              "|---|---|---:|---:|"]
    for ds in ("mm", "qasper"):
        report["primary_comparison"][ds] = {}
        for tag, root in (("frozen", ROOT), ("stable", STABLE)):
            rows, names = pool_and_rankings(ds, root=root)
            native = [r for r in rows if not r["ocr"]]
            result = estimate(native, per_method(native, names))
            report["primary_comparison"][ds][tag] = result
            values = [fmt(result["paired"][f"mixed_strict - {k}"]["delta"][0])
                      for k in ("qasper_matched", "zero")]
            lines.append(f"| {ds} | {tag} | " + " | ".join(values) + " |")
    lines += ["", "原始候选由 NumPy 2.4.6 生成。numpy126 使用 NumPy 1.26.4 的原始排序程序。"
              "stable 用双精度计算余弦相似度，在小数点后 12 位舍入并按单元编号处理同分。"
              "架构、浮点计算和同分处理同时可能有影响，不能把观察到的差异归因于单一因素。"]
    dense_sensitivity(report, lines)
    save(out / "summary.json", report)
    write_text(out / "metrics.md", "\n".join(lines) + "\n")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("stable", "numpy126", "dense", "summarize"))
    ap.add_argument("--cache", type=Path, default=WORK / "qwen3.sqlite")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    if args.stage == "summarize":
        summarize(args.out)
    elif args.stage == "dense":
        dense_replay(args.out, args.cache)
    elif args.stage == "stable":
        for dataset in load(SPEC)["sets"]:
            prepare(dataset, args.out / "stable", stable_sparse)
    else:
        if np.__version__ != "1.26.4":
            raise ValueError("This replay requires NumPy 1.26.4")
        for dataset in load(SPEC)["sets"]:
            prepare(dataset, WORK / "rebuilt_pool")
            data = load(WORK / "rebuilt_pool" / f"{dataset}_pool.json")
            save(args.out / f"{dataset}_numpy126_pool.json", data, compact=True)
