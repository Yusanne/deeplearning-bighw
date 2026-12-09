#!/usr/bin/env python
"""Build the manual case-check worksheet (results/review/case_check_zhang.md).

Pulls the questions worth reading by hand out of the frozen MMLongBench-Doc
test results: empty gold, methods that disagree, evidence ranked first while
the answer slot refuses, top-5 misses, sliding-window changes, and the five
Evidence Court cases.  Nothing is judged here: every case ends with the
questions a human has to answer.

Usage (from project/):
    python -I scripts/zhang_build_case_pack.py
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import zhang_audit_main_results as audit  # noqa: E402

DATASET = "mmlongbench_doc"
SPLIT = "test"
# method -> (label, answer slot shown in the worksheet)
SHOWN = (
    ("rrf_tfidf", "RRF(BM25+TF-IDF)"),
    ("dense", "Dense"),
    ("zeroshot_none", "零样本 Cross-Encoder"),
    ("qasper_only_gen", "QASPER-only 微调"),
    ("mixed_gen", "混合微调"),
    ("mixed_none", "混合微调(none 槽)"),
)


def is_refusal(text):
    return "insufficient" in str(text or "").lower()


def clean(text):
    """Collapse the newlines some dataset questions contain, so one case stays on one line."""
    return " ".join(str(text).split())


def mean_of(values):
    values = list(values)
    return round(sum(values) / len(values), 3) if values else 0.0


def hit(values, method, key):
    return values[(DATASET, SPLIT, method)][key]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=audit.DEFAULT_ROOT)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--max-per-group", type=int, default=6,
                        help="most cases listed per group (counts stay exact)")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = args.root.resolve()
    outdir = (args.output_dir or root / "results/review").resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    config = audit.SOURCES[DATASET]
    data = audit.load_results(root, DATASET, config)
    values, top5 = data["values"], data["top5"]
    index = data["index"][SPLIT]
    mixed_rows = {r["qid"]: r for r in audit.read_json(root / config["pipelines"]["mixed"]["eval"])["rows"]
                  if r["split"] == SPLIT}
    qid_of = {index[qid]: qid for qid in mixed_rows if qid in index}
    sliding_rows = {r["qid"]: r for r in audit.read_json(
        root / "results/raw/sliding_window_mm_eval/sliding_window_eval.json")["rows"] if r["split"] == SPLIT}
    keys = sorted(values[(DATASET, SPLIT, "mixed_gen")])

    def candidates(key):
        row = sliding_rows.get(qid_of.get(key))
        return list(row["candidate_pages"]) if row else None

    def sliding(key):
        row = sliding_rows.get(qid_of.get(key))
        if not row:
            return None
        base, win = row["metrics"]["baseline_finetuned_gen"], row["metrics"]["sliding_finetuned_gen"]
        return {"improved": win[0] > base[0], "worsened": win[0] < base[0], "pages": row["document_pages"]}

    def sparse_index(key):
        """Far fewer retrievable pages than the document has: almost no text layer.

        The archived candidate list is capped at 20 pages, so a short list is the
        only visible sign that the page index of the document is thin.
        """
        cand, info = candidates(key), sliding(key)
        return bool(cand is not None and info and len(cand) < 20 and len(cand) * 2 <= info["pages"])

    all_rerankers_miss = [k for k in keys if all(hit(values, m, k)[1] == 0 for m in ("zeroshot_none", "qasper_only_gen", "mixed_gen"))]
    groups = [
        ("A", "金标为空：任何方法都无法命中", [k for k in keys if not data["gold"][k]]),
        ("B", "Dense 把金标排进前 5，混合微调漏掉",
         [k for k in keys if hit(values, "dense", k)[1] == 1 and hit(values, "mixed_gen", k)[1] == 0]),
        ("C", "混合微调把金标排进前 5，Dense 漏掉",
         [k for k in keys if hit(values, "dense", k)[1] == 0 and hit(values, "mixed_gen", k)[1] == 1]),
        ("D", "RRF 排第一，混合微调丢了第一",
         [k for k in keys if hit(values, "rrf_tfidf", k)[0] == 1 and hit(values, "mixed_gen", k)[0] == 0]),
        ("E", "RRF 没排第一，混合微调排到了第一",
         [k for k in keys if hit(values, "rrf_tfidf", k)[0] == 0 and hit(values, "mixed_gen", k)[0] == 1]),
        ("F", "证据排第一，但生成答案槽回答“信息不足”",
         [k for k in keys if hit(values, "mixed_gen", k)[0] == 1 and is_refusal(mixed_rows[qid_of[k]].get("generated_answer"))]),
        ("G", "零样本与混合微调在 Hit@1 上不一致",
         [k for k in keys if hit(values, "zeroshot_none", k)[0] != hit(values, "mixed_gen", k)[0]]),
        ("H", "三个重排模型都没把金标排进前 5", all_rerankers_miss),
        ("I", "滑窗让 Hit@1 变好或变差（滑窗实验是 dual 口径）",
         [k for k in keys if sliding(k) and (sliding(k)["improved"] or sliding(k)["worsened"])]),
    ]
    # Evidence Court cases carry a truncated question text, so they are matched
    # the way s32 builds the qid: normalised question, first 40 characters.
    court = audit.read_json(root / "results/error_analysis/evidence_court_cases.json")["cases"]
    court_cases = [(c["case_id"], index.get(f"gen_ev::mm::{SPLIT}::{c['doc_id']}::"
                                          f"{audit.norm_text(c.get('question', ''))[:40]}"), c)
                   for c in court if str(c.get("dataset", "")).startswith("MMLongBench")]
    court_other = [c for c in court if not str(c.get("dataset", "")).startswith("MMLongBench")]

    in_candidates = {k: (lambda c: None if c is None else any(p in set(data["gold"][k]) for p in c))(candidates(k))
                     for k in all_rerankers_miss}

    thin_docs = {}
    for k in keys:
        if sparse_index(k):
            thin_docs[data["question"][k]["doc_id"]] = (sliding(k)["pages"], len(candidates(k)))

    def render(code, key):
        question = data["question"][key]
        sliding_info = sliding(key)
        lines = [f"### [{code}] `{question['doc_id']}`"
                 + (f"（{sliding_info['pages']} 页）" if sliding_info else ""),
                 f"- 问题：{clean(question['question'])}",
                 f"- 参考答案：{clean(question['answer'])}　｜　证据来源：{'、'.join(question.get('evidence_sources') or [])}"
                 f"　｜　题型：{question.get('answer_format', '')}",
                 f"- 官方证据页（数据集原值）：{question.get('evidence_pages')}　｜　主表金标页（strict1，0 起始页号）：{data['gold'][key]}",
                 "- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）："]
        for method, label in SHOWN:
            if (DATASET, SPLIT, method) not in values or key not in values[(DATASET, SPLIT, method)]:
                continue
            h1, h5 = hit(values, method, key)[:2]
            order = top5.get((DATASET, SPLIT, method), {}).get(key)
            lines.append(f"  - {label}：{order if order is not None else '（未存档）'} → {h1}/{h5}")
        generated = mixed_rows[qid_of[key]].get("generated_answer")
        if generated is not None:
            lines.append(f"- 生成答案槽（混合微调运行时看到的答案）：{clean(generated)}")
        cand = candidates(key)
        if cand is not None:
            gold_hit = [p for p in cand if p in set(data["gold"][key])]
            verdict = "含 " + str(gold_hit) if gold_hit else "不含"
            if not gold_hit:
                verdict += ("（文档几乎没有文本层，金标页不在检索索引里）" if sparse_index(key)
                            else "（候选召回阶段就已丢失）")
            lines.append(f"- RRF 前 20 候选页里是否含金标页：{verdict}（候选共 {len(cand)} 页）")
        if sliding_info:
            mark = "变好" if sliding_info["improved"] else "变差" if sliding_info["worsened"] else "不变"
            lines.append(f"- 滑窗后 Hit@1（滑窗实验是 dual 口径）：{mark}")
        return lines

    asks = {
        "A": ["对照 PDF 原页：题目问的内容在这一页的文本层里到底有没有？",
              "金标为空是数据集缺标注、文本抽取失败，还是表格内容没有被抽成文本？",
              "这题是否应从所有方法的分母里剔除并单独说明？"],
        "B": ["Dense 排进前 5 的那一页，是否真的支持参考答案？",
              "混合微调排在前 5 的页面为什么会被排在前面（只是词面像，还是内容相关）？",
              "这是一处真实的微调退化，还是相邻页被算作金标造成的偶然差异？"],
        "C": ["金标页在文本上有什么特点（很短、是表格、跨页）？",
              "Dense 漏掉它是否因为输入被截断（`s18_dense_rerank.py` 默认 `--max-length 256`）？"],
        "D": ["RRF 排第一的页面是否确实包含答案？",
              "这是微调带来的真实退化，应当写进误差分析吗？"],
        "E": ["混合微调排到第一的页面是否确实包含答案（即真的修复了 RRF）？"],
        "F": ["证据页排在第一，为什么生成的答案仍然说信息不足：页面其实不含答案，还是生成侧过于保守？",
              "这题应记作“检索成功、生成失败”吗？"],
        "G": ["两种模型谁排第一的那一页更接近真正的证据？",
              "这一题上的分歧能说明什么、不能说明什么（单题不作结论）？"],
        "H": ["金标页是否在 RRF 前 20 候选里？不在，就是召回失败；在但没进前 5，才是重排失败。",
              "文档有多长？失败是否与表格序列化、多页证据有关？",
              "文档是不是扫描件（没有文本层）？候选不足 20 页的题要看这一条。"],
        "I": ["这一题的页面是否很长（超过 512 个 token 的截断长度，见 `s26_eval_sliding_window.py` 的 `--max-length`）？",
              "滑窗带来的变化与页面长度是否对得上？"],
    }

    L = ["# 案例核查单（供张轩晨人工核对）", "",
         "由 `scripts/zhang_build_case_pack.py` 从冻结的 MMLongBench-Doc test（n=48，主表金标口径 strict1）结果自动抽出。"
         "本单只整理事实，不下结论；每个案例后面是需要你人工回答的问题。", "",
         "## 使用说明", "",
         "1. 逐页文本不在仓库里（`data/pages/` 被 `.gitignore` 排除）。要核对原文，需要向潘雨萱要 "
         "`data/pages/` 与 `data/documents/`，或运行 `s2_fetch_docs.py` 和 `s3_extract_all.py` 重新生成。",
         "2. 页号都是程序内部的 0 起始页号；PDF 阅读器里显示的页码需要 +1。主表金标按 strict1 理解数据集页码"
         "（官方页号按 1 起始，只保留它的前一页；零样本 Hit@1 0.583）。如果把官方页号按 0 起始理解，只有 0.104；"
         "官方页及其前一页都算金标（dual）则是 0.604。数据集到底采用哪种约定，需要读原文确认。",
         "3. 每个问题后面写下“是 / 否 / 看不清 + 一句话理由”。拿不准就写“看不清”，不要强行判断。",
         "4. 这些判断只用于解释个案，不改变任何指标，也不作为调参依据。"]
    if thin_docs:
        L.append(f"5. test 里有 {len(thin_docs)} 份文档几乎没有文本层："
                 + "；".join(f"`{d}`（{p} 页，只有 {c} 页可检索）" for d, (p, c) in sorted(thin_docs.items()))
                 + "。这些文档上的题任何方法都不可能命中，属于数据覆盖问题，不是检索失败。")
    L += ["", "## 案例总览", "",
         "| 组 | 现象 | 题数 |", "| --- | --- | ---: |"]
    for code, title, items in groups:
        L.append(f"| {code} | {title} | {len(items)} |")
    court_found = sum(1 for _, key, _ in court_cases if key)
    L += [f"| J | Evidence Court 的展示案例（{len(court_cases)} 个 MMLongBench test 案例里找到 {court_found} 个） | {len(court)} |", ""]
    # The generated answer slot is what the "gen" runs actually see.  When the
    # generator answers "insufficient information" the slot carries no clue, and
    # those questions turn out to be the hard ones for every retriever.
    slot_groups = {"生成答案槽是“信息不足”": [k for k in keys if is_refusal(mixed_rows[qid_of[k]].get("generated_answer"))],
                   "生成答案槽是具体答案": [k for k in keys if not is_refusal(mixed_rows[qid_of[k]].get("generated_answer"))]}
    slot_table = {}
    L += ["## 生成答案槽与题目难度（test）", "",
          "混合微调与 QASPER-only 的“生成答案槽”运行，输入里的答案是生成模型**不看文档**时给出的答案。"
          "它有相当一部分是“insufficient information”，也就是对重排没有任何提示作用。两类题的检索难度差别很大：", "",
          "| 生成答案槽 | 题数 | " + " | ".join(label for _, label in SHOWN) + " |",
          "| --- | ---: | " + " | ".join("---:" for _ in SHOWN) + " |"]
    for name, members in slot_groups.items():
        slot_table[name] = {"n": len(members)}
        cells = []
        for method, _ in SHOWN:
            value = mean_of(hit(values, method, k)[0] for k in members)
            slot_table[name][method] = value
            cells.append(f"{value:.3f}")
        L.append(f"| {name} | {len(members)} | " + " | ".join(cells) + " |")
    L += ["", "读法：这是相关性，不是因果。生成模型答不出来的题（多为需要查表、算比率的题）同时也是检索最难的题；"
          "零样本与微调模型的差距大部分出现在这一类题上："
          "零样本对混合微调（gen 槽）的总差距约 0.104，其中约 0.083 来自这一类。逐题归属见本单 F 组和各案例的“生成答案槽”一行。", ""]
    for code, title, items in groups:
        L += [f"## {code}. {title}（{len(items)} 题）", ""]
        if not items:
            L += ["没有这样的题。", ""]
            continue
        if code == "H":
            empty = sum(1 for k in items if not data["gold"][k])
            recall = sum(1 for k in items if data["gold"][k] and in_candidates[k] is False)
            rerank = sum(1 for k in items if in_candidates[k])
            L += [f"这 {len(items)} 题里：金标为空 {empty} 题；金标页不在 RRF 前 20 候选里、候选召回阶段就已丢失 "
                  f"{recall} 题；金标页在候选里但没有排进前 5（重排失败）{rerank} 题。"]
            thin = [k for k in items if data["gold"][k] and sparse_index(k)]
            if thin:
                L += [f"上面“候选召回阶段就已丢失”的 {recall} 题里，有 {len(thin)} 题其实不是检索失败：文档几乎没有文本层（"
                      + "；".join(f"`{data['question'][k]['doc_id']}` 共 {sliding(k)['pages']} 页，只有 "
                                f"{len(candidates(k))} 页进入检索索引" for k in thin)
                      + "），金标页根本不在检索索引里。", ""]
        shown, hidden = items[:args.max_per_group], items[args.max_per_group:]
        for number, key in enumerate(shown, start=1):
            L += render(f"{code}{number}", key) + [""]
        if hidden:
            L += [f"另有 {len(hidden)} 题未展开："
                  + "；".join(f"`{data['question'][k]['question'][:50]}…`" for k in hidden[:8]) + "。", ""]
        L += ["需要你判断："] + [f"- [ ] {ask}" for ask in asks[code]] + [""]
    L += ["## J. Evidence Court 展示案例", "",
          "这 5 个案例由 `s32_build_evidence_case_pack.py` 自动生成，答辩时会直接展示，建议逐个看一遍。", ""]
    for case_id, key, case in court_cases:
        if key is None:
            L += [f"### [{case_id}] {case.get('title', '')}", "",
                  "- 没能在 test 结果里找到对应题目。", ""]
            continue
        L += render(case_id, key) + [f"- 自动生成的解释：{case.get('explanation', '')}", "",
                                     "- [ ] 上面的解释与你自己读到的证据一致吗？",
                                     "- [ ] 这个案例适合在答辩里展示吗（会不会被追问到答不上来）？", ""]
    for case in court_other:
        L += [f"### [{case['case_id']}] {case.get('title', '')}", "",
              f"- 数据集：{case.get('dataset')}"
              + (f"；文档：`{case['doc_id']}`" if case.get("doc_id") else "")
              + (f"（{case['document_pages']} 页）" if case.get("document_pages") else ""),
              f"- 问题：{case.get('question')}",
              f"- 参考答案：{case.get('gold_answer')}　｜　金标证据页：{case.get('gold_evidence')}",
              f"- RRF Top-5：{case.get('rrf_top5')} → {case.get('rrf_metrics')}",
              f"- 模型 Top-5：{case.get('model_top5')} → {case.get('model_metrics')}",
              f"- 自动生成的解释：{case.get('explanation', '')}", "",
              "- [ ] 上面的解释与你自己读到的证据一致吗？",
              "- [ ] 这个案例适合在答辩里展示吗（会不会被追问到答不上来）？", ""]
    L += ["## 核对完后", "",
          "把你的判断汇总到 `results/review/zhang_report_sections.md` 的“案例核对记录”一节，"
          "再决定 `representative_error_types.md` 里哪些解释需要改。", ""]
    # Plain counts that the written documents quote, so each of them can be
    # traced back to this script instead of being tallied by hand.
    mixed_miss = [k for k in keys if hit(values, "mixed_gen", k)[1] == 0]

    def gold_in_candidates(key):
        pages = candidates(key)
        if pages is None:
            return None
        return any(p in set(data["gold"][key]) for p in pages)

    def wins(method, reference, i):
        return sum(1 for k in keys if hit(values, method, k)[i] > hit(values, reference, k)[i])

    facts = {
        "gold_caliber": "strict1 (current main table)",
        "rank_breakdown": {
            method: {"n": len(keys), "rank1": int(sum(hit(values, method, k)[0] for k in keys)),
                     "in_top5": int(sum(hit(values, method, k)[1] for k in keys))}
            for method, _ in SHOWN},
        "wins_losses": {
            f"{a} vs {b}": {"hit1": [wins(a, b, 0), wins(b, a, 0)], "hit5": [wins(a, b, 1), wins(b, a, 1)]}
            for a, b in (("mixed_gen", "rrf_tfidf"), ("mixed_gen", "zeroshot_none"),
                         ("mixed_gen", "dense"), ("mixed_none", "zeroshot_none"),
                         ("dense", "zeroshot_none"), ("dense", "mixed_gen"))},
        "mixed_gen_top5_miss": {
            "n": len(mixed_miss),
            "empty_gold": sum(1 for k in mixed_miss if not data["gold"][k]),
            "gold_not_in_candidates": sum(1 for k in mixed_miss if data["gold"][k] and gold_in_candidates(k) is False),
            "gold_pages_not_indexed": sum(1 for k in mixed_miss
                                          if data["gold"][k] and gold_in_candidates(k) is False and sparse_index(k)),
            "in_candidates_but_not_top5": sum(1 for k in mixed_miss if gold_in_candidates(k)),
            "table_n": sum("Table" in " ".join(data["question"][k].get("evidence_sources") or []) for k in mixed_miss),
            "multi_evidence_n": sum(len(data["gold"][k]) >= 2 for k in mixed_miss)},
        "empty_gold_questions": [
            {"doc_id": data["question"][k]["doc_id"], "evidence_pages": data["question"][k].get("evidence_pages"),
             "question": clean(data["question"][k]["question"])} for k in keys if not data["gold"][k]],
        "sparse_text_layer_documents": {d: {"document_pages": p, "retrievable_pages": c}
                                        for d, (p, c) in sorted(thin_docs.items())},
        "gold_pages_per_question_mean": round(sum(len(data["gold"][k]) for k in keys) / len(keys), 2),
        "hit5_identical_questions": {
            f"{a} vs {b}": sum(1 for k in keys if hit(values, a, k)[1] == hit(values, b, k)[1])
            for a, b in (("zeroshot_none", "mixed_gen"), ("zeroshot_none", "qasper_only_gen"),
                         ("zeroshot_none", "mixed_none"), ("mixed_gen", "dense"))},
    }
    (outdir / "case_check_zhang.md").write_text("\n".join(L), encoding="utf-8")
    print(json.dumps({"output": str(outdir / "case_check_zhang.md"),
                      "groups": {code: len(items) for code, _, items in groups},
                      "slot_groups": slot_table,
                      "facts": facts,
                      "top5_miss_in_candidates": {"in": sum(1 for v in in_candidates.values() if v),
                                                  "out": sum(1 for v in in_candidates.values() if v is False)}},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
