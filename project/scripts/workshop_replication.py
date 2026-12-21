#!/usr/bin/env python3
"""Evaluate the second reader and compare effects on identical, paired requests."""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workshop_answers as A
import workshop_intervention as I
from workshop_common import CFG, check_ids, index, load, save, stream, write_text
from workshop_stats import Clusters, fmt


def effect_vectors(bundle, keys, name):
    rows = index(bundle["rows"])
    check_ids(rows, keys)
    methods = list(rows[keys[0]]["scores"])
    f = A.FIELDS.index("answer_f1")
    arrays = {k: np.array([rows[q]["scores"][k][f] for q in keys], dtype=float) for k in methods}
    invalid = {k: np.array([not rows[q]["scores"][k][0] for q in keys]) for k in methods}
    if tuple(bundle["fields"]) != A.FIELDS or any(
            not np.all((v >= 0) & (v <= 1)) or np.any(v[invalid[k]]) for k, v in arrays.items()):
        raise ValueError("Invalid F1 ledger")
    pairs = ([("mixed", "bm25"), ("mixed", "zero"), ("mixed", "qwen3")]
             if name == "validation" else [("annotated", "control"), ("annotated", "background"),
                                             ("control", "background")])
    vectors, sensitivity = {}, {}
    for a, b in pairs:
        key = f"{a} - {b}"
        delta = vectors[key] = arrays[a] - arrays[b]
        good = ~(invalid[a] | invalid[b])
        sensitivity[key] = {
            "complete_pairs": int(good.sum()),
            "complete_difference": round(float(delta[good].mean()), 6) if good.any() else None,
            "invalid_score_bounds": [round(float(delta.mean() - invalid[b].mean()), 6),
                                     round(float(delta.mean() + invalid[a].mean()), 6)]}
    if name == "validation":
        vectors.update(A.coefficient_effects(arrays))
    return vectors, {"failures": {k: int(v.sum()) for k, v in invalid.items()}, "sensitivity": sensitivity}


def compare(name, first, second):
    docs = {}
    if name == "intervention":
        docs = {a["qid"]: a["doc"] for a in stream(I.OUT / "assignments.jsonl")}
    else:
        docs = {q: r["doc_id"] for q, r in A.cohort().items()}
        for bundle in (first, second):
            if any(r["doc"] != docs[r["qid"]] for r in bundle["rows"]):
                raise ValueError("Reader changed the paper associated with a question")
    keys = sorted(docs)
    boot = Clusters([docs[k] for k in keys], **load(CFG)["inference"])
    x, qwen = effect_vectors(first, keys, name)
    y, mistral = effect_vectors(second, keys, name)
    check_ids(x, y)
    effects = {}
    for k in x:
        values = np.column_stack((x[k], y[k], y[k] - x[k]))
        effects[k] = dict(zip(["qwen", "mistral", "mistral_minus_qwen"], boot.intervals(values)))
    return {"n": len(keys), "papers": len(set(docs.values())), "effects": effects,
            "qwen": qwen, "mistral": mistral}


def render(results):
    lines = ["# 两个阅读器上的配对复核", "",
             "两次评测共用相同问题和上下文。Qwen2.5-7B-Instruct 与 Mistral-7B-Instruct-v0.3 分别使用原生对话模板。"
             "表中报告多参考 Answer F1 的差值，最后一列在每道题上先算两次差值再相减。"
             "按论文重采样 10,000 次，列出 95% 逐项区间。", ""]
    for name in ("validation", "intervention"):
        group = results[name]
        title = "选段与呈现顺序" if name == "validation" else "同位置替换"
        lines += [f"## {title}", "", f"{group['n']} 道题，来自 {group['papers']} 篇论文。", "",
                  "| 配对差值 | Qwen | Mistral | Mistral 的差值减去 Qwen 的差值 |",
                  "|---|---:|---:|---:|"]
        for key, values in group["effects"].items():
            lines.append(f"| {key} | " + " | ".join(map(fmt, values.values())) + " |")
        lines += ["", "| 主对照 | 两侧均有效的题数 | 两侧有效时的差值 | 允许失败样本得分在 0 和 1 之间时的范围 |",
                  "|---|---:|---:|---:|"]
        comparison = next(iter(group["effects"]))
        for reader in ("qwen", "mistral"):
            x = group[reader]["sensitivity"][comparison]
            low, high = x["invalid_score_bounds"]
            val = x["complete_difference"]
            delta = f"{val:+.3f}" if val is not None else "—"
            lines.append(f"| {reader} · {comparison} | {x['complete_pairs']} | {delta} | "
                         f"[{low:+.3f}, {high:+.3f}] |")
        lines.append("")
    lines += ["主分析中解析失败计零。范围表示对失败输出赋予任意可能得分的最坏情形，和抽样区间含义不同。"
              "选段与顺序取两条变更路径的平均贡献，交互项单列。同位置替换限定在可形成匹配对照的问题中。"
              "两种阅读器共用检索结果，读者间的差异还包括模板与分词方式的差异。"]
    return "\n".join(lines) + "\n"


def run(out, score=False):
    spec = load(A.SECOND)
    official, references = A.official_data() if score else (None, None)
    result = {}
    for name in spec["cohorts"]:
        source = A.REPLICATION / name
        target = out / name
        A.check_generation(name, False)
        A.check_generation(name, True)
        if name == "validation":
            bundle = A.recompute(name, target, official, references, replica=True)
        elif name == "intervention":
            bundle = I.score(True, target) if score else load(source / "scores.json")
            I.summarize(target, source, bundle)
        else:
            raise ValueError("Unknown replication cohort")
        result[name] = compare(name, load(A.ROOT / name / "scores.json"), bundle)
        print(name, next(iter(result[name]["effects"].values())), flush=True)
    save(out / "summary.json", result)
    write_text(out / "metrics.md", render(result))
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=A.REPLICATION)
    ap.add_argument("--score", action="store_true", help="Use the official QASPER evaluator")
    args = ap.parse_args()
    run(args.out, args.score)
