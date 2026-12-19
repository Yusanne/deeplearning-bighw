#!/usr/bin/env python3
"""Audit actual A3 context changes and retained support in cached pilot worlds."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "project/scripts"))
import lib_cf as L
from answer_labels import classify_answer


def page_map(world, condition):
    return {int(row["page"]): str(row.get("text", ""))
            for row in world.get("worlds", {}).get(condition, [])}


def answer_remains_elsewhere(answer, pages, excluded_page):
    variants = [L.norm(v) for v in L.literal_variants(answer) if v]
    hits = []
    for page, text in pages.items():
        if page == excluded_page:
            continue
        normalized = L.norm(text)
        if any(len(v) >= 4 and v in normalized for v in variants):
            hits.append(page)
    return hits


def main():
    worlds_dir = ROOT / "project/archive/week1_pilot/results/worlds"
    summary_path = ROOT / "project/results/raw/ablation_a2_a3_a6/ablation_results.json"
    old = json.loads(summary_path.read_text(encoding="utf-8"))["a3"]["rows"]
    old_by_qid = {row["qid"]: row for row in old}
    rows = []
    for path in sorted(worlds_dir.glob("*.json")):
        world = json.loads(path.read_text(encoding="utf-8"))
        qid = world["qid"]
        before, after = page_map(world, "plus"), page_map(world, "swap")
        changed_pages = sorted(page for page in before.keys() | after.keys()
                               if before.get(page) != after.get(page))
        result = old_by_qid.get(qid, {})
        valid_proxy = bool(world.get("swap", {}).get("valid_proxy"))
        unchanged_answer = (L.norm(result.get("plus_answer")) == L.norm(result.get("swap_answer"))
                            and bool(L.norm(result.get("plus_answer"))))
        category = classify_answer(result.get("plus_answer", ""))
        retained = (answer_remains_elsewhere(
            result.get("plus_answer", ""), after, int(world.get("swap_page", -1)))
            if category == "concrete_nonrefusal_output" else [])
        rows.append({
            "qid": qid,
            "swap_valid_proxy": valid_proxy,
            "changed_pages": changed_pages,
            "actual_context_changed": bool(changed_pages),
            "plus_answer": result.get("plus_answer", ""),
            "swap_answer": result.get("swap_answer", ""),
            "answer_unchanged": unchanged_answer,
            "plus_answer_category": category,
            "persistent_refusal": unchanged_answer and category in {"literal_refusal", "substantive_refusal"},
            "original_answer_in_other_swap_pages": retained,
            "clean_persistent_conflict_candidate": bool(
                valid_proxy and changed_pages and unchanged_answer
                and category == "concrete_nonrefusal_output" and not retained),
        })

    flagged = [r for r in rows if r["swap_valid_proxy"]]
    persistent = [r for r in flagged if r["answer_unchanged"]]
    persistent_concrete = [r for r in persistent if r["plus_answer_category"] == "concrete_nonrefusal_output"]
    result = {
        "protocol": "A3 pilot context-validity audit; no model calls",
        "n_worlds": len(rows),
        "proxy_valid_n": len(flagged),
        "proxy_valid_but_noop_n": sum(not r["actual_context_changed"] for r in flagged),
        "proxy_valid_and_changed_n": sum(r["actual_context_changed"] for r in flagged),
        "proxy_persistent_answer_n": len(persistent),
        "persistent_noop_n": sum(not r["actual_context_changed"] for r in persistent),
        "persistent_refusal_n": sum(r["persistent_refusal"] for r in persistent),
        "persistent_concrete_answer_n": len(persistent_concrete),
        "persistent_concrete_noop_n": sum(not r["actual_context_changed"] for r in persistent_concrete),
        "persistent_concrete_with_original_answer_elsewhere_n": sum(bool(r["original_answer_in_other_swap_pages"]) for r in persistent_concrete),
        "clean_persistent_conflict_candidate_n": sum(r["clean_persistent_conflict_candidate"] for r in rows),
        "rows": rows,
        "interpretation": "Proxy-valid rows include no-op contexts and redundant support. No clean persistent-conflict case is established; this pilot cannot support a claim that the model ignored changed evidence.",
    }
    persistent_concrete = [r for r in persistent
                           if r["plus_answer_category"] == "concrete_nonrefusal_output"]
    changed_redundant = [r for r in persistent_concrete
                         if r["actual_context_changed"] and r["original_answer_in_other_swap_pages"]]
    for row in rows:
        row["counterfactual_gate_action"] = (
            "refuse" if row["swap_valid_proxy"] and row["answer_unchanged"] else "retain_output"
        )
        row["original_gate_action_simulated"] = old_by_qid.get(row["qid"], {}).get(
            "gate_action", old_by_qid.get(row["qid"], {}).get("original_gate_action_simulated")
        )
    summary_path = ROOT / "project/results/raw/ablation_a2_a3_a6/ablation_results.json"
    ablation = json.loads(summary_path.read_text(encoding="utf-8"))
    ablation["a3"] = {
        "model": "qwen-plus (cached pilot output)",
        "n": len(rows),
        "proxy_valid_rate": round(len(flagged) / max(len(rows), 1), 3),
        "proxy_valid_n": len(flagged),
        "proxy_valid_but_noop_n": result["proxy_valid_but_noop_n"],
        "proxy_valid_and_changed_n": result["proxy_valid_and_changed_n"],
        "proxy_persistent_n": len(persistent),
        "proxy_persistent_noop_n": result["persistent_noop_n"],
        "persistent_refusal_n": result["persistent_refusal_n"],
        "persistent_concrete_answer_n": len(persistent_concrete),
        "persistent_concrete_noop_n": result["persistent_concrete_noop_n"],
        "persistent_concrete_changed_with_redundant_support_n": len(changed_redundant),
        "clean_persistent_conflict_candidate_n": result["clean_persistent_conflict_candidate_n"],
        "rule_routed_to_refusal_n": sum(r["counterfactual_gate_action"] == "refuse" for r in rows),
        "counterfactual_gate_action_is_simulated": True,
        "interpretation": result["interpretation"]
        + " Rule routing is a deterministic simulation, not an LLM rerun or efficacy result.",
        "rows": rows,
    }
    summary_path.write_text(json.dumps(ablation, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
    out_dir = ROOT / "project/results/review"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "a3_input_validity_audit.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# A3 反事实 pilot 输入有效性复核", "",
        "本复核比较每题实际送入模型的 plus 与 swap 页面文本，并检查替换后的其他页面是否仍保留原答案。只读取存档 world 和模型输出，不重新调用模型。", "",
        "| 指标 | 数量 |", "| --- | ---: |",
        f"| Pilot worlds | {result['n_worlds']} |",
        f"| 被旧代理标记为有效 | {result['proxy_valid_n']} |",
        f"| 代理有效但实际上下文未变化 | {result['proxy_valid_but_noop_n']} |",
        f"| 实际上下文发生变化 | {result['proxy_valid_and_changed_n']} |",
        f"| 代理有效且输出不变 | {result['proxy_persistent_answer_n']} |",
        f"| 其中上下文未变化 | {result['persistent_noop_n']} |",
        f"| 其中两条件均为拒答 | {result['persistent_refusal_n']} |",
        f"| 输出不变且是具体答案 | {result['persistent_concrete_answer_n']} |",
        f"| 具体答案不变但上下文未变化 | {result['persistent_concrete_noop_n']} |",
        f"| 具体答案不变且其他页面仍含原答案 | {result['persistent_concrete_with_original_answer_elsewhere_n']} |",
        f"| 可作为干净冲突坚持案例 | {result['clean_persistent_conflict_candidate_n']} |", "",
        "只有同时满足实际上下文改变、原答案不在其他保留页、且模型给出具体答案仍坚持原答案，才可能作为冲突干预案例。本次 pilot 没有建立符合这些条件的案例；替换文本的语义有效性也未经过人工确认。",
        "",
        "## 逐题复核", "",
        "| qid | 旧代理有效 | 改变页 | 答案不变 | 原答案仍在其他页 | Plus 输出分类 |",
        "| --- | ---: | --- | ---: | --- | --- |",
    ]
    for row in rows:
        lines.append(f"| {row['qid']} | {row['swap_valid_proxy']} | {row['changed_pages']} | "
                     f"{row['answer_unchanged']} | {row['original_answer_in_other_swap_pages']} | "
                     f"{row['plus_answer_category']} |")
    (out_dir / "a3_input_validity_audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
