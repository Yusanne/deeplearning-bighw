#!/usr/bin/env python3
"""Build the paper-facing result table from frozen JSON artifacts.

This intentionally does not hand-type metrics.  It joins the point estimates
from evaluation JSON files with the matching bootstrap files and emits both a
CSV (for editing) and Markdown (for the report).
"""
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def metric_map(path, split, method):
    d = load(path)
    return d["metrics"][split][method]


def ci_map(path, split, method):
    d = load(path)
    return d["splits"][split]["absolute"][method]


def add(rows, dataset, split, n, method, eval_path, ci_path, metric_method,
        note=""):
    point = metric_map(eval_path, split, metric_method)
    interval = ci_map(ci_path, split, metric_method)
    rows.append({
        "dataset": dataset,
        "split": split,
        "n": point.get("n", n),
        "method": method,
        "hit1": point["hit1"],
        "hit1_ci95": json.dumps(interval["hit1"]["ci95"], ensure_ascii=False),
        "hit5": point["hit5"],
        "hit5_ci95": json.dumps(interval["hit5"]["ci95"], ensure_ascii=False),
        "mrr": point["mrr"],
        "mrr_ci95": json.dumps(interval["mrr"]["ci95"], ensure_ascii=False),
        "note": note,
    })


def main():
    rows = []
    mm_eval = "results/raw/formal_mixed_mm_eval/reranker_eval.json"
    mm_ci = "results/raw/formal_mixed_mm_eval/bootstrap_ci.json"
    mm_q_eval = "results/raw/formal_qasper_mm_eval/reranker_eval.json"
    mm_q_ci = "results/raw/formal_qasper_mm_eval/bootstrap_ci.json"
    mm_dense_eval = "results/raw/dense_mm_eval/dense_rerank.json"
    mm_dense_ci = "results/raw/dense_mm_eval/bootstrap_ci.json"
    mm_dense_bge_eval = "results/raw/dense_bge_mm_eval/dense_rerank.json"
    mm_dense_bge_ci = "results/raw/dense_bge_mm_eval/bootstrap_ci.json"
    mm_zs_eval = "results/raw/zeroshot_current_mm/zeroshot_rerank.json"
    mm_zs_ci = "results/raw/zeroshot_current_mm/bootstrap_ci.json"
    mm_bge_eval = "results/raw/bge_reranker_mm/zeroshot_rerank.json"
    mm_bge_ci = "results/raw/bge_reranker_mm/bootstrap_ci.json"
    q_eval = "results/raw/formal_mixed_qasper_eval/reranker_eval.json"
    q_ci = "results/raw/formal_mixed_qasper_eval/bootstrap_ci.json"
    q_q_eval = "results/raw/formal_qasper_qasper_eval/reranker_eval.json"
    q_q_ci = "results/raw/formal_qasper_qasper_eval/bootstrap_ci.json"
    q_dense_eval = "results/raw/dense_qasper_eval/dense_rerank.json"
    q_dense_ci = "results/raw/dense_qasper_eval/bootstrap_ci.json"
    q_dense_bge_eval = "results/raw/dense_bge_qasper_eval/dense_rerank.json"
    q_dense_bge_ci = "results/raw/dense_bge_qasper_eval/bootstrap_ci.json"
    q_zs_eval = "results/raw/zeroshot_current_qasper/zeroshot_rerank.json"
    q_zs_ci = "results/raw/zeroshot_current_qasper/bootstrap_ci.json"
    qx_eval = "results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json"
    qx_ci = "results/raw/formal_mixed_qasper_test1241_eval/bootstrap_ci.json"
    qx_zs_eval = "results/raw/zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json"
    qx_zs_ci = "results/raw/zeroshot_current_qasper_test1241/bootstrap_ci.json"
    qx_bge_eval = "results/raw/bge_reranker_qasper_test1241/expanded_zeroshot_rerank.json"
    qx_bge_ci = "results/raw/bge_reranker_qasper_test1241/bootstrap_ci.json"
    mm_qwen3_eval = "results/raw/qwen3_reranker_mm/expanded_zeroshot_rerank.json"
    mm_qwen3_ci = "results/raw/qwen3_reranker_mm/bootstrap_ci.json"
    qx_qwen3_eval = "results/raw/qwen3_reranker_qasper_test1241/expanded_zeroshot_rerank.json"
    qx_qwen3_ci = "results/raw/qwen3_reranker_qasper_test1241/bootstrap_ci.json"

    for method, source, ci, key, note in [
        ("BM25", mm_eval, mm_ci, "bm25", "page-level; no answer slot"),
        ("Dense MiniLM", mm_dense_eval, mm_dense_ci, "dense", "all-MiniLM-L6-v2; page-level; no answer slot"),
        ("Dense BGE-M3 (2024)", mm_dense_bge_eval, mm_dense_bge_ci, "dense", "BAAI/bge-m3; page-level; no answer slot"),
        ("RRF (BM25+TF-IDF)", mm_eval, mm_ci, "rrf", "page-level; no answer slot"),
        ("Zero-shot Cross-Encoder (none)", mm_zs_eval, mm_zs_ci, "zs_none", "MS MARCO initialization; no target fine-tuning; [NO_ANSWER] slot; strict1 gold"),
        ("BGE-Reranker-v2-m3 (none)", mm_bge_eval, mm_bge_ci, "zs_none", "BAAI 2024 reranker; zero-shot; [NO_ANSWER] slot; strict1 gold"),
        ("Qwen3-Reranker-8B (none)", mm_qwen3_eval, mm_qwen3_ci, "zs_none", "2025 Qwen3 LLM-scale pairwise reranker; additive zero-shot baseline; [NO_ANSWER] slot; strict1 gold"),
        ("QASPER-only reranker (none)", mm_q_eval, mm_q_ci, "finetuned_none", "[NO_ANSWER] slot; page-level; strict1 gold"),
        ("Mixed reranker (none)", mm_eval, mm_ci, "finetuned_none", "[NO_ANSWER] slot; page-level; strict1 gold"),
        ("QASPER-only reranker (gen)", mm_q_eval, mm_q_ci, "finetuned_gen", "generated-answer slot; page-level; strict1 gold"),
        ("Mixed reranker (gen)", mm_eval, mm_ci, "finetuned_gen", "generated-answer slot; page-level; strict1 gold"),
    ]:
        add(rows, "MMLongBench-Doc", "test", 48, method, source, ci, key, note)

    for method, source, ci, key, note in [
        ("BM25", q_eval, q_ci, "bm25", "official evidence paragraphs; no answer slot"),
        ("Dense MiniLM", q_dense_eval, q_dense_ci, "dense", "all-MiniLM-L6-v2; official evidence paragraphs; no answer slot"),
        ("Dense BGE-M3 (2024)", q_dense_bge_eval, q_dense_bge_ci, "dense", "BAAI/bge-m3; official evidence paragraphs; no answer slot"),
        ("RRF (BM25+TF-IDF)", q_eval, q_ci, "rrf", "official evidence paragraphs; no answer slot"),
        ("Zero-shot Cross-Encoder (none)", q_zs_eval, q_zs_ci, "zs_none", "MS MARCO initialization; no target fine-tuning; [NO_ANSWER] slot; official evidence paragraphs"),
        ("QASPER-only reranker (none)", q_q_eval, q_q_ci, "finetuned_none", "[NO_ANSWER] slot; official evidence paragraphs"),
        ("Mixed reranker (none)", q_eval, q_ci, "finetuned_none", "[NO_ANSWER] slot; official evidence paragraphs"),
        ("QASPER-only reranker (gen)", q_q_eval, q_q_ci, "finetuned_gen", "generated-answer slot; official evidence paragraphs"),
        ("Mixed reranker (gen)", q_eval, q_ci, "finetuned_gen", "generated-answer slot; official evidence paragraphs"),
    ]:
        add(rows, "QASPER-fixed", "test", 20, method, source, ci, key, note)

    for method, key in [("BM25", "bm25"), ("TF-IDF proxy", "tfidf_proxy"),
                        ("RRF (BM25+TF-IDF)", "rrf"),
                        ("Zero-shot Cross-Encoder", "zs_none"),
                        ("BGE-Reranker-v2-m3", "zs_none"),
                        ("Qwen3-Reranker-8B", "zs_none"),
                        ("Mixed reranker", "finetuned_none")]:
        source, ci, metric_key = qx_eval, qx_ci, key
        if method == "Zero-shot Cross-Encoder":
            source, ci = qx_zs_eval, qx_zs_ci
        if method == "BGE-Reranker-v2-m3":
            source, ci = qx_bge_eval, qx_bge_ci
        if method == "Qwen3-Reranker-8B":
            source, ci = qx_qwen3_eval, qx_qwen3_ci
        add(rows, "QASPER-expanded", "test", 1241, method, source, ci, metric_key,
            "1,241 official test questions; evidence-only [NO_ANSWER] slot")

    fields = ["dataset", "split", "n", "method", "hit1", "hit1_ci95",
              "hit5", "hit5_ci95", "mrr", "mrr_ci95", "note"]
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "final_main_results.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    def fmt(value, interval):
        x = json.loads(interval)
        return f"{value:.4f} [{x[0]:.4f}, {x[1]:.4f}]"

    lines = [
        "# 自动生成的最终主表",
        "",
        "点估计与 95% bootstrap CI 均由 `project/scripts/s25_build_final_results.py` 从原始 JSON 自动生成；不要手工修改数字。",
        "零样本 Cross-Encoder 已使用本机缓存模型按当前冻结口径重跑；MMLongBench 缺失页题目自动跳过，最终 test n=48。",
        "",
        "| 数据集 / split | 方法 | n | Hit@1 [95% CI] | Hit@5 [95% CI] | MRR [95% CI] |",
        "| --- | --- | ---: | --- | --- | --- |",
    ]
    for r in rows:
        lines.append("| {dataset} / {split} | {method} | {n} | {h1} | {h5} | {mrr} |".format(
            dataset=r["dataset"], split=r["split"], method=r["method"], n=r["n"],
            h1=fmt(float(r["hit1"]), r["hit1_ci95"]),
            h5=fmt(float(r["hit5"]), r["hit5_ci95"]),
            mrr=fmt(float(r["mrr"]), r["mrr_ci95"])))
    lines += ["", "## 口径说明", "",
              "- MMLongBench-Doc 是页级证据；当前 test 有效文本题 n=48；最终主表采用 strict1 gold，dual 只作敏感性分析。",
              "- QASPER-fixed 是 20 题冻结切片；QASPER-expanded 是官方 test 中 1,241 道可映射题，不能与 fixed 合并。",
              "- 证据定位表明确标注答案槽；QASPER-expanded 的混合模型使用 `finetuned_none`，因为该扩展评测不生成答案。",
              "- CI 是逐题 paired bootstrap 的绝对指标区间，不是跨数据集合并后的区间。",
              "- Qwen3-Reranker-8B 是冻结后加入的补充零样本基线：沿用 RRF Top-20、none 答案槽与 strict1 gold，不参与训练或模型选择；其 API 成对重排评测脚本为 `project/scripts/s47_rerank_qwen3.py`。",
              ""]
    (OUT / "final_main_results.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {len(rows)} rows")


if __name__ == "__main__":
    main()
