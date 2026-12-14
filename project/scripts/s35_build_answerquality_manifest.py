#!/usr/bin/env python
"""S35: build the answer-quality generation manifest (8 retrieval configs × 68 test questions).

Configs: bm25 / dense_minilm / dense_bge / rrf / zs_ce / qasper_only / mixed / direct.
Context = each config's Top-5 page (or paragraph) texts, 1500 chars each, same as the
RRF answers already in gen_answers_eval.jsonl. Direct = full document, head+tail
capped at 120k chars total (protocol §7.3 approximation, disclosed).

Output: results/raw/aq_manifest.jsonl  ({qid, config, dataset, question, context_text})

Usage: python -I s35_build_answerquality_manifest.py <outdir>
"""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_cf as L

PAGE_CHARS = 1500
DIRECT_CAP = 120000


def result_key(qid):
    """Map the stable IDs emitted by s7/s17/s18 to (doc_id, question key)."""
    qid = str(qid or "")
    if qid.startswith("gen_ev::"):
        parts = qid.split("::", 4)
        if len(parts) == 5:
            dataset, _, doc, tail = parts[1:]
            return doc, tail
    if "|" in qid:
        doc, question = qid.split("|", 1)
        return doc, L.norm(question)[:40]
    return None


def top5_by_question(path, field):
    """Index frozen Top-5 orders by question, not only by document.

    Multiple questions can share one document.  Reusing one document-level
    order for all of them silently corrupts the answer-quality comparison, so
    the manifest must use the question key as well.
    """
    d = json.load(open(path, encoding="utf-8"))
    by_question = {}
    for r in d["rows"]:
        if r.get("split") != "test":
            continue
        t5 = r.get(field)
        if t5 is None:
            continue
        key = result_key(r.get("qid"))
        if key:
            by_question[key] = [int(p) for p in t5]
    return by_question


def lookup_order(index, doc_id, question_or_id):
    """Look up a ranking with a tolerant fallback for legacy truncated IDs."""
    tail = str(question_or_id)
    exact = index.get((doc_id, tail))
    if exact is not None:
        return exact
    prefix = L.norm(tail)[:40]
    exact = index.get((doc_id, prefix))
    if exact is not None:
        return exact
    matches = []
    for (candidate_doc, candidate_tail), order in index.items():
        if candidate_doc != doc_id:
            continue
        candidate_tail = L.norm(candidate_tail)
        if prefix.startswith(candidate_tail) or candidate_tail.startswith(prefix):
            matches.append(order)
    return matches[0] if len(matches) == 1 else None


def contexts_from_pages(pages, top5):
    return "\n\n".join(f"[Page {p}]\n{pages[p][:PAGE_CHARS]}" for p in top5[:5])


def contexts_from_paras(pages, top5):
    return "\n\n".join(f"[Paragraph {p}]\n{pages[p][:PAGE_CHARS]}" for p in top5[:5])


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    rows = []

    # ---------- MMLongBench test 48 ----------
    ev = json.load(open("data_splits/eval_main80.json", encoding="utf-8"))["test"]
    dense_m = top5_by_question("results/raw/dense_mm_eval/dense_rerank.json", "dense_top5")
    dense_b = top5_by_question("results/raw/dense_bge_mm_eval/dense_rerank.json", "dense_top5")
    zs_m = top5_by_question("results/raw/zeroshot_current_mm/zeroshot_rerank.json", "zs_none_top5")
    ft_m = top5_by_question("results/raw/formal_mixed_mm_eval/reranker_eval.json", "finetuned_gen_top5")
    qo_m = top5_by_question("results/raw/formal_qasper_mm_eval/reranker_eval.json", "finetuned_gen_top5")

    from collections import defaultdict as _dd
    per_doc_q = _dd(list)
    for q in ev:
        per_doc_q[q["doc_id"]].append(q)
    per_doc_rank = {"dense_minilm": dense_m, "dense_bge": dense_b,
                    "zs_ce": zs_m, "qasper_only": qo_m, "mixed": ft_m}

    for doc_id, qs in per_doc_q.items():
        pages = L.load_pages("data/pages", doc_id)
        if pages is None or not L.corpus_pages(pages):
            continue
        for qq in qs:
            bm, _, rrf = L.retrieve(pages, qq["question"])
            qkey = (doc_id, L.norm(qq["question"])[:40])
            top5s = {"bm25": bm[:5], "rrf": rrf[:5]}
            for cfg, ranking in per_doc_rank.items():
                qtops = lookup_order(ranking, doc_id, qq["question"]) or []
                if qtops:
                    top5s[cfg] = qtops[:5]
            for cfg, t5 in top5s.items():
                if not t5:
                    continue
                ctx = contexts_from_pages(pages, t5)
                rows.append({"qid": f"aq::{cfg}::mm::{doc_id}::{L.norm(qq['question'])[:40]}",
                             "config": cfg, "dataset": "mm",
                             "question": qq["question"], "context_text": ctx})
        full = "\n\n".join(f"[Page {i}]\n{pages[i]}" for i in sorted(pages))
        if len(full) > DIRECT_CAP:
            half = DIRECT_CAP // 2
            full = full[:half] + "\n\n[TRUNCATED_PAGES]\n\n" + full[-half:]
        for qq in qs:
            rows.append({"qid": f"aq::direct::mm::{doc_id}::{L.norm(qq['question'])[:40]}",
                         "config": "direct", "dataset": "mm",
                         "question": qq["question"], "context_text": full})

    # ---------- QASPER fixed test 20 ----------
    qv = json.load(open("data_splits/eval_qasper40.json", encoding="utf-8"))["test"]
    srcs = {
        "dense_minilm": ("results/raw/dense_qasper_eval/dense_rerank.json", "dense_top5"),
        "dense_bge": ("results/raw/dense_bge_qasper_eval/dense_rerank.json", "dense_top5"),
        "zs_ce": ("results/raw/zeroshot_current_qasper/zeroshot_rerank.json", "zs_none_top5"),
        "qasper_only": ("results/raw/formal_qasper_qasper_eval/reranker_eval.json", "finetuned_gen_top5"),
        "mixed": ("results/raw/formal_mixed_qasper_eval/reranker_eval.json", "finetuned_gen_top5"),
    }
    rank_q = {cfg: top5_by_question(path, field) for cfg, (path, field) in srcs.items()}

    per_doc_qq = defaultdict(list)
    for q in qv:
        per_doc_qq[q["doc_id"]].append(q)

    for doc_id, qs in per_doc_qq.items():
        pages = L.load_pages("data/qasper_pages", doc_id)
        if pages is None or not L.corpus_pages(pages):
            continue
        for qq in qs:
            bm, _, rrf = L.retrieve(pages, qq["question"])
            qkey = (doc_id, str(qq.get("question_id", "")))
            top5s = {"bm25": bm[:5], "rrf": rrf[:5]}
            for cfg in srcs:
                rank_index = rank_q.get(cfg) or {}
                qtops = lookup_order(rank_index, doc_id,
                                     qq.get("question_id", "")) or []
                if not qtops:
                    qtops = lookup_order(rank_index, doc_id, qq["question"]) or []
                if qtops:
                    top5s[cfg] = qtops[:5]
            base = f"q::{doc_id}::{qq.get('question_id', '')}"
            for cfg, t5 in top5s.items():
                if not t5:
                    continue
                ctx = contexts_from_paras(pages, t5)
                rows.append({"qid": f"aq::{cfg}::{base}",
                             "config": cfg, "dataset": "qasper",
                             "question": qq["question"], "context_text": ctx})
        full = "\n\n".join(f"[Paragraph {i}]\n{pages[i]}" for i in sorted(pages))
        if len(full) > DIRECT_CAP:
            half = DIRECT_CAP // 2
            full = full[:half] + "\n\n[TRUNCATED_PARAGRAPHS]\n\n" + full[-half:]
        for qq in qs:
            direct_id = f"q::{doc_id}::{qq.get('question_id', '')}"
            rows.append({"qid": f"aq::direct::{direct_id}",
                         "config": "direct", "dataset": "qasper",
                         "question": qq["question"], "context_text": full})

    with open(os.path.join(outdir, "aq_manifest.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(json.dumps({"total": len(rows),
                      "by_config": dict(Counter(r["config"] for r in rows))},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results/raw")
