#!/usr/bin/env python3
"""Build a reproducible, report-ready Evidence Court case pack.

The case descriptions used to be hand-copied from several result files.  This
script keeps only the case selection (the scientific judgment) in code and
recomputes all Top-5 lists and Hit metrics from the frozen outputs.  It writes
both a machine-readable JSON registry and a compact Markdown appendix.

Usage:
  python3 project/scripts/s32_build_evidence_case_pack.py
"""

from __future__ import annotations

import json
import csv
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "project/scripts"))
import lib_cf as L  # noqa: E402


OUT = ROOT / "project/results/error_analysis"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def norm(text: Any) -> str:
    # Match the exact normalization used when S17 builds MMLongBench qids.
    return L.norm(text)


def hit_metrics(order: list[int], gold: list[int]) -> dict[str, Any]:
    gold_set = {int(x) for x in gold}
    first = next((i for i, page in enumerate(order, 1) if int(page) in gold_set), None)
    return {
        "hit1": int(first == 1),
        "hit5": int(first is not None and first <= 5),
        "rr": round(1.0 / first, 6) if first is not None else 0.0,
        "first_relevant_rank": first,
    }


def find_mm_row(result: dict, doc_id: str, question: str) -> dict:
    target = norm(question)
    matches = [
        row for row in result["rows"]
        if row.get("split") == "test"
        and row.get("qid", "").startswith(f"gen_ev::mm::test::{doc_id}::")
        and (target.startswith(row["qid"].rsplit("::", 1)[-1])
             or row["qid"].rsplit("::", 1)[-1].startswith(target))
    ]
    if len(matches) != 1:
        raise RuntimeError(f"MMLB case lookup failed: {doc_id} / {question!r}: {len(matches)}")
    return matches[0]


def find_qasper_row(result: dict, question_id: str) -> dict:
    matches = [row for row in result["rows"] if row.get("qid", "").endswith(f"::{question_id}")]
    if len(matches) != 1:
        raise RuntimeError(f"QASPER case lookup failed: {question_id}: {len(matches)}")
    return matches[0]


def source_row(rows: list[dict], predicate) -> dict:
    matches = [row for row in rows if predicate(row)]
    if len(matches) != 1:
        raise RuntimeError(f"audit case lookup failed: {len(matches)}")
    return matches[0]


def build_case(case_id: str, title: str, dataset: str, question: str, answer: str,
               gold: list[int], rrf: list[int], model: list[int], metrics: dict,
               source: list[str], explanation: str, extra: dict | None = None) -> dict:
    item = {
        "case_id": case_id,
        "title": title,
        "dataset": dataset,
        "question": question,
        "gold_answer": answer,
        "gold_evidence": gold,
        "rrf_top5": rrf[:5],
        "model_top5": model[:5],
        "rrf_metrics": hit_metrics(rrf, gold),
        "model_metrics": hit_metrics(model, gold),
        "source_files": source,
        "explanation": explanation,
    }
    if extra:
        item.update(extra)
    return item


def main() -> None:
    mm_meta = load(ROOT / "project/data_splits/eval_main80.json")
    qasper_meta = load(ROOT / "project/data_splits/eval_qasper_test1241.json")
    mm_result = load(ROOT / "project/results/raw/formal_mixed_mm_eval/reranker_eval.json")
    qasper_result = load(ROOT / "project/results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json")

    def mm_question(doc_id: str, needle: str) -> dict:
        return next(row for row in mm_meta["test"]
                    if row["doc_id"] == doc_id and norm(row["question"]) == norm(needle))

    def q_question(doc_id: str, question_id: str) -> dict:
        return next(row for row in qasper_meta["test"]
                    if row["doc_id"] == doc_id and row["question_id"] == question_id)

    cases = []

    # MMLongBench cases: RRF is recomputed from the frozen corpus because S17
    # stores its metrics but intentionally does not duplicate every baseline list.
    mm_cases = [
        ("EC-01", "长文档中的候选召回失败",
         "ACTIVISIONBLIZZARD_2019_10K.pdf",
         "what is the FY2019 fixed asset turnover ratio for Activision Blizzard?",
         "金标页未进入 RRF 前 20 候选，混合模型 Top-5 也未命中；该例支持候选召回失败的解释，不能用于证明滑窗修复截断。"),
        ("EC-02", "学习型重排序损失 RRF 命中",
         "698bba535087fa9a7f9009e172a7f763.pdf",
         "How many pages does websites address appeared? List all the pages in list format, for example [\"p1\",\"p2\"]",
         "这是真实的反例：在主数据集上，混合训练模型并非所有问题都优于 RRF。"),
    ]
    for case_id, title, doc_id, question, explanation in mm_cases:
        meta = mm_question(doc_id, question)
        row = find_mm_row(mm_result, doc_id, question)
        pages = L.load_pages(str(ROOT / "project/data/pages"), doc_id)
        _, _, rrf = L.retrieve(pages, meta["question"])
        model = row["finetuned_gen_top5"]
        cases.append(build_case(
            case_id, title, "MMLongBench-Doc test", meta["question"], meta["answer"],
            [int(x) for x in row["gold"]], rrf, model, row["metrics"],
            ["project/data_splits/eval_main80.json",
             "project/results/raw/formal_mixed_mm_eval/reranker_eval.json"],
            explanation,
            {"doc_id": doc_id, "document_pages": len(pages)},
        ))

    # QASPER cases: the expanded evaluator uses the mixed checkpoint with the
    # no-answer runtime variant; retain that exact label in the appendix.
    q_cases = [
        ("EC-03", "QASPER 留出测试中的证据排序个案", "qasper_1601.03313",
         "95c3907c5e8f57f239f3b031b1e41f19ff77924a"),
        ("EC-04", "QASPER 留出测试中的重排序退化反例", "qasper_1603.01547",
         "20e2b517fddb0350f5099c39b16c2ca66186d09b"),
    ]
    for case_id, title, doc_id, question_id in q_cases:
        meta = q_question(doc_id, question_id)
        row = find_qasper_row(qasper_result, question_id)
        pages = L.load_pages(str(ROOT / "project/data/qasper_pages"), doc_id)
        _, _, rrf = L.retrieve(pages, meta["question"])
        model = row["finetuned_none_top5"]
        cases.append(build_case(
            case_id, title, "QASPER expanded test", meta["question"], meta["answer"],
            [int(x) for x in row["gold"]], rrf, model, row["metrics"],
            ["project/data_splits/eval_qasper_test1241.json",
             "project/results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json"],
            ("QASPER 训练与此 test 属于同一数据集的留出评测。该单例说明混合模型能将一个证据段排到第一位，不代表总体优势。"
             if case_id == "EC-03" else
             "这是 QASPER 留出测试中的排序反例：六个标注段落中，RRF Top-5 命中一个（第 4 位），混合模型 Top-5 未命中；该结果不能单独证明生成器未利用已检出的证据。"),
            {"doc_id": doc_id, "question_id": question_id},
        ))

    payload = {
        "protocol": "Evidence Court case pack v3; retrieval examples only; all ranking lists recomputed from frozen outputs",
        "n_cases": len(cases),
        "cases": cases,
        "notes": [
            "MMLongBench uses 0-based PDF page indices; QASPER uses official paragraph indices.",
            "EC-03/04 use the expanded QASPER evaluator's finetuned_none runtime variant.",
            "A3 is omitted from the case pack because its swap-validity proxy included unchanged inputs and redundant support; see the report's pilot-validity note.",
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "evidence_court_cases.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# Evidence Court：4 个可复核案例",
        "",
        "本案例包由 `project/scripts/s32_build_evidence_case_pack.py` 从冻结结果自动生成。案例用于定性解释，不替代主指标，也不增加人工标注任务。MMLongBench 的页号、QASPER 的段落号均使用程序内部 0-based evidence 单位。",
        "",
        "## 案例总览",
        "",
        "| ID | 数据集 | 现象 | RRF Hit@1/5 | 模型 Hit@1/5 |",
        "| --- | --- | --- | ---: | ---: |",
    ]
    for c in cases:
        if "rrf_metrics" in c:
            rrf = f"{c['rrf_metrics']['hit1']}/{c['rrf_metrics']['hit5']}"
            mdl = f"{c['model_metrics']['hit1']}/{c['model_metrics']['hit5']}"
        else:
            rrf = "—"
            mdl = "—"
        lines.append(f"| {c['case_id']} | {c['dataset']} | {c['title']} | {rrf} | {mdl} |")

    for c in cases:
        lines += ["", f"## {c['case_id']}：{c['title']}", ""]
        lines.append(f"- 数据集：{c['dataset']}")
        lines.append(f"- 问题：{c['question']}")
        lines.append(f"- 参考答案：`{c['gold_answer']}`")
        if "rrf_metrics" in c:
            lines.append(f"- 金标证据：`{c['gold_evidence']}`")
            lines.append(f"- RRF Top-5：`{c['rrf_top5']}`；Hit@1/Hit@5=`{c['rrf_metrics']['hit1']}/{c['rrf_metrics']['hit5']}`")
            lines.append(f"- 混合训练模型 Top-5：`{c['model_top5']}`；Hit@1/Hit@5=`{c['model_metrics']['hit1']}/{c['model_metrics']['hit5']}`")
            if "document_pages" in c:
                lines.append(f"- 文档页数：`{c['document_pages']}`")
        else:
            lines.append(f"- 原始答案：`{c['original_answer']}`；替换证据答案：`{c['swap_answer']}`")
            lines.append(f"- 替换页/替换字符串：`{c['swap_page']}` / `{c['replacement']}`")
            lines.append(f"- 有效替换代理：`{c['swap_valid_proxy']}`；门控动作：`{c['gate_action']}`")
        lines.append(f"- 解释：{c['explanation']}")
        lines.append(f"- 原始文件：{', '.join(f'`{p}`' for p in c['source_files'])}")

    lines += [
        "",
        "## 统一结论",
        "",
        "这 4 个案例展示候选召回失败、学习型重排序退化，以及 QASPER 留出测试中的证据排序正反例。案例用于解释逐题现象，不承担总体效果或因果结论。",
        "",
        "A3 反事实 pilot 未列为案例：输入有效性复核发现部分替换未改变上下文，另有案例在未修改页面保留原答案，因此不用于支持证据依赖结论。",
    ]
    (OUT / "evidence_court_cases.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"cases": len(cases), "output": str(OUT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
