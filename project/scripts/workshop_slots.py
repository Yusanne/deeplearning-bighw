#!/usr/bin/env python3
"""Measure training-only reference exposure at a matched update and padding budget."""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reranker_core import hit_metrics
from workshop_common import CFG, RESULTS, check_ids, index, load, save, sha256, write_text
from workshop_retrieval import ROOT
from workshop_stats import Clusters, fmt
from workshop_train import STUDY, study_spec, code_versions

OUT = RESULTS / "slots"


def verify_pair(control, privileged):
    cfg = load(CFG)
    plan = cfg["train"]
    for key in ("seed", "accelerator", "positives", "examples", "sources", "questions", "revision",
                "torch", "torch_npu", "transformers", "pos_weight", "code_sha256", "question_schedule_sha256",
                "batch_sha256", "padding_sha256", "pairs_sha256"):
        if control[key] != privileged[key]:
            raise ValueError(f"Slot study mismatch in {key}")
    for arm, t in (("control", control), ("privileged", privileged)):
        num = t["examples"]
        if (t["slot_study"] != arm or t["args"]["slot_study"] != arm
                or t["pairs_sha256"] != plan["arms"]["mixed_strict"]["sha256"]
                or t["code_sha256"] != code_versions()[0] or t["revision"] != cfg["revision"]
                or t["args"]["device"] != "npu" or t["runtime_slot"] != "none"
                or num != plan["expected_rows"] or len(t["history"]) != 2
                or any(t["args"][k] != plan[k] for k in ("epochs", "batch_size", "lr", "max_length"))
                or [e["epoch"] for e in t["history"]] != [1, 2]
                or any(e["steps"] != plan["steps_per_epoch"] for e in t["history"])):
            raise ValueError(f"Incompatible {arm} run")
        slots = t["slots_by_epoch"]
        if (len(slots) != 2 or any(s["gold"] + s["none"] != num for s in slots)
                or sum(s["gold"] for s in slots) != (num if arm == "privileged" else 0)):
            raise ValueError("Unexpected training answer exposure")


def ranked(ds):
    path = ROOT / f"{ds}_pool.json"
    pool = index(load(path)["rows"])
    spec = study_spec()
    for seed in spec["seeds"]:
        logs = {arm: load(OUT / "training" / f"{arm}_{seed}.json") for arm in spec["arms"]}
        verify_pair(**logs)
        reference = load(ROOT / f"{ds}_mixed_strict_{seed}.json")
        for name in ["control", "privileged", "mixed_strict"]:
            key = f"{name}_{seed}"
            meta = reference if name == "mixed_strict" else load(OUT / f"{ds}_{key}.json")
            if meta["name"] != key or meta["dataset"] != ds or meta["pool_sha256"] != sha256(path):
                raise ValueError("Wrong candidate set, arm or dataset")
            if name != "mixed_strict" and (logs[name]["seed"] != seed
                    or logs[name]["history"][-1]["sha256"] != meta["checkpoint_sha256"]
                    or meta["runtime"] != reference["runtime"] or meta["model_revision"] != reference["model_revision"]):
                raise ValueError(f"Wrong checkpoint or runtime for {key}")
            check_ids(meta["rankings"], pool)
            for qid, order in meta["rankings"].items():
                if sorted(pool[qid]["rrf"]) != sorted(order):
                    raise ValueError("Slot study changed the candidate set")
                pool[qid][key] = order
    return list(pool.values())


def omit_seed(seeds, scores):
    """Leave out an entire pair at a time. This is a sensitivity check, not a CI."""
    scores = np.asarray(scores, dtype=float)
    if (len(seeds) < 2 or len(set(seeds)) != len(seeds) or scores.ndim != 2
            or scores.shape[0] != len(seeds) or not np.isfinite(scores).all()):
        raise ValueError("Expected one finite vector per unique paired seed")
    return {str(seed): np.delete(scores, j, axis=0).mean(axis=0).round(6).tolist()
            for j, seed in enumerate(seeds)}


def estimate(rows):
    spec = study_spec()
    docs = [r["doc"] for r in rows]
    boot = Clusters(docs, **load(CFG)["inference"])
    by_seed = {arm: np.array([[hit_metrics(r[f"{arm}_{s}"], r["gold"]) for r in rows]
                             for s in spec["seeds"]]) for arm in [*spec["arms"], "mixed_strict"]}
    result = {"n": len(rows), "documents": len(set(docs)),
              "means": {arm: arr.mean(axis=(0, 1)).round(6).tolist() for arm, arr in by_seed.items()},
              "paired": {}}
    for a, b in [("privileged", "control"), ("control", "mixed_strict")]:
        delta = by_seed[a] - by_seed[b]
        scores = delta.mean(axis=1)
        result["paired"][f"{a} - {b}"] = {
            "intervals": boot.intervals(delta.mean(axis=0)),
            "by_seed": dict(zip(map(str, spec["seeds"]), scores.round(6).tolist())),
            "without_seed": omit_seed(spec["seeds"], scores),
            "sd": scores.std(axis=0, ddof=1).round(6).tolist()}
    return result


def summarize(out):
    mm = ranked("mm")
    result = {"plan_sha256": sha256(STUDY), "metrics": ["hit1", "hit5", "mrr20"],
              "qasper": estimate(ranked("qasper")), "mm_native": estimate([r for r in mm if not r["ocr"]]),
              "mm_all": estimate(mm)}
    save(out / "summary.json", result)
    lines = ["# 仅在训练阶段引入参考答案", "",
             "两组从相同的初始模型开始。每道题的所有候选在每轮都出现一次。"
             "privileged 组每道训练题有一轮可见参考答案，另一轮使用空答案标记。"
             "control 组两轮都使用空答案标记。两组共享批次顺序、填充宽度、训练标签和更新次数。"
             "测试时均使用空答案标记。", "",
             "| 任务 | 题数 | 模型 | Hit@1 | Hit@5 | MRR@20 |", "|---|---:|---|---:|---:|---:|"]
    tasks = ["qasper", "mm_native", "mm_all"]
    for task in tasks:
        x = result[task]
        for arm, values in x["means"].items():
            lines.append(f"| {task} | {x['n']} | {arm} | " + " | ".join(f"{v:.4f}" for v in values) + " |")
    lines += ["", "| 任务 | 配对比较 | Δ Hit@1 | Δ Hit@5 | Δ MRR@20 |",
              "|---|---|---:|---:|---:|"]
    for task in tasks:
        for key, delta in result[task]["paired"].items():
            lines.append(f"| {task} | {key} | " + " | ".join(map(fmt, delta["intervals"])) + " |")
    lines += ["", "三个种子先按题配对平均。表中 95% 区间基于整份文档重采样。"
              "第二项比较用初次严格混合实验作参照，反映重新训练和填充策略的综合变化。"
              "训练时增加答案可能挤占原文的词元预算。本实验没有加入生成答案，也无法解释历史训练的全部差异。"]
    lines += ["", "## 逐个去掉一对训练", "",
              "每行比较同一种子的 privileged 与 control。最后一列去除这一对，计算另两对的平均差值。"
              "主表始终保留全部三对训练。逐个去掉一对只检查结果对训练随机性的敏感程度。", "",
              "| 任务 | 种子 | Δ Hit@1 | Δ Hit@5 | Δ MRR@20 | 去掉该对后的 Δ Hit@1 |",
              "|---|---:|---:|---:|---:|---:|"]
    for task in tasks:
        change = result[task]["paired"]["privileged - control"]
        for seed, values in change["by_seed"].items():
            left = change["without_seed"][seed][0]
            lines.append(f"| {task} | {seed} | " + " | ".join(f"{v:+.4f}" for v in values)
                         + f" | {left:+.4f} |")
    write_text(out / "metrics.md", "\n".join(lines) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    summarize(parser.parse_args().out)
