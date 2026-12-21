#!/usr/bin/env python3
"""Audit historical and paper-disjoint reader runs. Default uses published score vectors."""
import argparse
from collections import Counter
import hashlib
import importlib.util
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from s36_score_answer_quality import extract_answer, score, tier_of
from workshop_common import (CFG, RAW, RESULTS, QASPER, check_ids, index, load,
                             save, sha256, stream, write_text)
from workshop_reader_inputs import ORIGINAL, cohort
from workshop_generate import parse, SYSTEM, MAX_NEW
from workshop_stats import Clusters, fmt

METRICS = Path("configs/answer_metrics_v1.json")
TEST_DIR = Path("data/qasper_official/raw_test")
ROOT = RESULTS / "answers"
REPLICATION = RESULTS / "replication"
SECOND = Path("configs/reader_replication_v1.json")
MATCHED = RAW / "aq_expanded_200_qwen3_e2e/matched_controls/merged"
CACHES = {
    "historical": (ORIGINAL, RAW / "aq_expanded_200/aqx_answers_qwen7b.jsonl"),
    "matched": (MATCHED / "aq_manifest_merged.jsonl", MATCHED / "aq_answers_merged.jsonl"),
}
FIELDS = ("valid", "answered", "refused", "hit5", "lenient", "em", "lenient_multi", "em_multi",
          "f1_first_answered", "f1_multi_answered", "answer_f1")
DID = {"membership": [-.5, -.5, .5, .5], "order": [-.5, .5, -.5, .5],
       "interaction": [1., -1., -1., 1.]}
CELLS = ["bm25", "bm25_by_mixed", "mixed_by_bm25", "mixed"]


def official_data(folder=TEST_DIR):
    cfg = load(METRICS)
    evaluator, dataset = folder / "qasper_evaluator.py", folder / "qasper-test-v0.3.json"
    if sha256(evaluator) != cfg["evaluator_sha256"] or sha256(dataset) != cfg["qasper_test_sha256"]:
        raise ValueError("Expected the unmodified QASPER v0.3 test release and evaluator")
    spec = importlib.util.spec_from_file_location("official_qasper_v03", evaluator)
    evaluator_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluator_module)
    return evaluator_module, evaluator_module.get_answers_and_evidence(load(dataset), text_evidence_only=False)


def check_generation(name, replica=False):
    """Check the full ledger against the shared assignments, including any original prefix."""
    design_folder = ROOT / name
    folder = REPLICATION / name if replica else design_folder
    spec = load(SECOND if replica else CFG)["answer"]
    path = design_folder / "assignments.jsonl"
    design_path, run = design_folder / "design.json", folder / "generation.json"
    design, generation = load(design_path), load(run)
    if (design["requests_sha256"] != generation["requests_sha256"]
            or sha256(path) != design["assignments_sha256"]
            or any(sha256(f) != sig for f, sig in design["inputs"].items())
            or generation["reader"]["revision"] != spec["revision"]
            or generation["reader"]["repo"] != spec["reader"]
            or generation["system"] != SYSTEM or generation["max_new_tokens"] != MAX_NEW
            or generation["do_sample"] or generation["padding"] != "left"
            or generation["dtype"] != "bf16" or not generation["sdpa"]):
        raise ValueError("Reader does not match the locked protocol or request manifest")
    predictions = folder / "predictions.jsonl"
    answers = index(stream(predictions))
    if len(answers) != design["requests"] or generation["requests"] != len(answers):
        raise ValueError("Incomplete set of generated reader requests")
    if "prefix" in generation:
        prefix = generation["prefix"]
        old = prefix["metadata"]
        digest = hashlib.sha256()
        with predictions.open("rb") as f:
            if not 0 < prefix["count"] < len(answers):
                raise ValueError("Invalid prefix size")
            for _ in range(prefix["count"]):
                digest.update(next(f))
        if (digest.hexdigest() != prefix["sha256"] or
                old["scripts"]["workshop_generate.py"] != sha256("configs/provenance/workshop_generate_v1.py.txt")
                or any(old[k] != generation[k] for k in old if k != "scripts")):
            raise ValueError("Resumed run differs from the preserved prefix")
    for row in answers.values():
        answer, reason = parse(row["raw"])
        if (row["gen_answer"] != answer or row["failed"] != bool(reason)
                or row["error"] != reason or row["prompt_tokens"] <= 0 or
                not 0 < row["completion_tokens"] <= MAX_NEW):
            raise ValueError(f"Response parsing mismatch for {row['qid']}")
    paths = [path, predictions, design_path, run]
    if replica:
        paths.append(SECOND)
    return list(stream(path)), answers, paths


def get_inputs(name, replica=False):
    if name in CACHES:
        if replica:
            raise ValueError("The second reader uses the new cohort only")
        path, predictions = CACHES[name]
        assignments = list(stream(path))
        ledger = list(stream(predictions))
        answers = {r["qid"]: r for r in ledger}  # historical retries, last record wins
        check_ids(answers, index(assignments), name)
        for r in assignments:
            r["request"] = r["qid"]
            r["doc"] = r["qid"].split("::")[3]
        paths = [path, predictions]
        extra = len(ledger) - len(answers)
    else:
        assignments, answers, paths = check_generation(name, replica)
        check_ids(answers, (r["request"] for r in assignments), "reader outputs")
        extra = 0
    return assignments, answers, {"extra_attempts": extra, "distinct_requests": len(answers),
           "inputs": {str(p): sha256(p) for p in [QASPER, CFG, METRICS, *paths]}}


def answer_for(record):
    return "" if record.get("failed") else extract_answer(record.get("gen_answer"))


def score_one(prediction, gold, refs, hit5, official):
    answered = int(bool(prediction) and tier_of(prediction) == "answered")
    valid = int(bool(prediction))
    lenient, em = score(gold, "Str", prediction) if answered else (0, 0)
    multi = [score(r["answer"], "Str", prediction) for r in refs] if answered else [(0, 0)]
    f1 = max(official.token_f1_score(prediction, ref["answer"]) for ref in refs)
    first = next(r for r in refs if r["type"] != "none")
    return [valid, answered, valid-answered, hit5, lenient, em,
            max(x[0] for x in multi), max(x[1] for x in multi),
            official.token_f1_score(prediction, first["answer"]) if answered else 0.0,
            f1 if answered else 0.0, f1]


def score_inputs(name, official, refs, replica=False):
    """Produce a compact, independently re-aggregatable matrix without reference text."""
    assignments, answers, provenance = get_inputs(name, replica)
    questions = index(load(QASPER)["test"], "question_id")
    expected = set(cohort() if name not in CACHES else
                   [r["question_id"] for r in stream(ORIGINAL) if r["config"] == "mixed"])
    methods = list(dict.fromkeys(r["config"] for r in assignments))
    required = set(x for pair in load(METRICS)["contrasts"][name] for x in pair)
    check_ids(methods, required, name)
    items, predicted = {}, {k: {} for k in methods}
    for r in assignments:
        qid, method = r["question_id"], r["config"]
        q, references = questions[qid], refs[qid]
        if (r["doc"] != q["doc_id"] or r.get("question", q["question"]) != q["question"]
                or r.get("answer", q["answer"]) != q["answer"]
                or set(r.get("gold_pages", q["evidence_pages"])) != set(q["evidence_pages"])):
            raise ValueError(f"Reference mismatch for {qid}")
        pred = answer_for(answers[r["request"]])
        if qid in predicted[method]:
            raise ValueError(f"Duplicate assignment for {qid}/{method}")
        predicted[method][qid] = {"answer": pred, "evidence": []}
        hit = None if method == "direct" else int(
            bool(set(r["retrieval_top5"][:5]) & set(q["evidence_pages"])))
        row = items.setdefault(qid, {"qid": qid, "doc": r["doc"], "references": len(references),
                                     "disputed": any(a["type"] == "none" for a in references),
                                     "first_type": next(a["type"] for a in references if a["type"] != "none"),
                                     "scores": {}})
        row["scores"][method] = score_one(pred, q["answer"], references, hit, official)
    ordered = sorted(expected)
    for method in methods:
        check_ids(predicted[method], expected, method)
        checked = official.evaluate({q: refs[q] for q in ordered}, predicted[method])
        mean = np.mean([items[q]["scores"][method][-1] for q in ordered])
        if checked["Missing predictions"] or abs(mean - checked["Answer F1"]) > 1e-10:
            raise ValueError(f"Official evaluator discrepancy for {method}")
    return {"cohort": name, "fields": FIELDS, "methods": methods, "provenance": provenance,
            "rows": [items[q] for q in ordered]}


def coefficient_effects(arrays):
    """Both sequential paths receive weight 1/2. Positive deltas favor mixed."""
    values = [arrays[k] for k in CELLS]
    effects = {k: sum(w * v for w, v in zip(weights, values)) for k, weights in DID.items()}
    if not np.allclose(effects["membership"] + effects["order"], values[3] - values[0], atol=1e-12):
        raise ValueError("Attribution identity violated")
    return effects


def transition_summary(left, right):
    hit, f1, binary = (FIELDS.index(k) for k in ("hit5", "answer_f1", "lenient"))
    groups = {}
    for before, after in [(0, 1), (1, 0), (1, 1), (0, 0)]:
        mask = (right[:, hit] == before) & (left[:, hit] == after)
        if not mask.any():
            continue
        groups[f"{before}_to_{after}"] = {
            "n": int(mask.sum()),
            "mean_f1_before_after": [float(a[mask, f1].mean().round(6)) for a in (right, left)],
            "lenient_count_before_after": [int(a[mask, binary].sum()) for a in (right, left)],
            "contribution_to_overall_f1": round(float((left[mask, f1] - right[mask, f1]).sum()/len(mask)), 6)}
    return groups


def summarize(bundle):
    name, rows, methods = bundle["cohort"], bundle["rows"], bundle["methods"]
    if tuple(bundle["fields"]) != FIELDS:
        raise ValueError("Unexpected score schema")
    index(rows)
    docs = [r["doc"] for r in rows]
    settings = load(CFG)["inference"]
    bootstrap = Clusters(docs, **settings)
    matrices = {k: np.asarray([r["scores"][k] for r in rows], dtype=float) for k in methods}
    summary = {"cohort": name, "n": len(rows), "papers": len(set(docs)),
               "multi_reference": sum(r["references"] > 1 for r in rows),
               "mixed_answerability": sum(r["disputed"] for r in rows),
               "first_type": dict(Counter(r["first_type"] for r in rows)),
               "scores": {}, "paired": {}, "transition": {}, "inference": settings}
    comparisons = load(METRICS)["contrasts"][name]
    for method, arr in matrices.items():
        valid = [i for i, k in enumerate(FIELDS) if not (method == "direct" and k == "hit5")]
        if arr.shape != (len(rows), len(FIELDS)) or not np.all((0 <= arr[:, valid]) & (arr[:, valid] <= 1)):
            raise ValueError("Unexpected score matrix")
        summary["scores"][method] = {
            "means": {FIELDS[i]: float(arr[:, i].mean().round(6)) for i in valid},
            "counts": {FIELDS[i]: int(arr[:, i].sum()) for i in valid if "f1" not in FIELDS[i]},
            "answer_f1_ci": bootstrap.intervals(arr[:, -1])[0]}
    for left, right in comparisons:
        a, b = matrices[left], matrices[right]
        key = f"{left} - {right}"
        valid = [i for i, k in enumerate(FIELDS) if not ("direct" in (left, right) and k == "hit5")]
        summary["paired"][key] = dict(zip([FIELDS[i] for i in valid], bootstrap.intervals((a-b)[:, valid])))
        if "direct" not in (left, right):
            summary["transition"][key] = transition_summary(a, b)
    if set(CELLS) <= set(methods):
        effects = coefficient_effects(matrices)
        summary["decomposition"] = {k: dict(zip(FIELDS, bootstrap.intervals(v))) for k, v in effects.items()}
        if any(np.any(effects[k][:, FIELDS.index("hit5")]) for k in ("order", "interaction")):
            raise ValueError("Reordering changed the retrieved set")
    # Pre-existing selection disagreement and first answer type are descriptive strata.
    strata = {"agreed_answerable": [not r["disputed"] for r in rows],
              "disputed": [r["disputed"] for r in rows]}
    strata.update({t: [r["first_type"] == t for r in rows] for t in sorted(summary["first_type"])})
    summary["sensitivity"] = {}
    for key, mask in strata.items():
        if not any(mask):
            continue
        diff = (matrices["mixed"] - matrices["bm25"])[mask, -1]
        selected = np.asarray(docs)[mask]
        summary["sensitivity"][key] = {"n": len(diff), "papers": len(set(selected)),
            "mixed_minus_bm25_f1": Clusters(selected, **settings).intervals(diff)[0]}
    return summary


def render(summary):
    title = {"historical": "原始五配置", "matched": "同环境补充对照",
             "validation": "按论文隔离的新增六配置验证"}
    lines = [f"# {title[summary['cohort']]}的答案评测", "",
             f"阅读器为 {summary['reader']}。" if "reader" in summary else "使用已归档的原始输出。",
             f"涉及 {summary['n']} 题、{summary['papers']} 篇论文。"
             f"{summary['multi_reference']} 题有多个参考答案，{summary['mixed_answerability']} 题的标注者对能否回答存在分歧。",
             "", "## 全部请求", "",
             "| 方法 | 有效 | 作答 | Hit@5 | 单参考 EM | 单参考宽松 | 多参考 EM | 多参考宽松 | 官方 Answer F1 |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for method, scores in summary["scores"].items():
        m, c = scores["means"], scores["counts"]
        fields = ["hit5", "em", "lenient", "em_multi", "lenient_multi", "answer_f1"]
        values = [f"{m[k]:.4f}" if k in m else "—" for k in fields]
        lines.append(f"| {method} | {c['valid']} | {c['answered']} | " + " | ".join(values) + " |")
    lines.extend(["", "## 配对差值和 95% 区间", "",
                  "| 比较 | Hit@5 | 单参考宽松 | 官方 Answer F1 |",
                  "|---|---:|---:|---:|"])
    for key, delta in summary["paired"].items():
        hit = fmt(delta["hit5"]) if "hit5" in delta else "—"
        lines.append(f"| {key} | {hit} | {fmt(delta['lenient'])} | {fmt(delta['answer_f1'])} |")
    lines += ["", "## 分开考察参考答案数和评分方式", "",
              "此表将拒答和失败均计零。只改变参考答案数量或评分方式。", "",
              "| 方法 | 单参考宽松 | 多参考宽松 | 单参考词元 F1 | 多参考词元 F1 |",
              "|---|---:|---:|---:|---:|"]
    for method, scores in summary["scores"].items():
        fields = ("lenient", "lenient_multi", "f1_first_answered", "f1_multi_answered")
        lines.append(f"| {method} | " + " | ".join(f"{scores['means'][k]:.4f}" for k in fields) + " |")
    if "decomposition" in summary:
        lines.extend(["", "## 交叉呈现顺序对照", "",
                      "对同一组段落只改变展示顺序。选段和顺序两个效应分别取两条变更路径的均值，两者之和等于原混合模型与 BM25 的总差。"
                      "交互项单列。选段变化还可能改变上下文总长度。", "",
                      "| 对比项 | 官方 Answer F1 差值 | 作答率差值 |", "|---|---:|---:|"])
        for key, delta in summary["decomposition"].items():
            lines.append(f"| {key} | {fmt(delta['answer_f1'])} | {fmt(delta['answered'])} |")
    lines.extend(["", "## 从 BM25 切换至原混合模型", "",
                  "| Hit@5 的变化 | 题数 | BM25 F1 | 原混合模型 F1 | 宽松命中数变化 | 对总体 F1 差的贡献 |",
                  "|---|---:|---:|---:|---:|---:|"])
    for key, group in summary["transition"]["mixed - bm25"].items():
        b, a = group["mean_f1_before_after"]
        c, d = group["lenient_count_before_after"]
        lines.append(f"| {key.replace('_to_', ' → ')} | {group['n']} | {b:.4f} | {a:.4f} | {c} → {d} | "
                     f"{group['contribution_to_overall_f1']:+.4f} |")
    lines += ["", "按题配对，有放回抽取整篇论文 10,000 次，每次按所抽论文包含的全部题目计算均值。报告百分位区间。"
              "各行均为单项区间，分组只描述共同变化。官方 Answer F1 使用 v0.3 评分器，在全部参考答案上取最高重叠分。"
              "EM、宽松命中和作答采用 S36 的规则。失败保留在分母，全文输入不计算 Hit@5。",
              "这些数据来自官方测试集的筛选子集。回答得分不等于语义正确率或证据可信度。"]
    return "\n".join(lines) + "\n"


def recompute(name, dest, official=None, references=None, replica=False):
    root = REPLICATION if replica else ROOT
    if official is not None:
        bundle = score_inputs(name, official, references, replica)
        save(dest / "scores.json", bundle, compact=True)
    else:
        bundle = load(root / name / "scores.json")
        for p, expected in bundle["provenance"]["inputs"].items():
            if sha256(p) != expected:
                raise ValueError(f"Score vector input changed: {p}")
    if bundle["cohort"] != name:
        raise ValueError("Score vector belongs to a different cohort")
    result = summarize(bundle)
    if name == "validation":
        result["reader"] = load(root / name / "generation.json")["reader"]["repo"]
    save(dest / "summary.json", result)
    write_text(dest / "metrics.md", render(result))
    print(name, result["n"], result["paired"]["mixed - bm25"]["answer_f1"], flush=True)
    return bundle


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cohort", nargs="+", choices=load(METRICS)["contrasts"])
    ap.add_argument("--score", action="store_true", help="Recompute score vectors using the official evaluator")
    ap.add_argument("--qasper", type=Path, default=TEST_DIR)
    ap.add_argument("--out", type=Path, default=ROOT)
    args = ap.parse_args()
    official, references = official_data(args.qasper) if args.score else (None, None)
    for name in args.cohort or list(load(METRICS)["contrasts"]):
        recompute(name, args.out / name, official, references)


if __name__ == "__main__":
    main()
