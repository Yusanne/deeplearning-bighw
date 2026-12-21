#!/usr/bin/env python3
"""Compare an annotated passage and a length-matched alternative in the same slot."""
import argparse
from collections import Counter
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L
from answer_visibility import visible
from workshop_answers import (ROOT, REPLICATION, answer_for, check_generation, official_data,
                              score_one, FIELDS)
from workshop_common import (CFG, WORK, check_ids, content_id, index, load, save, save_lines,
                             sha256, stream, write_text)
from workshop_evidence import PUBLISHED
from workshop_reader_inputs import cohort
from workshop_stats import Clusters, fmt

PROTOCOL = Path("configs/reader_intervention_v1.json")
BASE = ROOT / "validation/assignments.jsonl"
OUT = ROOT / "intervention"
STAGED = WORK / "intervention.jsonl"


def select(pages, top, evidence, spec):
    if len(top) != spec["top_k"] or len(set(top)) != len(top):
        return "short_or_duplicate", None
    known = set(evidence).intersection(top)
    if len(known) != 1:
        return f"visible_annotations_{len(known)}", None
    target = next(iter(known))
    cap = spec["chars_per_paragraph"]
    if len(pages[target]) > cap or not pages[target].strip():
        return "target_truncated_or_empty", None
    length = len(pages[target])
    i = top.index(target)
    options = []
    for j, p in enumerate(top):
        if p == target:
            continue
        text = pages[p][:cap]
        if not text.strip() or text.strip() == pages[target].strip():
            continue
        ratio = max(length, len(text)) / min(length, len(text))
        options.append((ratio, abs(i-j), j, p))
    if not options or min(options)[0] > spec["max_length_ratio"]:
        return "no_close_control", None
    ratio, _, _, other = min(options)
    kept = [p for p in top if p != other]
    slot = kept.index(target)
    orders = {"annotated": kept, "control": [other if p == target else p for p in kept],
              "background": [p for p in kept if p != target]}
    if (set(orders["control"]) & set(evidence) or
            [p for j, p in enumerate(orders["control"]) if j != slot] != orders["background"]):
        raise ValueError("Matched slot leaked an annotated page or changed background")
    return "eligible", {"orders": orders, "slot": slot, "length_ratio": round(ratio, 6),
                        "target_chars": length, "control_chars": len(pages[other][:cap])}


def context(pages, order, limit):
    # Anonymize original paragraph IDs while keeping position labels identical in both arms.
    return "\n\n".join(f"[Paragraph {i}]\n{pages[p][:limit]}" for i, p in enumerate(order, 1))


def prepare(dest=OUT, staged=STAGED):
    spec, questions = load(PROTOCOL), cohort()
    evidence = index(load(PUBLISHED)["rows"])
    ranking = index((r for r in stream(BASE) if r["config"] == spec["ranking"]), "question_id")
    check_ids(ranking, questions)
    _, references = official_data()
    counts, prompts, rows = Counter(), {}, []
    for key, question in questions.items():
        doc = question["doc_id"]
        pages = L.load_pages("data/qasper_pages", doc)
        reason, info = select(pages, ranking[key]["retrieval_top5"], evidence[key]["union"], spec)
        counts[reason] += 1
        if info is None:
            continue
        ref = [r["answer"] for r in references[key] if r["type"] in ("extractive", "abstractive")]
        literal, assigned = {}, {}
        for method in spec["methods"]:
            text = context(pages, info["orders"][method], spec["chars_per_paragraph"])
            rid = content_id(question["question"], text)
            prompts[rid] = {"qid": rid, "question": question["question"], "context_text": text}
            assigned[method] = rid
            literal[method] = any(visible(text, gold) for gold in ref)
        if len(set(assigned.values())) != len(spec["methods"]):
            raise ValueError("No-op input intervention")
        rows.append({"qid": key, "doc": doc, **info, "requests": assigned, "literal": literal,
                     "first_complete": evidence[key]["first_complete"]})
    save_lines(staged, prompts.values())
    save_lines(dest / "assignments.jsonl", rows)
    meta = {"population": len(questions), "counts": dict(counts), "papers": len({r["doc"] for r in rows}),
            "requests": len(prompts), "methods": spec["methods"], "requests_sha256": sha256(staged),
            "assignments_sha256": sha256(dest / "assignments.jsonl"), "inputs":
            {str(p): sha256(p) for p in [CFG, PROTOCOL, PUBLISHED, BASE]}}
    save(dest / "design.json", meta)
    print(meta["counts"], "papers", meta["papers"], "requests", len(prompts))


def score(replica=False, dest=None, name="intervention"):
    """Score the common one-row-per-question schema for reader interventions."""
    if name not in ("intervention", "budget"):
        raise ValueError("Unknown reader intervention")
    root = REPLICATION if replica else ROOT
    source = root / name
    assignments, pred, _ = check_generation(name, replica)
    if load(source / "generation.json")["reader"] != load(root / "validation/generation.json")["reader"]:
        raise ValueError("Conditions require the same reader")
    methods = load(ROOT / name / "design.json")["methods"]
    index(assignments)
    check_ids(pred, (r for a in assignments for r in a["requests"].values()))
    questions = cohort()
    official, refs = official_data()
    outputs = {m: {} for m in methods}
    rows = []
    for a in assignments:
        qid = a["qid"]
        check_ids(a["requests"], methods)
        if questions[qid]["doc_id"] != a["doc"]:
            raise ValueError(f"Wrong paper for {qid}")
        scores, tokens = {}, {}
        for method, request in a["requests"].items():
            answer = answer_for(pred[request])
            outputs[method][qid] = {"answer": answer, "evidence": []}
            scores[method] = score_one(answer, questions[qid]["answer"], refs[qid], None, official)
            tokens[method] = pred[request]["prompt_tokens"]
        rows.append({"qid": qid, "scores": scores, "tokens": tokens})
    for method, data in outputs.items():
        check_ids(data, (a["qid"] for a in assignments))
        check = official.evaluate({k: refs[k] for k in data}, data)
        if check["Missing predictions"] or abs(
                check["Answer F1"]-np.mean([r["scores"][method][-1] for r in rows])) > 1e-10:
            raise ValueError(f"Mismatch with official evaluator for {method}")
    bundle = {"fields": FIELDS, "rows": rows, "prediction_sha256": sha256(source / "predictions.jsonl")}
    save((dest or source) / "scores.json", bundle, compact=True)
    return bundle


def summarize(out, source=OUT, scores=None):
    spec, design = load(PROTOCOL), load(OUT / "design.json")
    if scores is None:
        scores = load(source / "scores.json")
    assignments = index(stream(OUT / "assignments.jsonl"))
    rows = index(scores["rows"])
    check_ids(rows, assignments)
    if (tuple(scores["fields"]) != FIELDS or scores["prediction_sha256"] != sha256(source / "predictions.jsonl")
            or design["assignments_sha256"] != sha256(OUT / "assignments.jsonl")
            or any(sha256(p) != h for p, h in design["inputs"].items())
            or len(rows) != design["counts"]["eligible"]):
        raise ValueError("Published inputs changed")
    keys, methods = list(assignments), spec["methods"]
    f = ["valid", "answered", "lenient", "answer_f1"]
    m = {k: np.array([[rows[i]["scores"][k][FIELDS.index(x)] for x in f] for i in keys]) for k in methods}
    if any(not np.all((0 <= a) & (a <= 1)) for a in m.values()):
        raise ValueError("Out-of-range intervention score")
    labels = [assignments[k] for k in keys]
    docs = np.array([r["doc"] for r in labels])
    masks = {"eligible": [True]*len(keys), "complete_first_reference": [r["first_complete"] for r in labels],
             "strict_length_1.10": [r["length_ratio"] <= 1.10 for r in labels],
             "literal_removed": [r["literal"]["annotated"] and not r["literal"]["control"] for r in labels]}
    result = {"n": len(keys), "papers": len(set(docs)), "conditions": {}, "subsets": {}}
    for k in methods:
        tokens = [rows[i]["tokens"][k] for i in keys]
        result["conditions"][k] = {**dict(zip(f, m[k].mean(axis=0).round(6).tolist())),
                                    "mean_prompt_tokens": round(float(np.mean(tokens)), 2)}
    for name, mask in masks.items():
        if not any(mask):
            continue
        selected = docs[mask]
        boot = Clusters(selected, **load(CFG)["inference"])
        effects = {}
        for a, b in [spec["primary"], *spec["secondary"]]:
            effects[f"{a} - {b}"] = dict(zip(f, boot.intervals((m[a]-m[b])[mask])))
        result["subsets"][name] = {"n": int(sum(mask)), "papers": len(set(selected)), "paired": effects}
    save(out / "summary.json", result)
    lines = ["# 同位置的证据替换对照", "", f"阅读器为 {load(source / 'generation.json')['reader']['repo']}。", "",
             f"从按论文隔离的 {design['population']} 道题中选出 {len(keys)} 题，来自 {result['papers']} 篇论文。"
             "前五段中只有一段属于可映射的多参考证据并集，且该段完整可见。"
             "在同一位置保留该段或换成长度最接近的未标注段，其余三段完全相同。两者长度比上限为 1.25。",
             "", "| 输入 | 有效比例 | 作答率 | 官方 Answer F1 | 平均输入词元 |", "|---|---:|---:|---:|---:|"]
    for k, c in result["conditions"].items():
        lines.append(f"| {k} | {c['valid']:.3f} | {c['answered']:.3f} | {c['answer_f1']:.4f} | {c['mean_prompt_tokens']} |")
    lines += ["", "| 子集 | 题数 | 论文数 | 标注段减对照段 F1 | 标注段减背景 F1 | 对照段减背景 F1 |",
              "|---|---:|---:|---:|---:|---:|"]
    for name, g in result["subsets"].items():
        lines.append(f"| {name} | {g['n']} | {g['papers']} | " +
                     " | ".join(fmt(x["answer_f1"]) for x in g["paired"].values()) + " |")
    lines += ["", "区间来自按论文配对的 10,000 次 bootstrap。筛选在检索后进行，用到了证据标注，不能作为运行时检索器。"
              "未标注段仍可能含答案，字符相近也不保证词元数相同。字面移除子集要求有非布尔参考答案在标注条件可见，"
              "且对照条件未检出任何此类答案。另两类子集分别要求首个可答标注完全映射、两段长度比不超过 1.10。"]
    write_text(out / "metrics.md", "\n".join(lines) + "\n")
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
        bundle = score(dest=args.out) if args.stage == "score" else None
        summarize(args.out, scores=bundle)
