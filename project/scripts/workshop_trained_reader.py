#!/usr/bin/env python3
"""Pass all six freshly trained rankings through the same reader on both tasks."""
import argparse
from pathlib import Path
import re
import sys
import unicodedata

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workshop_answers as A
from workshop_common import (CFG, MM, QASPER, WORK, check_ids, content_id, index, load, question_id,
                             save, save_lines, sha256, stream, write_text)
from workshop_reader_inputs import cohort
from workshop_retrieval import ROOT as RANKS, read_pages
from workshop_stats import Clusters, fmt
from workshop_tables import pool_and_rankings

PLAN = Path("configs/trained_reader_v1.json")
OUT = A.ROOT / "trained"
STAGED = WORK / "trained.jsonl"
FIELDS = ["hit5", "valid", "answered", "target"]


def protocol():
    spec, cfg = load(PLAN), load(CFG)
    if (spec["training_plan_sha256"] != sha256(CFG)
            or any(spec[k] != cfg["answer"][k] for k in ("reader", "revision", "top_k"))
            or spec["chars_per_unit"] != cfg["answer"]["chars_per_paragraph"]
            or spec["arms"] != list(cfg["train"]["arms"])):
        raise ValueError("Trained-reader protocol does not match the training plan")
    return spec, cfg["train"]["seeds"]


def methods(spec, seeds):
    return spec["baselines"] + [f"{arm}_{seed}" for arm in spec["arms"] for seed in seeds]


def questions():
    return {"qasper": cohort(), "mm": {question_id(r): r for r in load(MM)["test"]}}


def assignments():
    spec, seeds = protocol()
    names = methods(spec, seeds)
    inputs = [CFG, PLAN, QASPER, MM, A.ORIGINAL]
    records = []
    for ds, targets in questions().items():
        if len(targets) != spec["sets"][ds]:
            raise ValueError(f"Population mismatch in {ds}")
        pool = index(pool_and_rankings(ds)[0])
        inputs.append(RANKS / f"{ds}_pool.json")
        inputs.extend(RANKS / f"{ds}_{m}.json" for m in names if m != "bm25")
        for qid, q in targets.items():
            r = pool[qid]
            if r["doc"] != q["doc_id"] or (ds == "qasper" and set(q["evidence_pages"]) != set(r["gold"])):
                raise ValueError(f"Question or gold mismatch in {qid}")
            orders = {name: r[name][:spec["top_k"]] for name in names}
            if any(not v or len(v) != len(set(v)) for v in orders.values()):
                raise ValueError("Missing or duplicate retrieved passage")
            records.append({"qid": qid, "dataset": ds, "doc": r["doc"], "ocr": r["ocr"],
                            "hit5": {k: int(bool(set(v) & set(r["gold"]))) for k, v in orders.items()},
                            "orders": orders})
    index(records)
    return records, {str(p): sha256(p) for p in inputs}


def prepare(out=OUT, staged=STAGED):
    spec, seeds = protocol()
    targets = questions()
    rows, hashes = assignments()
    prompts = {}
    texts = {ds: load(RANKS / f"{ds}_pool.json")["text_sha256"] for ds in targets}
    for row in rows:
        ds, doc = row["dataset"], row["doc"]
        q = targets[ds][row["qid"]]["question"]
        pages, ocr = read_pages(ds, doc)
        if ocr != row["ocr"] or content_id(pages) != texts[ds][doc]:
            raise ValueError(f"Document version mismatch for {doc}")
        row["requests"] = {}
        for name, order in row["orders"].items():
            def label(p):
                return f"Paragraph {p}" if ds == "qasper" else f"Page {p+1}"
            context = "\n\n".join(f"[{label(p)}]\n{pages[p][:spec['chars_per_unit']]}" for p in order)
            rid = content_id(q, context)
            prompts[rid] = {"qid": rid, "question": q, "context_text": context}
            row["requests"][name] = rid
    save_lines(staged, prompts.values())
    save_lines(out / "assignments.jsonl", rows)
    save(out / "design.json", {"questions": len(rows), "methods": methods(spec, seeds),
         "requests": len(prompts), "requests_sha256": sha256(staged), "inputs": hashes,
         "assignments_sha256": sha256(out / "assignments.jsonl")})
    print(f"{len(rows)} questions, {len(prompts)} unique prompts", flush=True)


def normalized(text):
    """Conservative page answer metric preserving list content, decimal points and signs."""
    text = unicodedata.normalize("NFKC", str(text)).casefold().strip()
    return re.sub(r"\s+", " ", text)


def score(dest=OUT):
    items, answers, paths = A.check_generation("trained")
    spec, seeds = protocol()
    names = methods(spec, seeds)
    check_ids(answers, (rid for r in items for rid in r["requests"].values()))
    expected, _ = assignments()
    if expected != [{k: v for k, v in r.items() if k != "requests"} for r in items]:
        raise ValueError("The assigned inputs differ from the published rankings")
    official, refs = A.official_data()
    targets = questions()
    predictions = {m: {} for m in names}
    rows = []
    for r in items:
        ds, qid = r["dataset"], r["qid"]
        gold = targets[ds][qid]["answer"]
        entry = {k: r[k] for k in ("qid", "dataset", "doc", "ocr")}
        entry["scores"] = {}
        check_ids(r["requests"], names)
        for name in names:
            text = A.answer_for(answers[r["requests"][name]])
            answered = bool(text) and A.tier_of(text) == "answered"
            if ds == "mm":
                value = int(answered and normalized(text) == normalized(gold))
            else:
                value = max(official.token_f1_score(text, ref["answer"]) for ref in refs[qid])
                predictions[name][qid] = {"answer": text, "evidence": []}
            entry["scores"][name] = [r["hit5"][name], int(bool(text)), int(answered), value]
        rows.append(entry)
    for name, data in predictions.items():
        check_ids(data, targets["qasper"])
        check = official.evaluate({k: refs[k] for k in data}, data)
        actual = np.mean([r["scores"][name][-1] for r in rows if r["dataset"] == "qasper"])
        if check["Missing predictions"] or abs(check["Answer F1"] - actual) > 1e-10:
            raise ValueError(f"Official evaluation disagrees for {name}")
    bundle = {"fields": FIELDS, "rows": rows, "inputs": {str(p): sha256(p) for p in paths}}
    save(dest / "scores.json", bundle, compact=True)
    return bundle


def estimate(rows):
    spec, seeds = protocol()
    docs = [r["doc"] for r in rows]
    boot = Clusters(docs, **load(CFG)["inference"])
    values = {m: np.array([r["scores"][m] for r in rows], dtype=float) for m in methods(spec, seeds)}
    if any(x.shape != (len(docs), len(FIELDS)) or not np.all((0 <= x) & (x <= 1)) for x in values.values()):
        raise ValueError("Invalid reader score")
    by_seed = {arm: np.stack([values[f"{arm}_{s}"] for s in seeds]) for arm in spec["arms"]}
    means = {k: values[k] for k in spec["baselines"]}
    means.update({k: v.mean(axis=0) for k, v in by_seed.items()})
    result = {"n": len(rows), "documents": len(set(docs)),
              "means": {k: v.mean(axis=0).round(6).tolist() for k, v in means.items()},
              "individual_runs": {k: v.mean(axis=0).round(6).tolist() for k, v in values.items()},
              "failed_by_run": {k: int(len(v) - v[:, 1].sum()) for k, v in values.items()}, "paired": {}}
    for a, b in spec["contrasts"]:
        delta = means[a] - means[b]
        effect = {"intervals": boot.intervals(delta)}
        if a in by_seed or b in by_seed:
            by_run = (by_seed.get(a, means[a]) - by_seed.get(b, means[b])).mean(axis=1)
            if not np.allclose(by_run.mean(axis=0), delta.mean(axis=0)):
                raise ValueError("Unpaired seed statistics")
            effect["by_seed"] = dict(zip(map(str, seeds), by_run.round(6).tolist()))
            effect["sd"] = by_run.std(axis=0, ddof=1).round(6).tolist()
        result["paired"][f"{a} - {b}"] = effect
    return result


def summarize(dest=OUT, bundle=None):
    bundle = bundle or load(OUT / "scores.json")
    if bundle["fields"] != FIELDS or any(sha256(p) != h for p, h in bundle["inputs"].items()):
        raise ValueError("Trained-reader inputs changed")
    expected, hashes = assignments()
    if hashes != load(OUT / "design.json")["inputs"]:
        raise ValueError("Rankings changed after generation")
    rows = index(bundle["rows"])
    check_ids(rows, index(expected))
    for x in expected:
        r = rows[x["qid"]]
        if (any(r[k] != x[k] for k in ("dataset", "doc", "ocr"))
                or {m: s[0] for m, s in r["scores"].items()} != x["hit5"]):
            raise ValueError("Reader results do not correspond to these questions and retrievals")
    mm = [r for r in rows.values() if r["dataset"] == "mm"]
    result = {"fields": FIELDS, "qasper": estimate([r for r in rows.values() if r["dataset"] == "qasper"]),
              "mm_native": estimate([r for r in mm if not r["ocr"]]), "mm_all": estimate(mm),
              "mm_ocr": estimate([r for r in mm if r["ocr"]])}
    save(dest / "summary.json", result)
    lines = ["# 重新训练后的端到端对照", "",
             "固定 Qwen2.5-7B-Instruct 和每个证据单元 1,500 字符的上限，展示最多五个单元。"
             "每组先在同一道题上平均三次训练的分数，再按文档配对抽样。各随机种子的结果见同目录 JSON。"
             "QASPER 采用官方多参考 Answer F1。页级任务采用仅统一 Unicode、大小写与空白的单参考精确匹配，"
             "保留数字符号、标点和列表顺序。这项严格的文本诊断没有使用官方多模态评测器。", ""]
    for key, title in (("qasper", "QASPER"), ("mm_native", "原生文本页"),
                       ("mm_all", "原生文本和 OCR 全部题目"), ("mm_ocr", "仅 OCR 补回的题目")):
        data = result[key]
        metric = "Answer F1" if key == "qasper" else "严格 EM"
        lines += [f"## {title}", "", f"{data['n']} 题，来自 {data['documents']} 份文档。", "",
                  f"| 模型 | Hit@5 | 有效比例 | 作答率 | {metric} |", "|---|---:|---:|---:|---:|"]
        for m, v in data["means"].items():
            lines.append(f"| {m} | " + " | ".join(f"{a:.4f}" for a in v) + " |")
        lines += ["", f"| 配对差值 | Hit@5 | {metric} |", "|---|---:|---:|"]
        for m, effect in data["paired"].items():
            v = effect["intervals"]
            lines.append(f"| {m} | {fmt(v[0])} | {fmt(v[-1])} |")
        lines += ["", f"| 严格混合减等量对照 | Δ Hit@5 | Δ {metric} |", "|---|---:|---:|"]
        comparison = data["paired"]["mixed_strict - qasper_matched"]
        for seed, values in comparison["by_seed"].items():
            lines.append(f"| 种子 {seed} | {values[0]:+.4f} | {values[-1]:+.4f} |")
        lines.append("")
    lines.append("95% 区间以已有的三对训练为条件。OCR 子集很小，区间只供描述。这些题目与其他表有重叠，不能合计为更多独立样本。")
    write_text(dest / "metrics.md", "\n".join(lines) + "\n")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("prepare", "score", "summarize"))
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--requests", type=Path, default=STAGED)
    args = ap.parse_args()
    if args.stage == "prepare":
        prepare(args.out, args.requests)
    else:
        summarize(args.out, score(args.out) if args.stage == "score" else None)
