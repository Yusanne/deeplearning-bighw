#!/usr/bin/env python
"""S48: answer-sentence visibility audit for the 200-question paired expansion.

Question answered: when Hit@5 hits and the model answers, is the gold answer
string actually visible in the provided context?  This separates two
candidate explanations for the retrieval-to-answer decoupling:
  (a) sufficiency: the visible evidence does not contain the answer span;
  (b) utilisation: the answer span IS visible but the model answers wrongly
      or abstains.

Matching rule (proxy, stated honestly in the report): normalized gold answer
(punctuation/space stripped, lowercased) appears in the normalized context;
numeric golds match by numeric value.  This is containment of the answer
span, not proof of full sentence sufficiency.

Usage:
  python -I s48_answer_sentence_visibility.py \
      results/raw/aq_expanded_200/aq_manifest_expanded.jsonl \
      results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl \
      results/raw/aq_expanded_200/answer_sentence_visibility.md
"""
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_cf as L  # reuse norm()


def num_key(s):
    m = re.findall(r"-?\d+(?:\.\d+)?", str(s))
    return tuple(m) if m else None


def visible(norm_ctx, gold, gfmt):
    g = L.norm(gold)
    if not g:
        return False
    if g in norm_ctx:
        return True
    nk = num_key(gold)
    if gfmt.lower() in ("int", "float") and nk:
        nums = re.findall(r"-?\d+(?:\.\d+)?", norm_ctx)
        return any(abs(float(a) - float(nk[0])) <= max(0.01, abs(float(nk[0])) * 0.005)
                   for a in nums)
    return False


def main(manifest_path, answers_path, out_path):
    man = {json.loads(l)["qid"]: json.loads(l) for l in open(manifest_path, encoding="utf-8")}
    latest = {}
    for l in open(answers_path, encoding="utf-8"):
        d = json.loads(l)
        if not d.get("failed") and d.get("gen_answer"):
            latest[d["qid"]] = d

    # per-config tallies over manifest order
    T = defaultdict(lambda: defaultdict(int))
    for qid, m in man.items():
        cfg = m["config"]
        a = latest.get(qid)
        hit5 = bool(set(int(p) for p in (m.get("gold_pages") or []))
                    & set(int(p) for p in (m.get("retrieval_top5") or [])))
        norm_ctx = L.norm(m.get("context_text", ""))
        T[cfg]["n"] += 1
        if hit5:
            T[cfg]["hit5"] += 1
            if not a or not a.get("gen_answer"):
                T[cfg]["hit5_no_answer"] += 1
                continue
            ans = a["gen_answer"]
            vis = visible(norm_ctx, m.get("answer", ""), m.get("answer_format", "Str"))
            T[cfg]["hit5_answered"] += 1
            if vis:
                T[cfg]["hit5_answered_visible"] += 1
                correct = L.norm(ans) == L.norm(m.get("answer", "")) or (
                    L.norm(m.get("answer", "")) and L.norm(m.get("answer", "")) in L.norm(ans))
                T[cfg]["hit5_answered_visible_em"] += int(correct)
                if not correct:
                    T[cfg]["hit5_answered_visible_wrong"] += 1
            else:
                T[cfg]["hit5_answered_not_visible"] += 1
        else:
            T[cfg]["miss5"] += 1
            if a and a.get("gen_answer"):
                vis = visible(L.norm(m.get("context_text", "")),
                              m.get("answer", ""), m.get("answer_format", "Str"))
                T[cfg]["miss5_answered"] += 1
                T[cfg]["miss5_answered_visible"] += int(vis)

    order = [("BM25", "bm25"), ("RRF", "rrf"), ("零样本 CE", "zs_ce"),
             ("混合微调", "mixed"), ("Direct（全文）", "direct")]
    lines = ["# 答案句可见性审计（200 题配对扩展；规范化包含匹配代理）", "",
             "| 配置 | n | Hit@5 | 命中且已答 | 答案串可见 | 可见但 EM 错 | 可见且 EM 对 | 命中未作答 |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for label, key in order:
        t = T.get(key)
        if not t:
            continue
        lines.append(f"| {label} | {t['n']} | {t['hit5']} | {t['hit5_answered']} | "
                     f"{t['hit5_answered_visible']} | {t['hit5_answered_visible_wrong']} | "
                     f"{t['hit5_answered_visible_em']} | {t['hit5_no_answer']} |")
    lines.append("")
    lines.append("未命中题中已作答且答案串可见（应为少数，属冗余支持）：")
    for label, key in order:
        t = T.get(key)
        if t and t.get("miss5_answered"):
            lines.append(f"- {label}：未命中 {t['miss5']}，已作答 {t['miss5_answered']}，"
                         f"其中答案串可见 {t['miss5_answered_visible']}。")
    lines.append("")
    lines.append("匹配为代理规则：规范化包含匹配（数值答案按数值等值）；"
                 "答案串可见是句子充分性的下界代理，不等于整句充分。")

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    open(out_path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:4])
