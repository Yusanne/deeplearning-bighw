#!/usr/bin/env python3
"""Paired reader sensitivity checks on released ledgers. No new model requests."""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workshop_answers as A
import workshop_metrics
from workshop_common import CFG, RESULTS, check_ids, index, load, save, sha256, stream, write_text
from workshop_replication import effect_vectors
from workshop_stats import Clusters, fmt

SPEC = Path("configs/reader_sensitivity_v1.json")
OUT = RESULTS / "sensitivity"
NAMES = {"qwen": "Qwen2.5", "mistral": "Mistral"}
LABELS = {"mixed - bm25": "原混合减 BM25", "membership - order": "选段贡献减顺序贡献",
          "annotated - control": "标注段减对照段"}


def influence(values, docs):
    """Keep n_q weights under deletion. Compute the alternate equal-paper mean separately."""
    y = np.asarray(values, dtype=float)
    _, ids = np.unique(docs, return_inverse=True)
    if y.shape != ids.shape or not np.isfinite(y).all() or len(set(docs)) < 2:
        raise ValueError("Expected observations for at least two papers")
    counts = np.bincount(ids)
    totals = np.bincount(ids, weights=y)
    leave_one_out = (y.sum() - totals) / (len(y) - counts)
    return {"paper_mean": round(float((totals / counts).mean()), 6),
            "omit_one_paper": np.round([leave_one_out.min(), leave_one_out.max()], 6).tolist()}


def contrasts(bundle, keys, group):
    vectors, _ = effect_vectors(bundle, keys, group)
    if group == "validation":
        lookup = index(bundle["rows"])
        pairs = [lookup[q]["scores"] for q in keys]
        direct = np.array([s["mixed_by_bm25"][-1] - s["bm25_by_mixed"][-1] for s in pairs])
        if not np.allclose(direct, vectors["membership"] - vectors["order"], rtol=0, atol=1e-12):
            raise ValueError("Unexpected contrast between the two intermediate cells")
        vectors["membership - order"] = direct
    return vectors


def family_summary(spec):
    family = spec["family"]
    k = len(family["readers"]) * sum(map(len, family["contrasts"].values()))
    settings = load(CFG)["inference"]
    adjusted = dict(settings, level=1 - (1 - settings["level"]) / k)
    result = {"tests": k, "nominal_family_level": settings["level"],
              "per_contrast_level": adjusted["level"], "groups": {}}
    roots = {"qwen": A.ROOT, "mistral": A.REPLICATION}
    check_ids(family["readers"], roots)
    for group, names in family["contrasts"].items():
        if group == "validation":
            questions = {k: r["doc_id"] for k, r in A.cohort().items()}
        elif group == "intervention":
            questions = {k: r["doc"] for k, r in index(stream(A.ROOT / group / "assignments.jsonl")).items()}
        else:
            raise ValueError(f"Unexpected population: {group}")
        keys = sorted(questions)
        docs = [questions[q] for q in keys]
        boot = Clusters(docs, **adjusted)
        summary = {"n": len(docs), "papers": len(set(docs)), "effects": {}}
        for reader in family["readers"]:
            bundle = load(roots[reader] / group / "scores.json")
            if any(r.get("doc", questions[r["qid"]]) != questions[r["qid"]] for r in bundle["rows"]):
                raise ValueError("Mismatched paper IDs in paired reader scores")
            vectors = contrasts(bundle, keys, group)
            summary["effects"][reader] = {
                name: {"adjusted": boot.intervals(vectors[name])[0], **influence(vectors[name], docs)}
                for name in names}
        result["groups"][group] = summary
    return result


def repeated_outputs():
    """Within-method checks. Shared inputs are identified by their full content digest."""
    old_assignments, old_output, _ = A.check_generation("validation")
    new_assignments, new_output, _ = A.check_generation("trained")
    first, second = [load(A.ROOT / group / "generation.json") for group in ("validation", "trained")]
    for key in ("reader", "system", "do_sample", "dtype", "max_new_tokens", "template_special_tokens"):
        if first[key] != second[key]:
            raise ValueError(f"Comparison requires the same reader setting for {key}")
    old_scores, new_scores = [index(load(A.ROOT / group / "scores.json")["rows"])
                              for group in ("validation", "trained")]
    trained = index(r for r in new_assignments if r["dataset"] == "qasper")
    check_ids(trained, old_scores)
    check_ids(trained, A.cohort())
    report = {}
    for method in ("bm25", "zero"):
        original = index((r for r in old_assignments if r["config"] == method), "question_id")
        check_ids(original, trained)
        same, other = [], []
        for q, row in original.items():
            new = trained[q]
            a, b = row["request"], new["requests"][method]
            if row["doc"] != new["doc"] or (a == b) != (row["retrieval_top5"] == new["orders"][method]):
                raise ValueError("Question, context and retrieval assignment disagree")
            before, after = old_output[a], new_output[b]
            fa, fb = [x[q]["scores"][method][-1] for x in (old_scores, new_scores)]
            if a == b and before["prompt_tokens"] != after["prompt_tokens"]:
                raise ValueError("The same input tokenized differently across runs")
            answer_changed = A.answer_for(before) != A.answer_for(after)
            if not answer_changed and fa != fb:
                raise ValueError("Identical answer scored differently within a question")
            (same if a == b else other).append((row["doc"], before["raw"] != after["raw"],
                                                answer_changed, fb - fa))
        groups = {}
        for label, data in (("same_input", same), ("changed_input", other)):
            groups[label] = {"questions": len(data)}
            if data:
                docs, raw, answer, diff = zip(*data)
                groups[label].update({"papers": len(set(docs)), "raw_changed": sum(raw),
                    "answer_changed": sum(answer), "score_changed": sum(d != 0 for d in diff),
                    "mean_absolute_f1_change": round(float(np.mean(np.abs(diff))), 6),
                    "f1_difference": Clusters(docs, **load(CFG)["inference"]).intervals(diff)[0]})
        report[method] = groups
    return report


def render(result):
    group = result["family"]
    lines = ["# 回答效果的稳健性复核", "", "## 两个阅读器、三种对照", "",
             f"同一题先相减，整篇论文重采样 10,000 次。将 5% 的误差概率平均分给本表 {group['tests']} 项比较，"
             f"每项采用 {group['per_contrast_level']*100:.3f}% 的双侧百分位区间。"
             "这项事后 Bonferroni 分析仅为本表提供近似的同时覆盖，不涉及其他表格。", "",
             "| 阅读器 | Answer F1 对照 | 题数 | 差值与校正区间 | 各论文等权 | 逐篇删除的范围 |",
             "|---|---|---:|---:|---:|---:|"]
    for data in group["groups"].values():
        for reader, effects in data["effects"].items():
            for name, effect in effects.items():
                lo, hi = effect["omit_one_paper"]
                lines.append(f"| {NAMES[reader]} | {LABELS[name]} | {data['n']} | {fmt(effect['adjusted'])} | "
                             f"{effect['paper_mean']:+.3f} | [{lo:+.3f}, {hi:+.3f}] |")
    lines += ["", "选段贡献减顺序贡献等于两种中间配置的直接差值。前者使用混合模型选择的段落并按 BM25 排序，"
              "后者使用 BM25 选择的段落并按混合模型排序。等权列先在每篇论文内求均值。"
              "最后一列给出去掉任一篇论文后，按剩余题目计算的最小与最大差值。该范围只描述单篇论文的影响。", "",
              "## 相同输入的重复生成", "",
              "验证实验与新训练模型实验都运行了 Qwen2.5 的两个基线。按题号和方法对齐，按问题与完整输入的哈希分层。"
              "表中变化方向为后一次减前一次，按论文抽样给出未校正的 95% 区间。", "",
              "| 基线 | 输入 | 题数 | 原始输出变化 | 解析答案变化 | F1 变化题数 | F1 绝对变化均值 | F1 差值 |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for method, subsets in result["repeated"].items():
        for key, row in subsets.items():
            if not row["questions"]:
                continue
            label = "相同" if key == "same_input" else "变化"
            lines.append(f"| {method} | {label} | {row['questions']} | {row['raw_changed']} | "
                         f"{row['answer_changed']} | {row['score_changed']} | {row['mean_absolute_f1_change']:.4f} | "
                         f"{fmt(row['f1_difference'], 4)} |")
    lines += ["", "相同输入的重复运行使用同一权重与贪心解码。每批的样本组合和填充宽度可能变化，"
              "设备数值差异也可能改变输出。输入变化行包含检索排序变化。两次结果均保留，未挑选回答或扩大样本量。"]
    return "\n".join(lines) + "\n"


def run(out=OUT):
    result = {"protocol": sha256(SPEC), "family": family_summary(load(SPEC)), "repeated": repeated_outputs()}
    save(out / "summary.json", result)
    write_text(out / "metrics.md", render(result))
    workshop_metrics.run(out)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    run(parser.parse_args().out)
