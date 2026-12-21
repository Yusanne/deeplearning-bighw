#!/usr/bin/env python3
"""Audit answer-string visibility on the same request and answer tiers as S36.

Usage: python -I scripts/s48_answer_sentence_visibility.py MANIFEST ANSWERS REPORT.md
"""
from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from answer_visibility import visible
from s36_score_answer_quality import extract_answer, score, tier_of
from workshop_common import index, stream, write_text


def summarize(manifest, answers):
    latest = {r["qid"]: r for r in answers}
    totals = defaultdict(Counter)
    for qid, row in index(manifest).items():
        if row["config"] == "direct":
            continue
        t = totals[row["config"]]
        t["n"] += 1
        record = latest.get(qid, {})
        answer = "" if record.get("failed") else extract_answer(record.get("gen_answer"))
        answered = bool(answer) and tier_of(answer) == "answered"
        hit = bool(set(map(int, row["gold_pages"])) & set(map(int, row["retrieval_top5"][:5])))
        prefix = "hit" if hit else "miss"
        t[prefix] += 1
        if not answered:
            t[prefix + ("_refused" if answer else "_failed")] += 1
            continue
        t[prefix + "_answered"] += 1
        gold, fmt = row["answer"], row.get("answer_format", "Str")
        if visible(row["context_text"], gold, fmt):
            t[prefix + "_visible"] += 1
            t[prefix + "_visible_em"] += score(gold, fmt, answer)[1]
    return totals


def main(manifest_path, answers_path, out_path):
    totals = summarize(stream(manifest_path), stream(answers_path))
    labels = {"bm25": "BM25", "rrf": "RRF", "zs_ce": "零样本 CE", "mixed": "原混合微调"}
    lines = [
        "# 检索命中后的答案串可见性", "",
        "| 配置 | 请求 | 命中 | 命中且作答 | 其中可见 | 可见且 EM 对 | 命中但拒答 | 命中但失败 | 未命中且作答 | 其中可见 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for key, t in totals.items():
        fields = ("n", "hit", "hit_answered", "hit_visible", "hit_visible_em",
                  "hit_refused", "hit_failed", "miss_answered", "miss_visible")
        lines.append("| " + labels.get(key, key) + " | " + " | ".join(str(t[k]) for k in fields) + " |")
    lines += ["", "同一请求取最后一条记录。作答、拒答与规范化 EM 沿用 S36。全文输入无检索排名，未纳入此表。",
              "在提供给阅读器的原始文本中逐段查找首个参考答案，用连续词元匹配，忽略大小写和排版标点。"
              "去掉程序添加的段落编号，数值按完整数值相等判断。列表要求所有项可见。",
              "同形字符串可能出现在无关语境中，释义或推理答案也可能没有字面匹配。此统计无法判定证据是否充分。"]
    write_text(out_path, "\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:4])
