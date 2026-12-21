#!/usr/bin/env python3
"""Recompute lexical replacement validity from the observed inputs and original gold.

Usage: python -I scripts/s51_replacement_validity_gate.py AUDIT.json OUTPUT.json
"""
import sys
from pathlib import Path
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))
from answer_visibility import matches
from workshop_common import check_ids, index, load, save, write_text

WORLDS = Path(__file__).resolve().parents[1] / "archive/week1_pilot/results/worlds"


def page_map(world, condition):
    pages = {}
    for row in world["worlds"][condition]:
        p = int(row["page"])
        if p in pages or not isinstance(row.get("text"), str):
            raise ValueError(f"Malformed {condition} page {p}")
        pages[p] = row["text"]
    if not pages or not any(text.strip() for text in pages.values()):
        raise ValueError(f"Missing text in {condition}")
    return pages


def signature(pages):
    # Preserve order, page IDs, decimal points and punctuation in reader inputs.
    return [(p, " ".join(unicodedata.normalize("NFKC", text).split())) for p, text in pages.items()]


def evaluate(world):
    plus, swap = page_map(world, "plus"), page_map(world, "swap")
    gold, fmt = world["answer"], world.get("answer_format", "Str")
    before = matches(plus.values(), gold, fmt)
    after = matches(swap.values(), gold, fmt)
    changed = signature(plus) != signature(swap)
    was_visible = bool(before) and all(before)
    absent = bool(after) and not any(after)
    passed = changed and was_visible and absent
    reason = ("no_change" if not changed else "unscorable_gold" if not before
              else "gold_not_visible_before" if not was_visible else "residual_gold" if not absent
              else "lexical_removal")
    return {"qid": world["qid"], "v1_proxy_valid": bool(world["swap"]["valid_proxy"]),
            "gate1_changed": changed, "gold_visible_before": was_visible,
            "gold_absent_after": absent, "gate2_removed": was_visible and absent,
            "v3_pass": passed, "reason": reason}


def main(audit_path, out_path, worlds_dir=WORLDS):
    prior = index(load(audit_path)["rows"])
    worlds = index(load(p) for p in sorted(Path(worlds_dir).glob("*.json")))
    check_ids(worlds, prior, "pilot worlds")
    rows = [evaluate(w) for w in worlds.values()]
    for r in rows:
        if r["v1_proxy_valid"] != prior[r["qid"]]["swap_valid_proxy"]:
            raise ValueError("Proxy flag differs from the pilot input")
    funnel = {
        "pilot_questions": len(rows),
        "v1_proxy_valid": sum(r["v1_proxy_valid"] for r in rows),
        "v1_proxy_no_change": sum(r["v1_proxy_valid"] and not r["gate1_changed"] for r in rows),
        "gate1_changed": sum(r["gate1_changed"] for r in rows),
        "changed_visible_before": sum(r["gate1_changed"] and r["gold_visible_before"] for r in rows),
        "v3_pass": sum(r["v3_pass"] for r in rows),
    }
    protocol = {
        "version": 3, "reference": "world.answer", "source": "cached input contexts",
        "gate1": "Ordered page IDs or NFKC whitespace-normalized page texts change",
        "gate2": "All original gold components visible before and none visible after",
        "interpretation": "Automatic surface-form screen only. No semantic or human validity labels.",
    }
    path = Path(out_path).with_suffix(".json")
    save(path, {"protocol": protocol, "funnel": funnel, "rows": rows})
    lines = ["# A3 替换输入复核（v3）", "",
             "直接对比原始输入与替换输入。第一关核对页面顺序和文本变化。第二关要求原金标答案在替换前完整可见，"
             "替换后各页均无残留。判定不使用模型生成的答案。", "",
             "| 检查 | 题数 |", "|---|---:|",
             f"| 已保存的干预样本 | {len(rows)} |",
             f"| 旧代理标为有效 | {funnel['v1_proxy_valid']} |",
             f"| 其中输入未变 | {funnel['v1_proxy_no_change']} |",
             f"| 所有样本中输入确有变化 | {funnel['gate1_changed']} |",
             f"| 其中原金标可见 | {funnel['changed_visible_before']} |",
             f"| 其中替换后无残留 | {funnel['v3_pass']} |", "",
             "这是自动字面筛查。通过只说明可见字符串被移除，还需人工判断替换后的语义、答案及其他证据。", "",
             "| 输入确有变化的样本 | 筛查结果 |", "|---|---|"]
    labels = {"lexical_removal": "字面移除", "gold_not_visible_before": "原金标未检出",
              "unscorable_gold": "金标不可解析", "residual_gold": "仍有原金标"}
    lines.extend(f"| {r['qid']} | {labels[r['reason']]} |" for r in rows if r["gate1_changed"])
    write_text(path.with_suffix(".md"), "\n".join(lines) + "\n")
    print(funnel)


if __name__ == "__main__":
    main(*sys.argv[1:3])
