#!/usr/bin/env python3
"""Reclassify saved unanswerable-set outputs without making API calls."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from answer_labels import classify_answer


def main(outdir):
    outdir = Path(outdir)
    json_path = outdir / "unanswerable_risk.json"
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    rows = payload["rows"]
    valid = [row for row in rows if not row.get("api_error")]
    counts = {name: 0 for name in (
        "literal_refusal", "substantive_refusal", "concrete_nonrefusal_output", "empty")}
    for row in rows:
        category = classify_answer(row.get("answer", ""))
        row["category"] = category
        row["literal_refusal"] = category == "literal_refusal"
        row["substantive_refusal"] = category in {"literal_refusal", "substantive_refusal"}
        row["concrete_nonrefusal_output"] = category == "concrete_nonrefusal_output"
        row.pop("unsupported_answer", None)
        if not row.get("api_error"):
            counts[category] += 1

    n = max(len(valid), 1)
    summary = payload["summary"]
    summary["literal_refusal_rate"] = round(counts["literal_refusal"] / n, 4)
    summary["substantive_refusal_rate"] = round(
        (counts["literal_refusal"] + counts["substantive_refusal"]) / n, 4)
    summary["concrete_nonrefusal_output_rate"] = round(
        counts["concrete_nonrefusal_output"] / n, 4)
    summary.pop("unsupported_answer_rate", None)
    summary["malformed_or_empty_rate"] = round(counts["empty"] / n, 4)
    summary["category_counts"] = {
        "literal_refusal": counts["literal_refusal"],
        "substantive_refusal": counts["substantive_refusal"],
        "concrete_nonrefusal_output": counts["concrete_nonrefusal_output"],
        "malformed_or_empty": counts["empty"],
    }
    summary["interpretation"] = (
        "Keyword-based response-form diagnostic only; concrete non-refusal outputs "
        "have not been manually checked for factual support."
    )
    payload["classification_protocol"] = "answer_labels.py; response-form labels do not verify factual support"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md = [
        "# 不可回答题风险分析", "",
        "这是生成侧的关键词分类诊断，不是对事实支持性的人工判断，也不等同于完整 risk–coverage 曲线。", "",
        "| 指标 | 数值 |", "| --- | ---: |",
        f"| 请求题数 | {summary['n_requested']} |",
        f"| 有页面题数 | {summary['n_with_pages']} |",
        f"| API 成功 | {summary['n_api_success']} |",
        f"| API 失败 | {summary['n_api_error']} |",
        f"| 字面拒答率 | {summary['literal_refusal_rate']:.4f} |",
        f"| 实质弃答率 | {summary['substantive_refusal_rate']:.4f} |",
        f"| 具体非拒答输出率（关键词分类） | {summary['concrete_nonrefusal_output_rate']:.4f} |",
        f"| 空/无效输出率 | {summary['malformed_or_empty_rate']:.4f} |", "",
        "## 逐题结果", "",
        "| # | 文档 | 问题 | RRF Top-5 | 输出 | 分类 |",
        "| ---: | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        question = " ".join(str(row.get("question", "")).split())
        answer = " ".join(str(row.get("answer") or "API_ERROR").split())
        md.append(f"| {row['index']} | `{row['doc_id']}` | {question} | "
                  f"`{row.get('retrieved_pages', [])}` | {answer[:120]} | {row['category']} |")
    (outdir / "unanswerable_risk.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: s44_relabel_cached_unanswerable.py OUTPUT_DIR")
    main(sys.argv[1])
