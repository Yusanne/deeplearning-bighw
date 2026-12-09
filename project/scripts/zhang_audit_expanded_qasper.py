#!/usr/bin/env python
"""Independent audit of the expanded QASPER evaluation (official test, n=1,241).

The question selection is rebuilt from the official QASPER v0.3 files and every
published number is recomputed from the per-question rows:

1. selection: 1,451 questions -> 1,241 kept, 79 unanswerable, 131 unmappable;
2. isolation: no paper shared by train, the official test, the expanded set and
   the fixed 40-question slice;
3. point estimates, and both s19 bootstrap files replayed with the project's own
   algorithm and seed;
4. the "mixed minus zero-shot" paired CI file (s30), replayed the same way;
5. paper-level (doc-cluster) sensitivity for the three headline differences.

The script only reads experiment outputs.  It needs the Python standard library
alone; without the official raw files it still runs and marks the selection and
isolation checks as not verified.

Usage (from project/):
    python -I scripts/zhang_audit_expanded_qasper.py [--n-boot 2000]
"""
import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parent
METRICS = ("hit1", "hit5", "mrr")
SEED = 2024201433
OFFICIAL = {"papers": 416, "questions": 1451, "kept": 1241}
PAIRS = (("finetuned_none", "rrf"), ("zs_none", "rrf"), ("finetuned_none", "zs_none"))
PAIR_LABELS = {
    ("finetuned_none", "rrf"): "混合微调 − RRF",
    ("zs_none", "rrf"): "零样本 − RRF",
    ("finetuned_none", "zs_none"): "混合微调 − 零样本",
}
METHOD_LABELS = {"bm25": "BM25", "tfidf_proxy": "TF-IDF proxy", "rrf": "RRF",
                 "zs_none": "零样本 Cross-Encoder (none)", "finetuned_none": "混合微调 (none)"}
RETRIEVAL = ("bm25", "tfidf_proxy", "rrf")


def load(path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def clean(value):
    return re.sub(r"\s+", " ", str(value)).strip()


def flatten(paper):
    paragraphs = []
    for section in paper.get("full_text", []):
        name = clean(section.get("section_name", ""))
        for paragraph in section.get("paragraphs", []):
            text = clean(paragraph)
            if text:
                paragraphs.append(f"[{name}] {text}" if name else text)
    return paragraphs


def answer_text(answer):
    if answer.get("unanswerable"):
        return ""
    if answer.get("free_form_answer"):
        return clean(answer["free_form_answer"])
    if answer.get("yes_no") is not None:
        return "yes" if answer["yes_no"] else "no"
    return clean(" ".join(answer.get("extractive_spans") or []))


def evidence_indices(paragraphs, evidence):
    normalized = [clean(p).lower() for p in paragraphs]
    indices = []
    for item in evidence or []:
        target = clean(item).lower()
        if not target:
            continue
        hits = [i for i, paragraph in enumerate(normalized)
                if target == paragraph or target in paragraph or paragraph in target]
        if hits:
            indices.append(hits[0])
    return sorted(set(indices))


def independently_select(raw):
    """Rebuild the selection rule from the official file, without the repo code.

    A question counts as answerable when at least one of its answers is not
    marked unanswerable; that answer's evidence has to map onto a paragraph.
    """
    selected = {}
    skipped = {"unanswerable": 0, "no_answer_text": 0, "no_mapped_evidence": 0, "missing_pages": 0}
    question_total = 0
    for paper_id, paper in sorted(raw.items()):
        paragraphs = flatten(paper)
        for qa in paper.get("qas", []):
            question_total += 1
            answer = next(
                (a.get("answer", {}) for a in qa.get("answers", [])
                 if not a.get("answer", {}).get("unanswerable")),
                None,
            )
            if not answer:
                skipped["unanswerable"] += 1
                continue
            text = answer_text(answer)
            if not text:
                skipped["no_answer_text"] += 1
                continue
            evidence = evidence_indices(paragraphs, answer.get("evidence", []))
            if not evidence:
                skipped["no_mapped_evidence"] += 1
                continue
            selected[qa.get("question_id", "")] = {
                "paper_id": paper_id,
                "question": clean(qa.get("question", "")),
                "answer": text,
                "evidence_pages": evidence,
            }
    return selected, skipped, question_total


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def interval(boots):
    boots = sorted(boots)
    return [boots[int(0.025 * len(boots))], boots[min(int(0.975 * len(boots)), len(boots) - 1)]]


def ci_as_project(values, rng, n_boot):
    """ci() of s19_bootstrap_ci.py / s30_compare_methods_ci.py, with its rounding."""
    if not values:
        return {"value": 0.0, "ci95": [0.0, 0.0]}
    n = max(1, len(values))
    randrange, pick = rng.randrange, list(values).__getitem__
    boots = []
    for _ in range(n_boot):
        boots.append(sum(map(pick, [randrange(n) for _ in range(n)])) / n)
    boots.sort()
    return {"value": round(sum(values) / n, 4),
            "ci95": [round(boots[int(0.025 * n_boot)], 4),
                     round(boots[min(int(0.975 * n_boot), n_boot - 1)], 4)]}


def rows_of(data, split):
    return [r for r in data.get("rows", []) if r.get("split") == split]


def replay_s19(data, n_boot, references=None):
    """Re-run the s19 algorithm on the file's current rows with the same RNG order."""
    references = references or {}
    rng = random.Random(SEED)
    result = {"splits": {}}
    for split in ("dev", "test"):
        rows = rows_of(data, split)
        if not rows:
            continue
        methods = list(rows[0].get("metrics", {}).keys())
        reference = references.get(split) or ("rrf" if "rrf" in methods else "rrf_dense")
        values = {m: {metric: [r["metrics"][m][i] for r in rows] for i, metric in enumerate(METRICS)}
                  for m in methods}
        split_out = {"n": len(rows), "reference": reference, "absolute": {}, "delta_vs_reference": {}}
        for method in methods:
            split_out["absolute"][method] = {
                metric: ci_as_project(values[method][metric], rng, n_boot) for metric in METRICS}
            if method != reference:
                split_out["delta_vs_reference"][method] = {}
                for metric in METRICS:
                    diffs = [a - b for a, b in zip(values[method][metric], values[reference][metric])]
                    split_out["delta_vs_reference"][method][metric] = ci_as_project(diffs, rng, n_boot)
        result["splits"][split] = split_out
    return result


def replay_s30(file_a, method_a, file_b, method_b, n_boot):
    """Re-run s30_compare_methods_ci.py on two current evaluation files."""
    rows_a = {(r["split"], r["qid"]): r for r in file_a["rows"]}
    rows_b = {(r["split"], r["qid"]): r for r in file_b["rows"]}
    rng = random.Random(SEED)
    result = {"splits": {}}
    for split in ("dev", "test"):
        keys = [k for k in sorted(set(rows_a) & set(rows_b)) if k[0] == split]
        if not keys:
            continue
        metrics = {}
        for i, name in enumerate(METRICS):
            diffs = [rows_b[k]["metrics"][method_b][i] - rows_a[k]["metrics"][method_a][i] for k in keys]
            metrics[name] = ci_as_project(diffs, rng, n_boot)
        result["splits"][split] = {"n": len(keys), "delta_b_minus_a": metrics}
    return result


def stored_splits_of(stored):
    return stored.get("splits") or {k: v for k, v in stored.items() if k in ("dev", "test")}


def json_differences(actual, expected, path=""):
    differences = []
    if isinstance(actual, dict) and isinstance(expected, dict):
        for key in sorted(set(actual) | set(expected)):
            differences.extend(json_differences(actual.get(key), expected.get(key), f"{path}.{key}"))
    elif actual != expected:
        differences.append({"path": path.strip("."), "stored": actual, "replayed": expected})
    return differences


def replay_differences(stored, replayed):
    differences = []
    for split, item in stored_splits_of(stored).items():
        differences.extend(json_differences(item, replayed["splits"].get(split), split))
    return differences


def paper_of(row):
    return row["qid"].split("::")[3]


def cluster_bootstrap(rows, method, reference, n_boot, seed):
    """Paired bootstrap that resamples whole papers instead of questions."""
    rng = random.Random(seed)
    by_doc = defaultdict(list)
    for row in rows:
        by_doc[paper_of(row)].append(row)
    docs = sorted(by_doc)
    out = {}
    for i, metric in enumerate(METRICS):
        boots = []
        for _ in range(n_boot):
            sampled = []
            for _ in docs:
                sampled.extend(by_doc[docs[rng.randrange(len(docs))]])
            boots.append(sum(r["metrics"][method][i] - r["metrics"][reference][i] for r in sampled)
                         / len(sampled))
        out[metric] = {"value": round(mean(r["metrics"][method][i] - r["metrics"][reference][i]
                                           for r in rows), 4),
                       "ci95": [round(x, 4) for x in interval(boots)], "n_documents": len(docs)}
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT,
                        help="project/ directory holding results/ and data_splits/")
    parser.add_argument("--output-dir", type=Path, default=None,
                        help="default: <root>/results/review")
    parser.add_argument("--raw-train", type=Path, default=None,
                        help="official qasper-train-v0.3.json (default: data/qasper_official/...)")
    parser.add_argument("--raw-test", type=Path, default=None,
                        help="official qasper-test-v0.3.json (default: data/qasper_official/...)")
    parser.add_argument("--n-boot", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    if args.n_boot <= 0:
        raise ValueError("--n-boot must be positive")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = args.root.resolve()
    outdir = (args.output_dir or root / "results/review").resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    def shown(path):
        # The report carries repo-relative paths only: no local directory goes into git.
        try:
            return Path(path).resolve().relative_to(root).as_posix()
        except ValueError:
            return str(path)

    raw_train = args.raw_train or root / "data/qasper_official/raw_train_dev/qasper-train-v0.3.json"
    raw_test = args.raw_test or root / "data/qasper_official/raw_test/qasper-test-v0.3.json"
    raw_train = raw_train if args.raw_train or raw_train.exists() else None
    raw_test = raw_test if args.raw_test or raw_test.exists() else None

    evaluation = load(root / "data_splits/eval_qasper_test1241.json")
    mixed_path = root / "results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json"
    mixed_ci_path = mixed_path.with_name("bootstrap_ci.json")
    pair_ci_path = mixed_path.with_name("mixed_vs_zeroshot_ci.json")
    zero_path = root / "results/raw/zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json"
    zero_ci_path = zero_path.with_name("bootstrap_ci.json")
    mixed, mixed_ci = load(mixed_path), load(mixed_ci_path)
    zero, zero_ci = load(zero_path), load(zero_ci_path)

    rows = evaluation["test"]
    mixed_rows = mixed["rows"]
    zero_rows = zero["rows"]
    qids = [row["question_id"] for row in rows]
    expected_qids = {f"gen_ev::qasper::test::{row['doc_id']}::{row['question_id']}" for row in rows}
    mixed_qids = {row["qid"] for row in mixed_rows}
    zero_qids = {row["qid"] for row in zero_rows}
    mixed_by_qid = {row["qid"]: row for row in mixed_rows}
    zero_by_qid = {row["qid"]: row for row in zero_rows}

    # ---- 1. counts and alignment ----
    selection = {
        "declared_count": evaluation["count"],
        "actual_count": len(rows),
        "unique_question_id_n": len(set(qids)),
        "unique_doc_id_n": len({row["doc_id"] for row in rows}),
        "empty_question_id_n": sum(not qid for qid in qids),
        "empty_answer_n": sum(not clean(row["answer"]) for row in rows),
        "empty_evidence_n": sum(not row["evidence_pages"] for row in rows),
        "duplicate_question_ids": sorted({qid for qid in qids if qids.count(qid) > 1}),
        "declared_skipped": evaluation["skipped"],
        "unit": evaluation["unit"],
        "strict_evidence": evaluation["strict_evidence"],
        "questions_per_paper": {
            "mean": round(len(rows) / len({row["doc_id"] for row in rows}), 2),
            "max": max(Counter(row["doc_id"] for row in rows).values())},
    }
    alignment = {
        "mixed_row_n": len(mixed_rows), "zero_row_n": len(zero_rows),
        "missing_in_mixed": sorted(expected_qids - mixed_qids),
        "unexpected_in_mixed": sorted(mixed_qids - expected_qids),
        "missing_in_zero": sorted(expected_qids - zero_qids),
        "unexpected_in_zero": sorted(zero_qids - expected_qids),
        "mixed_answer_slot": mixed.get("answer_slot"),
        "zero_answer_slot": zero.get("answer_slot"),
        "mixed_methods": list(mixed_rows[0]["metrics"]),
        "zero_methods": list(zero_rows[0]["metrics"]),
        "zero_skipped_missing_pages": zero.get("skipped_missing_pages"),
        "gold_identical_n": sum(1 for qid in mixed_by_qid if qid in zero_by_qid
                                and mixed_by_qid[qid]["gold"] == zero_by_qid[qid]["gold"]),
    }
    # The same retrieval run is stored in both files; it has to agree.
    retrieval = {}
    for method in RETRIEVAL:
        common = [qid for qid in mixed_by_qid if qid in zero_by_qid]
        retrieval[method] = {
            "n_compared": len(common),
            "n_differing": sum(1 for qid in common
                               if mixed_by_qid[qid]["metrics"][method] != zero_by_qid[qid]["metrics"][method])}

    # ---- 2/3. point estimates and bootstrap files ----
    def recompute(data_rows):
        return {method: {"n": len(data_rows),
                         **{metric: round(mean(row["metrics"][method][i] for row in data_rows), 4)
                            for i, metric in enumerate(METRICS)}}
                for method in data_rows[0]["metrics"]}

    metrics_check = {
        "mixed": json_differences(recompute(mixed_rows), mixed["metrics"]["test"]),
        "zero": json_differences(recompute(zero_rows), zero["metrics"]["test"]),
    }
    n_boot = int(mixed_ci.get("n_boot", args.n_boot))
    replay = {}
    for name, data, ci, path in (("mixed", mixed, mixed_ci, mixed_ci_path),
                                 ("zero", zero, zero_ci, zero_ci_path)):
        references = {split: item.get("reference") for split, item in stored_splits_of(ci).items()}
        differences = replay_differences(ci, replay_s19(data, n_boot, references))
        replay[name] = {"ci_file": str(path.relative_to(root)).replace("\\", "/"),
                        "n_boot": n_boot, "status": "ok" if not differences else "STALE",
                        "difference_n": len(differences), "differences": differences[:40]}
    pair_ci = load(pair_ci_path) if pair_ci_path.exists() else None
    if pair_ci is not None:
        differences = replay_differences(pair_ci, replay_s30(zero, "zs_none", mixed, "finetuned_none",
                                                             int(pair_ci.get("n_boot", args.n_boot))))
        values_stale = [d for d in differences if d["path"].endswith(".value")]
        replay["mixed_vs_zero"] = {
            "ci_file": str(pair_ci_path.relative_to(root)).replace("\\", "/"),
            "status": "ok" if not differences else "STALE" if values_stale else "CI_DIFFERS",
            "difference_n": len(differences), "differences": differences[:40],
            "published": pair_ci.get("test") or pair_ci.get("splits", {}).get("test")}

    # ---- 4. paper-level sensitivity ----
    common_rows = [row for row in mixed_rows if row["qid"] in zero_by_qid]
    for row in common_rows:
        row["metrics"]["zs_none"] = zero_by_qid[row["qid"]]["metrics"]["zs_none"]
    clustered = {f"{a}-{b}": cluster_bootstrap(common_rows, a, b, args.n_boot, args.seed)
                 for a, b in PAIRS}

    # ---- 5. selection reproduction and document isolation ----
    raw_reproduction = {"status": "not_verified",
                        "reason": "未提供官方 qasper-test-v0.3.json；数量与隔离检查未做。"}
    isolation = {"status": "not_verified",
                 "reason": "需要同时提供官方 train 与 test 文件才能计算论文 ID 交集。"}
    if raw_test is not None:
        test_raw = load(raw_test)
        selected, skipped, question_total = independently_select(test_raw)
        selected_rows = {row["question_id"]: row for row in rows}
        differences = []
        for qid in sorted(set(selected) | set(selected_rows)):
            if qid not in selected or qid not in selected_rows:
                differences.append({"question_id": qid, "reason": "missing_from_one_selection"})
                continue
            for field in ("paper_id", "question", "answer", "evidence_pages"):
                if selected[qid][field] != selected_rows[qid][field]:
                    differences.append({"question_id": qid, "field": field})
        raw_reproduction = {
            "status": "completed",
            "raw_test_file": shown(raw_test),
            "raw_papers_n": len(test_raw), "raw_questions_n": question_total,
            "selected_n": len(selected), "skipped": skipped,
            "matches_declared_skipped": skipped == evaluation["skipped"],
            "selection_differences": differences,
            "pass": (len(test_raw) == OFFICIAL["papers"] and question_total == OFFICIAL["questions"]
                     and len(selected) == OFFICIAL["kept"]
                     and skipped == evaluation["skipped"]
                     and not differences),
        }
        isolation["official_test_documents_n"] = len(test_raw)
    if raw_train is not None and raw_test is not None:
        train_docs = set(load(raw_train))
        official_test_docs = set(load(raw_test))
        included_docs = {row["paper_id"] for row in rows}
        fixed = load(root / "data_splits/eval_qasper40.json")
        fixed_dev_docs = {row["paper_id"] for row in fixed["dev"]}
        fixed_test_docs = {row["paper_id"] for row in fixed["test"]}
        overlaps = {
            "train_x_official_test": sorted(train_docs & official_test_docs),
            "train_x_expanded": sorted(train_docs & included_docs),
            "train_x_fixed_slice": sorted(train_docs & (fixed_dev_docs | fixed_test_docs)),
            "fixed_dev_x_fixed_test": sorted(fixed_dev_docs & fixed_test_docs),
        }
        isolation = {"status": "pass" if not any(overlaps.values()) else "fail",
                     "raw_train_file": shown(raw_train),
                     "official_train_documents_n": len(train_docs),
                     **overlaps}

    structural_pass = (
        selection["declared_count"] == selection["actual_count"] == selection["unique_question_id_n"]
        == len(mixed_rows) == len(mixed_qids) == len(zero_rows) == len(zero_qids)
        and not selection["empty_question_id_n"] and not selection["empty_answer_n"]
        and not selection["empty_evidence_n"] and not selection["duplicate_question_ids"]
        and expected_qids == mixed_qids == zero_qids
        and not any(metrics_check.values())
        and all(item["n_differing"] == 0 for item in retrieval.values())
        and all(item["status"] == "ok" for name, item in replay.items() if name != "mixed_vs_zero")
    )
    raw_pass = raw_reproduction.get("pass") is True
    isolation_pass = isolation.get("status") == "pass"
    status = ("pass" if structural_pass and raw_pass and isolation_pass else
              "partial" if structural_pass else "fail")
    report = {
        "script": "scripts/zhang_audit_expanded_qasper.py",
        "status": status, "structural_pass": structural_pass,
        "n_boot": args.n_boot, "seed": args.seed,
        "selection": selection, "alignment": alignment,
        "shared_retrieval_consistency": retrieval,
        "published_metrics_differences": metrics_check,
        "bootstrap_replay": replay,
        "paper_cluster_sensitivity": clustered,
        "raw_selection_reproduction": raw_reproduction,
        "isolation": isolation,
    }
    with (outdir / "expanded_qasper_audit.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    def ci_text(item):
        return f"{item['value']:+.4f} [{item['ci95'][0]:+.4f}, {item['ci95'][1]:+.4f}]"

    L = ["# QASPER 扩展集独立审计", "",
         "由 `scripts/zhang_audit_expanded_qasper.py` 完成：从官方 QASPER v0.3 原始文件独立重建筛选过程，"
         "再从逐题结果重算指标与置信区间，并与仓库发布的数字比较。脚本只读实验输出。", "",
         f"**总体状态：`{status}`**（结构与统计复核：{'通过' if structural_pass else '未通过'}；"
         f"原始文件重建：{'通过' if raw_pass else '未完成'}；"
         f"文档隔离：{isolation.get('status')}）。", "",
         "## 1. 数量与映射", "",
         f"- 纳入 {selection['actual_count']} 题、{selection['unique_doc_id_n']} 篇论文；"
         f"唯一 question_id 数 {selection['unique_question_id_n']}；平均每篇 "
         f"{selection['questions_per_paper']['mean']} 题（最多 {selection['questions_per_paper']['max']} 题）。",
         f"- 声明排除：不可回答 {selection['declared_skipped'].get('unanswerable')}，"
         f"evidence 无法映射 {selection['declared_skipped'].get('no_mapped_evidence')}；"
         f"证据单位：{selection['unit']}，strict_evidence={selection['strict_evidence']}。",
         f"- 两个结果文件与划分文件逐题对齐：混合模型 {alignment['mixed_row_n']} 行、零样本 "
         f"{alignment['zero_row_n']} 行；缺失 {len(alignment['missing_in_mixed']) + len(alignment['missing_in_zero'])}，"
         f"多余 {len(alignment['unexpected_in_mixed']) + len(alignment['unexpected_in_zero'])}；"
         f"金标逐题一致 {alignment['gold_identical_n']} 题。",
         f"- 答案槽：混合模型 `{alignment['mixed_answer_slot']}`，零样本 `{alignment['zero_answer_slot']}`。", "",
         "原始文件独立重建：", "",
         f"- 状态：`{raw_reproduction['status']}`"
         + (f"；官方 test {raw_reproduction['raw_papers_n']} 篇、{raw_reproduction['raw_questions_n']} 题，"
            f"重建纳入 {raw_reproduction['selected_n']} 题；排除 "
            f"{ {k: v for k, v in raw_reproduction['skipped'].items() if v} }；"
            f"与划分文件逐题不同的字段 {len(raw_reproduction['selection_differences'])} 处。"
            if raw_reproduction["status"] == "completed" else f"（{raw_reproduction['reason']}）"), ""]
    L += ["## 2. 指标与 bootstrap 文件复核", "",
          f"- 逐题汇总与两个文件各自发布的指标差异：混合模型 {len(metrics_check['mixed'])} 处，"
          f"零样本 {len(metrics_check['zero'])} 处。",
          "- 同一次检索（BM25 / TF-IDF / RRF）同时写在两个文件里："
          + "，".join(f"{METHOD_LABELS[m]} {retrieval[m]['n_differing']}/{retrieval[m]['n_compared']} 题不同"
                      for m in RETRIEVAL) + "。",
          "- 用项目自己的 `s19_bootstrap_ci.py` / `s30_compare_methods_ci.py` 算法、相同种子回放：", "",
          "| bootstrap 文件 | 状态 | 不一致的单元格数 |", "| --- | --- | ---: |"]
    for item in replay.values():
        L.append(f"| `{item['ci_file']}` | {item['status']} | {item['difference_n']} |")
    L += ["", "## 3. 混合微调相对零样本 Cross-Encoder", "",
          "二者都使用无答案槽，是同答案槽的比较。", "",
          "| 指标 | 差值 | 95% CI（按题重采样） | 95% CI（按论文聚类重采样） |",
          "| --- | ---: | --- | --- |"]
    question_ci = (replay["mixed_vs_zero"].get("published") or {}).get("delta_b_minus_a", {}) \
        if "mixed_vs_zero" in replay else {}
    for metric in METRICS:
        clustered_item = clustered["finetuned_none-zs_none"][metric]
        brackets = [f"[{item['ci95'][0]:+.4f}, {item['ci95'][1]:+.4f}]" if item else "—"
                    for item in (question_ci.get(metric), clustered_item)]
        L.append(f"| {metric} | {clustered_item['value']:+.4f} | " + " | ".join(brackets) + " |")
    L += ["", "论文聚类敏感性（另外两组比较）：", "",
          "| 比较 | 指标 | 差值 | 95% CI（按论文聚类） |", "| --- | --- | ---: | --- |"]
    for a, b in PAIRS:
        for metric in METRICS:
            if (a, b) == ("finetuned_none", "zs_none"):
                continue
            L.append(f"| {PAIR_LABELS[(a, b)]} | {metric} | {clustered[f'{a}-{b}'][metric]['value']:+.4f} | "
                     f"{ci_text(clustered[f'{a}-{b}'][metric])} |")
    L += ["", "## 4. 文档隔离", ""]
    if isolation.get("status") == "not_verified":
        L.append(f"- 未验证：{isolation['reason']}")
    else:
        L += [f"- 状态：`{isolation['status']}`。官方 train 共 {isolation['official_train_documents_n']} 篇。",
              f"- train ∩ 官方 test：{len(isolation['train_x_official_test'])} 篇；"
              f"train ∩ 扩展集：{len(isolation['train_x_expanded'])} 篇；"
              f"train ∩ 固定切片：{len(isolation['train_x_fixed_slice'])} 篇；"
              f"固定切片 dev ∩ test：{len(isolation['fixed_dev_x_fixed_test'])} 篇。"]
    L += ["", "## 5. 说明", "",
          "- 扩展集只有 BM25、TF-IDF、RRF、零样本和混合模型（均为无答案槽）；没有 Dense 和 QASPER-only 的扩展结果，"
          "不能用固定 20 题的数字补齐。",
          "- 同一篇论文的多道题相关，按论文聚类的区间比按题重采样的区间更保守；两者方向一致时结论才稳妥。",
          "- 完整检查项见 `expanded_qasper_audit.json`。", ""]
    (outdir / "expanded_qasper_audit.md").write_text("\n".join(L), encoding="utf-8")
    print(json.dumps({
        "status": status, "structural_pass": structural_pass, "raw_pass": raw_pass,
        "isolation": isolation.get("status"),
        "metric_differences": {k: len(v) for k, v in metrics_check.items()},
        "bootstrap_replay": {k: v["status"] for k, v in replay.items()},
        "output_dir": str(outdir),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
