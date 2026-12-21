#!/usr/bin/env python3
"""Recompute retrieval tables and paired document-level inference from published rankings."""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reranker_core import hit_metrics
from workshop_common import CFG, MM, RESULTS, check_ids, index, load, question_id, save, sha256, write_text
from workshop_evidence import PUBLISHED
from workshop_retrieval import ARCHIVED, ROOT, get_archive, split_path
from workshop_train import code_versions, execution
from workshop_stats import Clusters, fmt, paired_sign_flip

METRICS = ("hit1", "hit5", "mrr20")
HISTORICAL = ("zero", "qasper_only", "mixed")
TRAINED = ("qasper_matched", "mixed_strict")
PAIRS = [("mixed_strict", "qasper_matched"), ("mixed_strict", "zero"),
         ("qasper_matched", "zero"), ("mixed_strict", "qwen3"), ("mixed_strict", "bge"),
         ("mixed", "qasper_only"), ("mixed", "zero"), ("mixed", "qwen3"),
         ("mixed", "bge"), ("qasper_only", "zero"), ("qwen_hybrid", "rrf"),
         ("qwen_dense", "bm25")]
LABELS = {"qasper": "QASPER 段落", "mm": "MMLongBench-Doc 原生文本页"}


def pool_and_rankings(ds, legacy=False, root=ROOT):
    """Validate dataset, checkpoint, pool and method IDs before joining anything."""
    cfg = load(CFG)
    pool_path = root / f"{ds}_pool.json"
    digest = sha256(pool_path)
    pool = load(pool_path)
    # The 69-question extension is rebuilt from the official release only when requested.
    if pool["dataset"] != ds or (ds != "later" and sha256(split_path(ds)) != pool["split_sha256"]):
        raise ValueError(f"Unexpected split for {ds}")
    rows = index(pool["rows"])
    if any(len(set(r["rrf"])) != len(r["rrf"]) or len(r["rrf"]) != min(20, r["units"])
           or r["doc"] not in pool["text_sha256"] for r in rows.values()):
        raise ValueError(f"Invalid candidate set in {ds}")
    names = list(HISTORICAL)
    if not legacy:
        names.extend(f"{arm}_{seed}" for arm in TRAINED for seed in cfg["train"]["seeds"])
    runtime = None
    for name in names:
        meta = load(root / f"{ds}_{name}.json")
        if (meta["pool_sha256"] != digest or meta["dataset"] != ds or meta["name"] != name
                or meta["model_revision"] != cfg["revision"]):
            raise ValueError(f"Conflicting experiment metadata: {ds}/{name}")
        if not legacy:
            if runtime is None:
                runtime = meta["runtime"]
            if (runtime != meta["runtime"] or not runtime["device"].startswith("Ascend")
                    or runtime["source_sha256"] != sha256("scripts/workshop_rank.py")):
                raise ValueError(f"Inconsistent ranking runtime: {ds}/{name}")
        if name not in HISTORICAL:
            train = load(root / "training" / f"{name}.json")
            arm, seed = name.rsplit("_", 1)
            plan = cfg["train"]
            if (train["history"][-1]["sha256"] != meta["checkpoint_sha256"]
                    or train["code_sha256"] not in code_versions() or train["args"].get("slot_study") is not None
                    or train["args"]["device"] != execution()["backend"]
                    or train["accelerator"] != runtime["device"]
                    or train["slots"] != {"none": plan["expected_rows"]}
                    or train["revision"] != cfg["revision"] or train["runtime_slot"] != "none"
                    or len(train["history"]) != plan["epochs"]
                    or any(e["steps"] != plan["steps_per_epoch"] for e in train["history"])
                    or any(train["args"][k] != plan[k] for k in ("batch_size", "max_length", "lr", "epochs"))
                    or train["history"][-1]["epoch"] != cfg["train"]["epoch_for_test"]
                    or train["seed"] != int(seed) or train["pairs_sha256"] != cfg["train"]["arms"][arm]["sha256"]):
                raise ValueError(f"Checkpoint mismatch: {ds}/{name}")
        check_ids(meta["rankings"], rows, name)
        for key, order in meta["rankings"].items():
            if sorted(order) != sorted(rows[key]["rrf"]):
                raise ValueError(f"Not a permutation of the candidate pool: {name}/{key}")
            rows[key][name] = order
    return list(rows.values()), names


def archive_differences(ds, native):
    changes = {}
    for name in HISTORICAL:
        if name not in ARCHIVED[ds]:
            continue
        saved = get_archive(ds, name)
        check_ids(saved, (r["archive"] for r in native))
        field = "zs_none_top5" if name == "zero" else "finetuned_none_top5"
        rows = []
        for r in native:
            old = saved[r["archive"]][field]
            new = r[name][:5]
            if old != new:
                before = hit_metrics(old, r["gold"])
                after = hit_metrics(new, r["gold"])
                rows.append({"qid": r["qid"], "same_set": set(old) == set(new),
                             "hit1_delta": after[0]-before[0], "hit5_delta": after[1]-before[1]})
        if [r["qid"] for r in rows] != load(ROOT / f"{ds}_{name}.json")["archive_top5_mismatches"]:
            raise ValueError("Archive comparison differs from inference-time audit")
        changes[name] = {"top5_changed": len(rows), "set_changed": sum(not r["same_set"] for r in rows),
                         "net_hit1": sum(r["hit1_delta"] for r in rows),
                         "net_hit5": sum(r["hit5_delta"] for r in rows), "rows": rows}
    return changes


def baseline_metrics(ds, rows, root=ROOT):
    """The API archives contain top five and the reciprocal rank over 20 candidates."""
    dense = load(root / f"{ds}_dense.json")
    if dense["spec_sha256"] != sha256("configs/dense_v1.json"):
        raise ValueError("Embedding protocol changed")
    if dense["split_sha256"] != load(root / f"{ds}_pool.json")["split_sha256"]:
        raise ValueError("Mismatch between dense and sparse questions")
    native = [r for r in rows if not r["ocr"]]
    cache = index(dense["rows"])
    check_ids(cache, (r["qid"] for r in native), "dense results")
    check_ids(dense["excluded"], (r["qid"] for r in rows if r["ocr"]), "dense exclusions")
    api_scores = {}
    for name in ("bge", "qwen3"):
        prior = get_archive(ds, name)
        check_ids(prior, (r["archive"] for r in native), name)
        values = []
        for row in native:
            archived = prior[row["archive"]]
            order, m = archived["zs_none_top5"], archived["metrics"]["zs_none"]
            partial = hit_metrics(order, row["gold"])
            if (len(set(order)) != min(5, len(row["rrf"])) or set(order) - set(row["rrf"])
                    or set(archived["gold"]) != set(row["gold"]) or list(partial[:2]) != m[:2]
                    or (partial[1] and abs(m[2]-partial[2]) > 1e-7)
                    or (not partial[1] and m[2] != 0 and not 1/20 <= m[2] <= 1/6)):
                raise ValueError(f"Inconsistent {name} result for {row['qid']}")
            row[name] = order
            values.append(m)
        api_scores[name] = np.array(values)
    for row in native:
        item = cache[row["qid"]]
        if set(row["gold"]) != set(item["gold"]) or row["doc"] != item["doc"]:
            raise ValueError("Embedding results misaligned")
        for method in ("qwen_dense", "qwen_hybrid"):
            order = item[method]
            if len(order) != len(set(order)) or len(order) != min(20, row["units"]):
                raise ValueError("Bad dense ranking")
            row[method] = order
    return api_scores


def per_method(rows, names, extra=None, mask_ocr=False):
    arrays = {name: np.asarray([hit_metrics([] if mask_ocr and r["ocr"] else r[name], r["gold"])
                                for r in rows], dtype=float) for name in names}
    arrays.update(extra or {})
    return arrays


def estimate(rows, arrays, detailed=False, first_metric="hit1"):
    """Question weights are equal. A training seed is never treated as a new question."""
    cfg = load(CFG)
    docs = [r["doc"] for r in rows]
    seeds = cfg["train"]["seeds"]
    samples, seed_scores = {}, {}
    for name, values in arrays.items():
        if not any(name.startswith(arm + "_") for arm in TRAINED):
            samples[name] = values
    for arm in TRAINED:
        variants = [f"{arm}_{seed}" for seed in seeds]
        if any(v in arrays for v in variants):
            per_seed = np.stack([arrays[v] for v in variants])
            samples[arm] = per_seed.mean(axis=0)
            seed_scores[arm] = per_seed.mean(axis=1)
    result = {"n": len(rows), "documents": len(set(docs)),
              "no_mapped_gold": sum(not r["gold"] for r in rows),
              "candidate_hit20": sum(bool(set(r["gold"]) & set(r["rrf"])) for r in rows),
              "means": {k: a.mean(axis=0).round(6).tolist() for k, a in samples.items()}}
    if seed_scores:
        seed_scores["mixed_strict - qasper_matched"] = seed_scores["mixed_strict"] - seed_scores["qasper_matched"]
        result["training_variation"] = {
            k: {"scores": dict(zip(map(str, seeds), a.round(6).tolist())),
                "sd": a.std(axis=0, ddof=1).round(6).tolist()} for k, a in seed_scores.items()}
    # All named contrasts use identical draws within each population.
    boot = Clusters(docs, **cfg["inference"])
    if detailed:
        result["intervals"] = {k: boot.intervals(v) for k, v in samples.items()}
    result["paired"] = {}
    for left, right in PAIRS:
        if left not in samples or right not in samples:
            continue
        if not detailed and (left, right) not in (PAIRS[0], PAIRS[1], ("mixed", "zero")):
            continue
        diff = samples[left] - samples[right]
        effect = {"delta": boot.intervals(diff)}
        if len(set(docs)) <= 50:
            scale = len(seeds) if left in TRAINED or right in TRAINED else 1
            effect[f"flip_{first_metric}"] = paired_sign_flip(np.rint(diff[:, 0]*scale).astype(int), docs)
        if detailed:
            effect["mean_by_doc"] = [round(float(np.mean([diff[np.array(docs) == d, j].mean()
                                                         for d in sorted(set(docs))])), 6) for j in range(3)]
        result["paired"][f"{left} - {right}"] = effect
    return result


def coverage_at_five(order, gold):
    """Question-weighted recall, with the whole mapped set in the denominator."""
    targets = set(gold)
    if not targets or len(set(order)) != len(order):
        raise ValueError("Expected nonempty evidence and a ranking of distinct units")
    n = len(targets.intersection(order[:5]))
    return int(n > 0), n / len(targets), int(n == len(targets))


def ceiling(rows, pool):
    """Mutually exclusive reasons why even an oracle reranker cannot recover all labels."""
    counts = dict(over_five=0, unindexed=0, outside_pool=0, feasible=0)
    for r in rows:
        targets, candidates = set(r["gold"]), set(r[pool])
        if not targets or targets.intersection(candidates) - set(r["indexed_gold"]):
            raise ValueError("Candidate and index disagree on annotated evidence")
        if len(targets) > 5:
            counts["over_five"] += 1
        elif targets - set(r["indexed_gold"]):
            counts["unindexed"] += 1
        elif targets - candidates:
            counts["outside_pool"] += 1
        else:
            counts["feasible"] += 1
    return counts


def multi_evidence(rows, methods, complete):
    eligible = [r for r in rows if r["qid"] in complete and len(set(r["gold"])) > 1]
    if not eligible:
        raise ValueError("Missing fully mapped multi-evidence questions")
    names = ["bm25", "rrf", "qwen_dense", "qwen_hybrid", *methods, "bge", "qwen3"]
    scores = {name: np.asarray([coverage_at_five(r[name], r["gold"]) for r in eligible])
              for name in names}
    ranking = estimate(eligible, scores, detailed=True, first_metric="hit5")
    ranking["metrics"] = ["hit5", "recall5", "all5"]
    ranking["ceilings"] = {k: ceiling(eligible, k) for k in ("rrf", "qwen_hybrid")}
    return ranking


def evaluate(ds, legacy=False):
    rows, methods = pool_and_rankings(ds, legacy)
    base = ["bm25", "rrf", *methods]
    native = [r for r in rows if not r["ocr"]]
    api = baseline_metrics(ds, rows)
    arrays = per_method(native, ["bm25", "rrf", "qwen_dense", "qwen_hybrid", *methods], api)
    output = {"dataset": ds, "metrics": METRICS, "inference": load(CFG)["inference"],
              "archive_comparison": archive_differences(ds, native),
              "primary": estimate(native, arrays, detailed=True)}
    sensitivity = {}

    def add(name, population, mask=False):
        if mask:
            population = [dict(r, rrf=[]) if r["ocr"] else r for r in population]
        sensitivity[name] = estimate(population, per_method(population, base, mask_ocr=mask))

    if ds == "mm":
        add("native_indexed_gold", [r for r in native if r["indexed_gold"]])
        add("no_ocr_all60", rows, True)
        add("ocr_all60", rows)
        add("scan_only", [r for r in rows if r["ocr"]])
        source = {question_id(r): r for r in load(MM)["test"]}
        ranked = index(rows)
        check_ids(ranked, source)
        complete = {k for k, row in source.items() if row["evidence_pages"]
                    and {int(p)-1 for p in row["evidence_pages"]} == set(ranked[k]["gold"])}
        counts = load(RESULTS / "data/mm_page_counts.json")
        for mode, offsets in (("strict0", [0]), ("dual", [1, 0])):
            adjusted = []
            for r in native:
                doc = r["doc"]
                raw = source[r["qid"]]["evidence_pages"]
                # Original PDF page counts are stored in the derived audit, independent of OCR.
                n = counts[doc]
                adjusted.append(dict(r, gold=sorted({p-off for p in raw for off in offsets if 0 <= p-off < n})))
            add(mode, adjusted)
    else:
        evidence = index(load(PUBLISHED)["rows"])
        later, names = pool_and_rankings("later", legacy)
        if names != methods:
            raise ValueError("Models must be the same on all evidence subsets")
        check_ids((r["qid"] for r in later), (k for k, r in evidence.items() if r["status"] == "later_only"))
        check_ids((r["qid"] for r in native), (k for k, r in evidence.items() if r["status"] == "retained"))
        if any(set(r["gold"]) != set(evidence[r["qid"]]["first"]) or
               r["doc"] != evidence[r["qid"]]["doc"] for r in native):
            raise ValueError("Primary evidence differs from the first answerable annotation")
        complete = {r["qid"] for r in native if evidence[r["qid"]]["first_complete"]}
        add("complete_first_reference", [r for r in native if r["qid"] in complete])
        union = [dict(r, gold=evidence[r["qid"]]["union"]) for r in native]
        add("union_same_questions", union)
        add("union_later_only", later)
        add("union_all_eligible", union + later)
        for name, condition in (("one_gold", 1), ("multiple_gold", 2)):
            add(name, [r for r in native if min(2, len(r["gold"])) == condition])
    output["sensitivity"] = sensitivity
    output["multi_evidence"] = multi_evidence(native, methods, complete)
    return output


def render_coverage(data):
    summary = data["multi_evidence"]
    target = ("首个可答标注的每条证据都能映射，且对应至少两个不同段落" if data["dataset"] == "qasper"
              else "原生文本可检索，且全部严格标注都能映射到原文，至少涉及两个不同页面")
    lines = ["", "## 多处证据能否找全", "",
             f"选取{target}的问题，共 {summary['n']} 题、{summary['documents']} 份文档。"
             "Hit@5 要求至少命中一处，Recall@5 先对每题计算找到的标注比例再取平均，"
             "全部命中要求前五覆盖该题的所有指定标注。未进入索引或候选的标注仍保留在分母。", "",
             "| 方法 | Hit@5 | Recall@5 | 全部命中 |", "|---|---:|---:|---:|"]
    for method, values in summary["means"].items():
        lines.append(f"| {method} | " + " | ".join(f"{v:.4f}" for v in values) + " |")
    lines += ["", "| 文档配对差值与 95% 区间 | Δ Hit@5 | Δ Recall@5 | Δ 全部命中 |", "|---|---:|---:|---:|"]
    for name in ("mixed_strict - qasper_matched", "mixed - zero", "mixed - qwen3", "qwen_hybrid - rrf"):
        if name in summary["paired"]:
            lines.append(f"| {name} | " + " | ".join(map(fmt, summary["paired"][name]["delta"])) + " |")
    lines += ["", "| 前 20 候选 | 标注超过五处 | 索引缺失 | 候选缺失 | 有可能找全 |",
              "|---|---:|---:|---:|---:|"]
    for name, counts in summary["ceilings"].items():
        lines.append(f"| {name} | " + " | ".join(str(n) for n in counts.values()) + " |")
    lines += ["", "最后一表按从左到右的顺序将每道题归入一个类别。"
              "只有最后一列的题才有机会经重排在前五找全标注。"
              "这是一项事后覆盖率检查，未要求段落或页面全部内容都对阅读器可见。"
              "不同标注者可能采用不同证据，覆盖指定标注也无法单独证明回答正确。"]
    return lines


def render(data):
    p = data["primary"]
    lines = [f"# {LABELS[data['dataset']]}的检索结果", "",
             f"共 {p['n']} 题，来自 {p['documents']} 份文档。稀疏 RRF 的前 20 个候选中有 "
             f"{p['candidate_hit20']} 题命中至少一条标注。无可映射金标的 {p['no_mapped_gold']} 题计为未命中。",
             "", "| 模型 | Hit@1 | Hit@5 | MRR@20 |", "|---|---:|---:|---:|"]
    for name, mean in p["means"].items():
        sd = p.get("training_variation", {}).get(name, {}).get("sd")
        vals = [f"{v:.4f}" + (f" ± {sd[i]:.4f}" if sd else "") for i, v in enumerate(mean)]
        lines.append(f"| {name} | " + " | ".join(vals) + " |")
    lines += ["", "## 题目配对、整篇文档抽样的 95% 区间", "",
              "| 比较 | Δ Hit@1 | Δ Hit@5 | Δ MRR@20 |", "|---|---:|---:|---:|"]
    for name, row in p["paired"].items():
        lines.append(f"| {name} | " + " | ".join(map(fmt, row["delta"])) + " |")
    if "training_variation" in p:
        lines += ["", "## 同一种子的训练对照", "",
                  "| 随机种子 | 仅 QASPER Hit@1 | 混合 Hit@1 | Δ Hit@1 | Δ Hit@5 | Δ MRR@20 |",
                  "|---|---:|---:|---:|---:|---:|"]
        v = p["training_variation"]
        for seed, delta in v["mixed_strict - qasper_matched"]["scores"].items():
            lines.append(f"| {seed} | {v['qasper_matched']['scores'][seed][0]:.4f} | "
                         f"{v['mixed_strict']['scores'][seed][0]:.4f} | "
                         + " | ".join(f"{x:+.4f}" for x in delta) + " |")
    lines += ["", "## 稳健性分析", "",
              "| 口径 | 题数 | 文档 | 候选命中 | 新混合减匹配对照 Δ Hit@1 | 原混合减零样本 Δ Hit@1 |",
              "|---|---:|---:|---:|---:|---:|"]
    for key, sub in data["sensitivity"].items():
        terms = [fmt(sub["paired"][pair]["delta"][0]) if pair in sub["paired"] else "—"
                 for pair in ("mixed_strict - qasper_matched", "mixed - zero")]
        lines.append(f"| {key} | {sub['n']} | {sub['documents']} | {sub['candidate_hit20']} | "
                     + " | ".join(terms) + " |")
    lines += ["", "MRR 统一截断到 20。BM25、RRF、qwen_dense 及 qwen_hybrid 是全文检索，"
              "其他模型重排相同的稀疏 RRF 前 20 个候选。mixed 和 qasper_only 指历史模型。",
              "新训练的 ± 表示三个种子的样本标准差。区间先对同题各次训练取均值，再按文档抽样 10,000 次，"
              "仅表示这些训练运行给定时的文档抽样不确定性。第一行新训练比较的 Hit@1 为主要指标，其余结果用于探索。"]
    if data["dataset"] == "mm":
        lines += ["原生可索引金标、两种页码假设、全 60 题的缺页计零和 OCR 补测均单列。"
                  "缺少文本时按零命中处理，OCR 仅补全原本不可检索的文档。各对照的双侧文档符号置换结果见同名 JSON。"]
    else:
        lines += ["多参考分析分别考察相同题目的金标并集和加入另外 69 题后的并集。更宽的金标会改变命中难度。"]
    lines += render_coverage(data)
    lines += ["", "## 历史排序与重跑的差异", "",
              "下表比较同一批可直接提取文本的问题。前五顺序变化包含集合变化。净变化以题数计，方向为重跑减历史。", "",
              "| 模型 | 前五顺序变化 | 前五集合变化 | Hit@1 净变化 | Hit@5 净变化 |",
              "|---|---:|---:|---:|---:|"]
    for name, row in data["archive_comparison"].items():
        lines.append(f"| {name} | {row['top5_changed']} | {row['set_changed']} | "
                     f"{row['net_hit1']:+d} | {row['net_hit5']:+d} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dataset", nargs="+", choices=LABELS, default=list(LABELS))
    ap.add_argument("--out", type=Path, default=ROOT)
    ap.add_argument("--legacy-only", action="store_true", help="Audit old checkpoints before training")
    args = ap.parse_args()
    if args.legacy_only and args.out == ROOT:
        ap.error("Specify a separate --out when using --legacy-only")
    for ds in args.dataset:
        result = evaluate(ds, args.legacy_only)
        save(args.out / f"{ds}_summary.json", result)
        write_text(args.out / f"{ds}_summary.md", render(result))
        print(ds, result["primary"]["n"], result["primary"]["means"])


if __name__ == "__main__":
    main()
