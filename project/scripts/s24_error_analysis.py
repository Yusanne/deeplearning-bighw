#!/usr/bin/env python3
"""S24: reproducible automatic error analysis for CiteFaith.

The analysis is intentionally retrieval-centric: it does not invent answer
correctness labels.  It uses the frozen evidence pages as the reference and
reports where each ranker places them.  It also records answer-slot refusal,
document length, evidence multiplicity, and page length as diagnostic strata.

Usage:
  python3 project/scripts/s24_error_analysis.py

Outputs:
  project/results/error_analysis/error_analysis.json
  project/results/error_analysis/error_analysis.md
  project/results/error_analysis/error_cases.csv
"""

from __future__ import annotations

import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def qnorm(text: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(text or "").lower())


def pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def refusal(text: Any) -> bool:
    s = str(text or "").lower()
    return (not s.strip()) or any(
        marker in s
        for marker in ("insufficient", "not enough information", "无法确定", "信息不足")
    )


def rank_in_top5(top5: list[Any], gold: list[Any]) -> int | None:
    gold_set = {str(x) for x in gold}
    for i, page in enumerate(top5, start=1):
        if str(page) in gold_set:
            return i
    return None


def rank_bucket(rank: int | None) -> str:
    if rank == 1:
        return "rank-1"
    if rank is not None:
        return "rank-2-5"
    return "miss-top5"


def bin_document_pages(n: int) -> str:
    if n <= 20:
        return "short (≤20)"
    if n <= 100:
        return "medium (21–100)"
    return "long (>100)"


def bin_evidence_count(n: int) -> str:
    if n <= 1:
        return "single"
    if n <= 4:
        return "2–4"
    return "≥5"


def bin_chars(n: float) -> str:
    if n <= 1000:
        return "short (≤1k chars)"
    if n <= 3000:
        return "medium (1k–3k)"
    return "long (>3k)"


def metadata_maps() -> tuple[dict[tuple[str, str, str], dict], dict[tuple[str, str, str], dict]]:
    """Return MMLB and QASPER metadata keyed by (split, document, question/id)."""
    mmlb: dict[tuple[str, str, str], dict] = {}
    main = load(ROOT / "project/data_splits/eval_main80.json")
    for split in ("dev", "test"):
        for row in main[split]:
            mmlb[(split, row["doc_id"], qnorm(row["question"]))] = row

    qasper: dict[tuple[str, str, str], dict] = {}
    for path in (
        ROOT / "project/data_splits/eval_qasper40.json",
        ROOT / "project/data_splits/eval_qasper_test1241.json",
    ):
        data = load(path)
        for split in ("dev", "test"):
            for row in data.get(split, []):
                qasper[(split, row["doc_id"], row["question_id"])] = row
    return mmlb, qasper


def page_stats(meta: dict, pages_dir: Path) -> dict[str, Any]:
    doc_id = meta["doc_id"]
    path = pages_dir / f"{doc_id}.json"
    if not path.exists():
        return {
            "document_pages": None,
            "document_pages_bin": "unknown",
            "gold_page_chars_mean": None,
            "gold_page_chars_max": None,
            "gold_page_chars_bin": "unknown",
        }
    pages = load(path)
    page_map = {int(k): str(v) for k, v in pages.items()}
    lengths = [len(page_map.get(int(p), "")) for p in meta.get("evidence_pages", [])]
    mean_len = sum(lengths) / len(lengths) if lengths else 0
    max_len = max(lengths) if lengths else 0
    return {
        "document_pages": len(page_map),
        "document_pages_bin": bin_document_pages(len(page_map)),
        "gold_page_chars_mean": round(mean_len, 1),
        "gold_page_chars_max": max_len,
        "gold_page_chars_bin": bin_chars(max_len),
    }


def parse_mmlb_key(row: dict) -> tuple[str, str, str]:
    prefix = f"gen_ev::mm::{row['split']}::"
    rest = row["qid"][len(prefix) :]
    doc_id, question = rest.split("::", 1)
    return row["split"], doc_id, qnorm(question)


def parse_qasper_key(row: dict) -> tuple[str, str, str]:
    prefix = f"gen_ev::qasper::{row['split']}::"
    rest = row["qid"][len(prefix) :]
    doc_id, question_id = rest.split("::", 1)
    return row["split"], doc_id, question_id


def add_common_fields(out: dict, meta: dict, pages_dir: Path) -> None:
    stats = page_stats(meta, pages_dir)
    out.update(
        {
            "doc_id": meta["doc_id"],
            "doc_type": meta.get("doc_type", ""),
            "answer_format": meta.get("answer_format", ""),
            "src_modality": meta.get("src_modality", ""),
            "gold_src": meta.get("gold_src", meta.get("evidence_sources", [""])[0]),
            "question": meta.get("question", ""),
            "gold_answer": meta.get("answer", ""),
            "gold_page_count": len(meta.get("evidence_pages", [])),
            "evidence_count_bin": bin_evidence_count(len(meta.get("evidence_pages", []))),
            **stats,
        }
    )


def build_rows(eval_path: Path, meta_map: dict, pages_dir: Path, method: str, dataset_label: str) -> list[dict]:
    data = load(eval_path)
    rows = []
    for row in data.get("rows", []):
        key = parse_mmlb_key(row) if dataset_label == "MMLongBench-Doc" else parse_qasper_key(row)
        meta = meta_map.get(key)
        if meta is None and dataset_label == "MMLongBench-Doc":
            # S17 intentionally truncates the normalized MMLB question to 40
            # characters when creating qid.  Resolve that stable prefix here.
            split, doc_id, question_prefix = key
            candidates = [
                value
                for (s, d, question), value in meta_map.items()
                if s == split and d == doc_id
                and (question.startswith(question_prefix) or question_prefix.startswith(question))
            ]
            if len(candidates) == 1:
                meta = candidates[0]
        if meta is None:
            continue
        top5 = row.get(f"{method}_top5", [])
        rank = rank_in_top5(top5, row.get("gold", []))
        item = {
            "split": row["split"],
            "dataset": dataset_label,
            "qid": row["qid"],
            "method": method,
            "gold_pages": row.get("gold", []),
            "top5": top5,
            "rank_in_top5": rank,
            "rank_bucket": rank_bucket(rank),
            "hit1": int(rank == 1),
            "hit5": int(rank is not None),
            "generated_answer": row.get("generated_answer", ""),
            "generated_answer_refusal": refusal(row.get("generated_answer", "")),
        }
        add_common_fields(item, meta, pages_dir)
        rows.append(item)
    return rows


def build_expanded(eval_path: Path, meta_map: dict, pages_dir: Path) -> list[dict]:
    data = load(eval_path)
    rows = []
    for row in data.get("rows", []):
        key = parse_qasper_key(row)
        meta = meta_map.get(key)
        if meta is None:
            continue
        method = "finetuned_none"
        top5 = row.get(f"{method}_top5", [])
        rank = rank_in_top5(top5, row.get("gold", []))
        item = {
            "split": row["split"],
            "dataset": "QASPER-test-expanded",
            "qid": row["qid"],
            "method": method,
            "gold_pages": row.get("gold", []),
            "top5": top5,
            "rank_in_top5": rank,
            "rank_bucket": rank_bucket(rank),
            "hit1": int(rank == 1),
            "hit5": int(rank is not None),
            "generated_answer": "",
            "generated_answer_refusal": False,
        }
        add_common_fields(item, meta, pages_dir)
        rows.append(item)
    return rows


def grouped(rows: list[dict], field: str) -> list[dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        groups[str(row.get(field, "unknown"))].append(row)
    out = []
    for name, group in sorted(groups.items()):
        out.append(
            {
                "group": name,
                "n": len(group),
                "hit1": round(sum(r["hit1"] for r in group) / len(group), 4),
                "hit5": round(sum(r["hit5"] for r in group) / len(group), 4),
            }
        )
    return out


def compare_model_vs_rrf(eval_path: Path, dataset_label: str) -> dict[str, Any]:
    data = load(eval_path)
    result = {}
    for split in ("dev", "test"):
        subset = [r for r in data.get("rows", []) if r["split"] == split]
        if not subset:
            continue
        counts = Counter()
        examples = []
        for row in subset:
            model_metrics = row["metrics"]["finetuned_gen"]
            rrf_metrics = row["metrics"]["rrf"]
            # S17 stores RRF metrics but not its full top-5 list.  Compare the
            # observable Hit@1/Hit@5 outcomes rather than inventing a rank.
            if model_metrics[0] > rrf_metrics[0]:
                counts["model_recovers_top1"] += 1
            elif model_metrics[0] < rrf_metrics[0]:
                counts["model_loses_top1"] += 1
            elif model_metrics[1] > rrf_metrics[1]:
                counts["model_recovers_top5"] += 1
            elif model_metrics[1] < rrf_metrics[1]:
                counts["model_loses_top5"] += 1
            else:
                counts["same_hit1_hit5"] += 1
            if model_metrics[1] == 0 and rrf_metrics[1] == 1:
                examples.append(
                    {
                        "qid": row["qid"],
                        "gold": row.get("gold", []),
                        "model_top5": row.get("finetuned_gen_top5", []),
                        "kind": "model_loses_rrf_hit5",
                    }
                )
        result[split] = {"n": len(subset), "counts": dict(counts), "model_loses_rrf_examples": examples[:10]}
    return result


def build_report(all_rows: list[dict], comparisons: dict[str, Any], out_dir: Path) -> None:
    grouped_summary = []
    for dataset in sorted({r["dataset"] for r in all_rows}):
        for split in ("dev", "test"):
            rows = [r for r in all_rows if r["dataset"] == dataset and r["split"] == split]
            if not rows:
                continue
            grouped_summary.append(
                {
                    "dataset": dataset,
                    "split": split,
                    "n": len(rows),
                    "rank1": sum(r["rank_bucket"] == "rank-1" for r in rows),
                    "rank2_5": sum(r["rank_bucket"] == "rank-2-5" for r in rows),
                    "miss_top5": sum(r["rank_bucket"] == "miss-top5" for r in rows),
                    "refusal_n": sum(r["generated_answer_refusal"] for r in rows),
                }
            )

    by_dataset = {}
    for dataset in sorted({r["dataset"] for r in all_rows}):
        rows = [r for r in all_rows if r["dataset"] == dataset]
        by_dataset[dataset] = {
            "n": len(rows),
            "rank_breakdown": dict(Counter(r["rank_bucket"] for r in rows)),
            "by_document_length": grouped(rows, "document_pages_bin"),
            "by_evidence_count": grouped(rows, "evidence_count_bin"),
            "by_gold_page_length": grouped(rows, "gold_page_chars_bin"),
            "generated_answer_refusal_n": sum(r["generated_answer_refusal"] for r in rows),
        }

    payload = {
        "protocol": "S24 automatic retrieval error analysis",
        "datasets": by_dataset,
        "split_summary": grouped_summary,
        "model_vs_rrf": comparisons,
        "n_rows": len(all_rows),
    }
    (out_dir / "error_analysis.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    with (out_dir / "error_cases.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = [
            "dataset", "split", "qid", "doc_id", "question", "gold_answer", "gold_pages",
            "top5", "rank_bucket", "document_pages", "document_pages_bin", "gold_page_count",
            "gold_page_chars_max", "gold_page_chars_bin", "generated_answer", "gold_src",
        ]
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in all_rows:
            csv_row = {**row, "gold_pages": json.dumps(row["gold_pages"]), "top5": json.dumps(row["top5"])}
            csv_row = {
                key: (str(value).replace("\r", " ").replace("\n", " ").strip() if value is not None else "")
                for key, value in csv_row.items()
            }
            writer.writerow(csv_row)

    lines = [
        "# CiteFaith 自动误差分析（S24）",
        "",
        "本报告使用冻结 evidence pages 作为检索参考，不额外制造人工正确性标签。`rank-1` 表示证据页排第一，`rank-2-5` 表示进入 Top-5 但未排第一，`miss-top5` 表示未进入 Top-5。QASPER 的“页”实际是官方段落单位。",
        "",
        "## 1. 总体错误结构",
        "",
        "| 数据集 | split | n | Rank-1 | Rank-2–5 | Top-5 miss | 生成答案拒答 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for s in grouped_summary:
        lines.append(
            f"| {s['dataset']} | {s['split']} | {s['n']} | {s['rank1']} ({pct(s['rank1']/s['n'])}) | "
            f"{s['rank2_5']} ({pct(s['rank2_5']/s['n'])}) | {s['miss_top5']} ({pct(s['miss_top5']/s['n'])}) | "
            f"{s['refusal_n']} ({pct(s['refusal_n']/s['n'])}) |"
        )

    lines += ["", "## 2. 分层结果", "", "分层指标是主模型 `finetuned_gen`（扩展 QASPER 使用 `finetuned_none`）。"]
    for dataset, data in by_dataset.items():
        lines += ["", f"### {dataset}", "", "| 分层 | n | Hit@1 | Hit@5 |", "| --- | ---: | ---: | ---: |"]
        for label, key in (("文档长度", "by_document_length"), ("证据数量", "by_evidence_count"), ("金标页长度", "by_gold_page_length")):
            for item in data[key]:
                lines.append(f"| {label}：{item['group']} | {item['n']} | {item['hit1']:.3f} | {item['hit5']:.3f} |")

    lines += ["", "## 3. 监督模型相对 RRF 的逐题变化", ""]
    for dataset, data in comparisons.items():
        lines += [f"### {dataset}", "", "| split | n | 分类计数 |", "| --- | ---: | --- |"]
        for split, item in data.items():
            counts = "；".join(f"{k}={v}" for k, v in item["counts"].items())
            lines.append(f"| {split} | {item['n']} | {counts} |")

    lines += [
        "",
        "## 4. 初步结论与论文写法",
        "",
        "1. 错误首先要区分为“证据未进入 Top-5”和“证据进入 Top-5 但排序不够靠前”，不能把两类错误都称为模型不会回答。",
        "2. MMLongBench 与 QASPER 的证据单位不同，分层结果只能在各自数据集内部解释；不能把 QASPER 段落长度直接等同于 PDF 页面长度。",
        "3. 扩展 QASPER 的主要价值是降低总体估计方差；固定切片适合展示答案槽协议和跨数据集迁移，二者不能合并成一个总分。",
        "4. 生成答案拒答率只反映答案槽/生成侧行为，不等于证据检索失败率；论文中应把它作为诊断变量单独报告。",
        "5. 下一步优先抽取 Top-5 miss 中由 RRF 命中、但微调模型丢失的案例，以及长文档/多证据子组中的失败案例，做 3–5 个定性案例即可。",
    ]
    (out_dir / "error_analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    out_dir = ROOT / "project/results/error_analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    mmlb_meta, qasper_meta = metadata_maps()
    all_rows = []
    all_rows.extend(
        build_rows(
            ROOT / "project/results/raw/formal_mixed_mm_eval/reranker_eval.json",
            mmlb_meta,
            ROOT / "project/data/pages",
            "finetuned_gen",
            "MMLongBench-Doc",
        )
    )
    all_rows.extend(
        build_rows(
            ROOT / "project/results/raw/formal_mixed_qasper_eval/reranker_eval.json",
            qasper_meta,
            ROOT / "project/data/qasper_pages",
            "finetuned_gen",
            "QASPER-fixed",
        )
    )
    all_rows.extend(
        build_expanded(
            ROOT / "project/results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json",
            qasper_meta,
            ROOT / "project/data/qasper_pages",
        )
    )
    comparisons = {
        "MMLongBench-Doc": compare_model_vs_rrf(
            ROOT / "project/results/raw/formal_mixed_mm_eval/reranker_eval.json", "MMLongBench-Doc"
        ),
        "QASPER-fixed": compare_model_vs_rrf(
            ROOT / "project/results/raw/formal_mixed_qasper_eval/reranker_eval.json", "QASPER-fixed"
        ),
    }
    build_report(all_rows, comparisons, out_dir)
    print(json.dumps({"rows": len(all_rows), "out_dir": str(out_dir)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
