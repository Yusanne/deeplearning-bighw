#!/usr/bin/env python3
"""Revisit the two selection policies at identical distributions of passage lengths."""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workshop_answers as A
import workshop_changes as changes
import workshop_intervention as intervention
from workshop_common import (CFG, RESULTS, WORK, check_ids, content_id, index,
                             load, save, save_lines, sha256, stream, write_text)
from workshop_reader_inputs import cohort
from workshop_retrieval import read_pages
from workshop_stats import Clusters, fmt

SPEC = Path("configs/reader_budget_v1.json")
BASE = A.ROOT / "validation/assignments.jsonl"
POOL = RESULTS / "retrieval/qasper_pool.json"
OUT = A.ROOT / "budget"
STAGED = WORK / "budget.jsonl"
CROSS = "membership - order"
READERS = {"qwen": A.ROOT, "mistral": A.REPLICATION}


def balanced(pages, orders, limit):
    """Use one prefix per paragraph, shared across all occurrences in the four cells."""
    check_ids(orders, A.CELLS)
    a, b = set(orders["bm25"]), set(orders["mixed"])
    if (not a or len(a) != len(b) or any(len(o) != len(a) for o in orders.values())
            or set(orders["bm25_by_mixed"]) != a or set(orders["mixed_by_bm25"]) != b):
        raise ValueError("Unequal or duplicated units, or incorrect intervention on order")
    visible = {i: pages[i][:limit] for i in a | b}
    initial = {k: sum(len(visible[i]) for i in orders[k]) for k in ("bm25", "mixed")}

    def by_size(ids):
        return sorted(ids, key=lambda i: (len(visible[i]), i))

    for x, y in zip(by_size(a-b), by_size(b-a)):
        cap = min(len(visible[x]), len(visible[y]))
        visible[x], visible[y] = visible[x][:cap], visible[y][:cap]
    lengths = sorted(len(visible[i]) for i in a)
    if any(not v.strip() for v in visible.values()) or lengths != sorted(len(visible[i]) for i in b):
        raise ValueError("Invalid clipping or unequal visible lengths")
    contexts = {m: "\n\n".join(f"[Paragraph {j}]\n{visible[i]}" for j, i in enumerate(o, 1))
                for m, o in orders.items()}
    if len({len(t) for t in contexts.values()}) != 1:
        raise ValueError("Rendered contexts have different lengths")
    return contexts, lengths, initial


def orders_by_question():
    rows = list(stream(BASE))
    if sha256(BASE) != load(BASE.with_name("design.json"))["assignments_sha256"]:
        raise ValueError("Validation orders changed")
    return {m: index((r for r in rows if r["config"] == m), "question_id") for m in A.CELLS}


def prepare(out=OUT, staged=STAGED):
    plan, cfg = load(SPEC), load(CFG)["answer"]
    if plan["cells"] != A.CELLS or plan["chars_per_paragraph"] != cfg["chars_per_paragraph"]:
        raise ValueError("The control must start from the same four input cells")
    source, targets, texts = orders_by_question(), cohort(), load(POOL)["text_sha256"]
    for subset in source.values():
        check_ids(subset, targets)
    prompts, rows = {}, []
    for q, question in targets.items():
        doc, text = question["doc_id"], question["question"]
        pages, ocr = read_pages("qasper", doc)
        if ocr or content_id(pages) != texts[doc] or any(rows_[q]["doc"] != doc for rows_ in source.values()):
            raise ValueError("Mismatch with the original document")
        orders = {m: s[q]["retrieval_top5"] for m, s in source.items()}
        views, lengths, initial = balanced(pages, orders, plan["chars_per_paragraph"])
        requests = {}
        for m, context in views.items():
            rid = content_id(text, context)
            prompts[rid] = {"qid": rid, "question": text, "context_text": context}
            requests[m] = rid
        rows.append({"qid": q, "doc": doc, "requests": requests, "lengths": lengths,
                     "original_chars": initial, "shared": len(set(orders["bm25"]) & set(orders["mixed"]))})
    save_lines(staged, prompts.values())
    save_lines(out / "assignments.jsonl", rows)
    save(out / "design.json", {"questions": len(rows), "papers": len({r["doc"] for r in rows}),
         "methods": A.CELLS, "requests": len(prompts), "requests_sha256": sha256(staged),
         "assignments_sha256": sha256(out / "assignments.jsonl"),
         "inputs": {str(p): sha256(p) for p in (CFG, SPEC, POOL, BASE, BASE.with_name("design.json"))}})
    print(f"Matched original and balanced inputs for {len(rows)} questions, {len(prompts)} distinct prompts.")


def failure_bounds(left, right, failed_left, failed_right, shared):
    """Bound the paired mean allowing an unparsed answer any F1 in [0, 1].

    A request reused on both sides of the same question has one unknown score.
    Its difference is always zero. No assumption links the scores of two questions.
    """
    a, b = (np.asarray(x, dtype=float) for x in (left, right))
    x, y, same = (np.asarray(m, dtype=bool) for m in (failed_left, failed_right, shared))
    if (a.ndim != 1 or not a.size or any(v.shape != a.shape for v in (b, x, y, same))
            or any(not np.all((v >= 0) & (v <= 1)) for v in (a, b))
            or np.any(a[x]) or np.any(b[y]) or np.any(same & ((a != b) | (x != y)))):
        raise ValueError("Inconsistent scores, missingness or shared requests")
    observed = (a - b).mean()
    return {"complete": int((~(x | y)).sum()), "shared_failure": int((x & same).sum()),
            "minimum": round(float(observed - (y & ~same).mean()), 6),
            "maximum": round(float(observed + (x & ~same).mean()), 6)}


def view_scores(reader, group, keys, boot, bundle=None):
    root = READERS[reader] / group
    assignments, records, _ = A.check_generation(group, reader == "mistral")
    bundle = bundle or load(root / "scores.json")
    sha = sha256(root / "predictions.jsonl")
    if group == "budget":
        expected = bundle["prediction_sha256"]
        ids = {r["qid"]: r["requests"] for r in assignments}
    else:
        expected = bundle["provenance"]["inputs"][str(root / "predictions.jsonl")]
        source = orders_by_question()
        ids = {q: {m: v[q]["request"] for m, v in source.items()} for q in keys}
    if expected != sha or tuple(bundle["fields"]) != A.FIELDS:
        raise ValueError("Invalid reader score source")
    scores = index(bundle["rows"])
    check_ids(ids, keys)
    check_ids(scores, keys)
    tokens = np.array([[records[ids[q][m]]["prompt_tokens"] for m in A.CELLS] for q in keys])
    f1 = {m: np.array([scores[q]["scores"][m][-1] for q in keys], dtype=float) for m in A.CELLS}
    cells, missing = {}, {}
    for j, m in enumerate(A.CELLS):
        failed = missing[m] = np.array([records[ids[q][m]]["failed"] for q in keys])
        if np.any(f1[m][failed]) or not np.all((f1[m] >= 0) & (f1[m] <= 1)):
            raise ValueError("Invalid F1 scores")
        cells[m] = {"mean_prompt_tokens": round(float(tokens[:, j].mean()), 2),
                    "f1": round(float(f1[m].mean()), 6), "failed": int(failed.sum())}
    diffs = A.coefficient_effects(f1)
    diffs["mixed - bm25"] = f1["mixed"] - f1["bm25"]
    diffs[CROSS] = f1["mixed_by_bm25"] - f1["bm25_by_mixed"]
    if not np.allclose(diffs[CROSS], diffs["membership"] - diffs["order"]):
        raise ValueError("Unexpected intermediate comparison")
    transitions = changes.path_changes(
        [[scores[q]["scores"][m] for m in A.CELLS] for q in keys],
        [[ids[q][m] for m in A.CELLS] for q in keys], boot)
    left, right = "mixed_by_bm25", "bm25_by_mixed"
    bounds = failure_bounds(f1[left], f1[right], missing[left], missing[right],
                            [ids[q][left] == ids[q][right] for q in keys])
    return cells, diffs, tokens.max(axis=1) / tokens.min(axis=1), transitions, bounds


def analyze(bundles):
    plan, settings = load(SPEC), load(CFG)["inference"]
    assignments = index(stream(OUT / "assignments.jsonl"))
    questions, keys = cohort(), sorted(assignments)
    check_ids(questions, keys)
    docs = np.array([questions[k]["doc_id"] for k in keys])
    if any(assignments[k]["doc"] != questions[k]["doc_id"] for k in keys):
        raise ValueError("Wrong paper in balanced prompts")
    chars = np.array([sum(assignments[k]["lengths"]) for k in keys])
    raw = {m: [assignments[k]["original_chars"][m] for k in keys] for m in ("bm25", "mixed")}
    if any(np.any(chars > n) for n in raw.values()) or np.any(chars <= 0):
        raise ValueError("Clipping cannot extend a paragraph")
    result = {"protocol_sha256": sha256(SPEC), "n": len(keys), "papers": len(set(docs)),
              "mean_original_chars": {m: round(float(np.mean(v)), 2) for m, v in raw.items()},
              "mean_matched_chars": round(float(chars.mean()), 2), "cells": {}, "effects": {},
              "token_matched": {}, "path_changes": {}, "failure_bounds": {}}
    boot = Clusters(docs, **settings)
    adjusted = Clusters(docs, **dict(settings, level=1 - (1-settings["level"])/len(READERS)))
    effects, within = {}, {}
    for group in ("validation", "budget"):
        within[group] = np.ones(len(keys), dtype=bool)
        effects[group] = {}
        result["cells"][group] = {}
        result["path_changes"][group] = {}
        result["failure_bounds"][group] = {}
        for reader in READERS:
            bundle = bundles.get(reader) if group == "budget" else None
            cells, diffs, ratios, transitions, bounds = view_scores(reader, group, keys, boot, bundle)
            result["cells"][group][reader] = cells
            result["path_changes"][group][reader] = transitions
            result["failure_bounds"][group][reader] = bounds
            effects[group][reader] = diffs
            within[group] &= ratios <= plan["max_prompt_ratio"]
        mask = within[group]
        if not any(mask):
            raise ValueError("Empty prompt-token sensitivity subset")
        subset = Clusters(docs[mask], **settings)
        result["token_matched"][group] = {
            "n": int(mask.sum()), "papers": len(set(docs[mask])),
            "max_ratio": plan["max_prompt_ratio"],
            "direct": {k: subset.intervals(v[CROSS][mask])[0] for k, v in effects[group].items()}}
    for reader, diffs in effects["budget"].items():
        change = diffs[CROSS] - effects["validation"][reader][CROSS]
        result["effects"][reader] = {k: boot.intervals(v)[0] for k, v in diffs.items()}
        result["effects"][reader].update(adjusted=adjusted.intervals(diffs[CROSS])[0],
                                           change_from_original=boot.intervals(change)[0])
    return result


def render(result):
    before, after = result["mean_original_chars"], result["mean_matched_chars"]
    lines = ["# 等字符数的选段与顺序对照", "",
             f"保留原有 {result['n']} 题、{result['papers']} 篇论文和四种排序。"
             "相同段落保留相同前缀。仅一侧选中的段落分别按可见长度排序，按相同名次配对并截到两段中较短的长度。"
             "段落标签改为展示位置。每题四种输入的段落长度分布与字符总量相同。", "",
             f"不计标签和分隔符，原 BM25 平均 {before['bm25']:.1f} 字符，原混合模型 {before['mixed']:.1f} 字符，"
             f"匹配后统一为 {after:.1f} 字符。两种阅读器各自运行同一批新请求。", "",
             "| 配置 | Qwen 平均词元 | 失败数 | Answer F1 | Mistral 平均词元 | 失败数 | Answer F1 |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for m in A.CELLS:
        values = [result["cells"]["budget"][reader][m] for reader in READERS]
        lines.append(f"| {m} | " + " | ".join(
            f"{v['mean_prompt_tokens']:.1f} | {v['failed']} | {v['f1']:.4f}" for v in values) + " |")
    labels = { "adjusted": "选段减顺序，校正后", "mixed - bm25": "原混合减 BM25",
               "membership": "选段贡献", "order": "顺序贡献", "interaction": "交互项",
               "change_from_original": "选段减顺序的差值相对原实验的变化"}
    lines += ["", "| Answer F1 的配对差值 | Qwen | Mistral |", "|---|---:|---:|"]
    for m, label in labels.items():
        lines.append(f"| {label} | " + " | ".join(fmt(v[m]) for v in result["effects"].values()) + " |")
    lines += ["", "第一行直接比较两种中间配置，即混合模型选段、BM25 排序减去 BM25 选段、混合模型排序。"
              "两个阅读器各使用 97.5% 区间，按 Bonferroni 分配误差概率。其余为逐项 95% 区间。"
              "阅读器输出解析失败计零。均按论文配对重采样 10,000 次。", "",
              "## 检查实际词元数量接近的子集", "",
              "分别在原实验和匹配实验内，选取两个阅读器各自最长输入不超过最短输入 1.10 倍的题。"
              "长度含问题与对话模板。两行的题目可能不同，行间差异没有配对含义。", "",
              "| 输入 | 题数 | 论文数 | Qwen 选段减顺序 | Mistral 选段减顺序 |", "|---|---:|---:|---:|---:|"]
    for group, label in (("validation", "原实验"), ("budget", "等字符数")):
        x = result["token_matched"][group]
        lines.append(f"| {label} | {x['n']} | {x['papers']} | " +
                     " | ".join(map(fmt, x["direct"].values())) + " |")
    lines += ["", "## 输出解析失败能改变方向吗", "",
              "以下为追加的敏感性检查。保留全部题目，允许每个解析失败的回答在 0 到 1 之间任意取分。"
              "同一题的两侧若复用同一个失败请求，分差始终为零。范围只反映这些未知分数的影响，不含抽样误差。", "",
              "| 输入 | 阅读器 | 两侧均解析成功 | 共享失败请求的题数 | 选段减顺序的可能范围 |",
              "|---|---|---:|---:|---:|"]
    for group, label in (("validation", "原实验"), ("budget", "等字符数")):
        for reader, title in (("qwen", "Qwen"), ("mistral", "Mistral")):
            b = result["failure_bounds"][group][reader]
            lines.append(f"| {label} | {title} | {b['complete']} | {b['shared_failure']} | "
                         f"[{b['minimum']:+.4f}, {b['maximum']:+.4f}] |")
    lines += ["", "这组探索性对照在看过原实验后设计。匹配字符长度无法保证词元数量严格相同。"
              "截断可能移除证据，重新编号也会改变位置线索。跨实验变化还包含重新生成的影响。", "",
              "[逐题变化分析](changes.md)另列得分上升、下降、持平次数，以及不同作答状态的贡献。"]
    return "\n".join(lines) + "\n"


def summarize(out=RESULTS, official=False):
    bundles = {}
    for reader, root in READERS.items():
        dest = out / root.relative_to(RESULTS) / "budget"
        if official:
            bundles[reader] = intervention.score(reader == "mistral", dest, name="budget")
    result = analyze(bundles)
    save(out / "budget/summary.json", result)
    write_text(out / "budget/metrics.md", render(result))
    write_text(out / "budget/changes.md", changes.render(result["path_changes"], result["n"]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("prepare", "summarize", "score"))
    args = ap.parse_args()
    if args.stage == "prepare":
        prepare()
    else:
        summarize(official=args.stage == "score")
