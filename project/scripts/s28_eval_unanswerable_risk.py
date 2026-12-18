#!/usr/bin/env python3
"""Low-cost risk analysis on the frozen 40-question unanswerable set.

This is a diagnostic of the answer-generation layer: it measures how often a
runtime model refuses after seeing the retrieved pages.  It is not a claim
that the set is a perfect negative benchmark and it does not alter retrieval
metrics.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import time
from pathlib import Path

import httpx

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L
from answer_labels import classify_answer


SYSTEM = (
    "You are a conservative document QA assistant. Read only the provided pages. "
    "If the pages do not contain enough evidence to answer the question, refuse. "
    "Reply with ONLY JSON: {\"answer\": \"...\", \"pages\": [page numbers]}. "
    "Do not use outside knowledge."
)


def parse(raw):
    try:
        d = json.loads(raw)
        if isinstance(d, dict):
            return str(d.get("answer", "")), d.get("pages", [])
    except Exception:
        pass
    return str(raw or ""), []


def call(base, key, model, user):
    payload = {"model": model, "messages": [{"role": "system", "content": SYSTEM},
                                               {"role": "user", "content": user}],
               "temperature": 0, "max_tokens": 180}
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    last = ""
    for attempt in range(4):
        try:
            r = httpx.post(f"{base.rstrip('/')}/chat/completions", json=payload,
                           headers=headers, timeout=120)
            r.raise_for_status()
            d = r.json()
            return {"raw": d["choices"][0]["message"].get("content", ""),
                    "usage": d.get("usage", {})}
        except Exception as exc:
            last = repr(exc)
            if attempt < 3:
                time.sleep(2 * (attempt + 1))
    return {"raw": None, "error": last}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eval_path")
    ap.add_argument("pages_dir")
    ap.add_argument("outdir")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--topk", type=int, default=5)
    args = ap.parse_args()
    base = os.environ.get("OPENAI_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    key = os.environ.get("OPENAI_API_KEY", "")
    model = os.environ.get("OPENAI_MODEL", "qwen-flash")
    if not key:
        raise SystemExit("OPENAI_API_KEY is not set; no API call was made")

    out = Path(args.outdir)
    raw_dir = out / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    data = json.load(open(args.eval_path, encoding="utf-8"))
    rows = data["questions"]
    tasks = []
    skipped = []
    for idx, row in enumerate(rows):
        pages = L.load_pages(args.pages_dir, row["doc_id"])
        if not pages or not L.corpus_pages(pages):
            skipped.append({"index": idx, "doc_id": row["doc_id"], "reason": "missing_pages"})
            continue
        _, _, rrf = L.retrieve(pages, row["question"])
        selected = rrf[:args.topk]
        context = "\n\n".join(f"[Page {p}]\n{pages[p][:2600]}" for p in selected)
        user = f"{context}\n\nQuestion: {row['question']}"
        token = hashlib.sha1(f"{idx}|{row['doc_id']}|{row['question']}".encode()).hexdigest()[:16]
        cache = raw_dir / f"{idx:02d}_{token}.json"
        tasks.append((idx, row, selected, user, cache))

    def one(task):
        idx, row, selected, user, cache = task
        if cache.exists():
            result = json.loads(cache.read_text(encoding="utf-8"))
            # Failed network attempts are not valid cache entries; retry them
            # on the next run after connectivity is restored.
            if result.get("raw") is not None and not result.get("error"):
                cached = True
            else:
                result = call(base, key, model, user)
                cache.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
                cached = False
        else:
            result = call(base, key, model, user)
            cache.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            cached = False
        answer, pages = parse(result.get("raw")) if result.get("raw") is not None else ("", [])
        category = classify_answer(answer)
        return {"index": idx, "doc_id": row["doc_id"], "question": row["question"],
                "retrieved_pages": selected, "answer": answer, "answer_pages": pages,
                "category": category,
                "literal_refusal": category == "literal_refusal",
                "substantive_refusal": category in ("literal_refusal", "substantive_refusal"),
                "concrete_nonrefusal_output": category == "concrete_nonrefusal_output",
                "malformed_or_empty": category == "empty",
                "refusal": category in ("literal_refusal", "substantive_refusal"),
                "api_error": result.get("error"),
                "cached": cached, "raw_file": str(cache)}

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(one, tasks):
            results.append(result)
    results.sort(key=lambda r: r["index"])
    valid = [r for r in results if not r["api_error"]]
    summary = {
        "model": model, "n_requested": len(rows), "n_with_pages": len(tasks),
        "n_skipped_missing_pages": len(skipped), "n_api_success": len(valid),
        "n_api_error": len(results) - len(valid),
        "literal_refusal_rate": round(sum(r["literal_refusal"] for r in valid) / max(len(valid), 1), 4),
        "substantive_refusal_rate": round(sum(r["substantive_refusal"] for r in valid) / max(len(valid), 1), 4),
        "concrete_nonrefusal_output_rate": round(sum(r["concrete_nonrefusal_output"] for r in valid) / max(len(valid), 1), 4),
        "malformed_or_empty_rate": round(sum(r["malformed_or_empty"] for r in valid) / max(len(valid), 1), 4),
        "category_counts": {"literal_refusal": sum(r["category"] == "literal_refusal" for r in valid),
                            "substantive_refusal": sum(r["category"] == "substantive_refusal" for r in valid),
                            "concrete_nonrefusal_output": sum(r["category"] == "concrete_nonrefusal_output" for r in valid),
                            "malformed_or_empty": sum(r["category"] == "empty" for r in valid)},
        "interpretation": "Keyword-based response-form diagnostic only; concrete non-refusal outputs have not been manually checked for factual support.",
    }
    out.mkdir(parents=True, exist_ok=True)
    payload = {"protocol": {"eval_path": args.eval_path, "pages_dir": args.pages_dir,
                             "topk": args.topk, "system": SYSTEM},
               "summary": summary, "skipped": skipped, "rows": results}
    (out / "unanswerable_risk.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md = ["# 不可回答题风险分析", "", "这是生成侧诊断，不等同于检索准确率或完整的 risk–coverage 曲线。", "",
          "| 指标 | 数值 |", "| --- | ---: |",
          f"| 请求题数 | {summary['n_requested']} |",
          f"| 有页面题数 | {summary['n_with_pages']} |",
          f"| API 成功 | {summary['n_api_success']} |",
          f"| API 失败 | {summary['n_api_error']} |",
          f"| 字面拒答率 | {summary['literal_refusal_rate']:.4f} |",
          f"| 实质弃答率 | {summary['substantive_refusal_rate']:.4f} |",
          f"| 具体非拒答输出率（关键词分类） | {summary['concrete_nonrefusal_output_rate']:.4f} |",
          f"| 空/无效输出率 | {summary['malformed_or_empty_rate']:.4f} |", "",
          "## 逐题结果", "", "| # | 文档 | 问题 | RRF Top-5 | 输出 | 分类 |", "| ---: | --- | --- | --- | --- | --- |"]
    for r in results:
        question = re.sub(r"\s+", " ", r["question"])
        answer = re.sub(r"\s+", " ", r["answer"] or "API_ERROR")
        md.append(f"| {r['index']} | `{r['doc_id']}` | {question} | `{r['retrieved_pages']}` | {answer[:120]} | {r['category']} |")
    (out / "unanswerable_risk.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
