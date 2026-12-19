#!/usr/bin/env python3
"""S51: two-gate replacement-validity criterion for the A3 counterfactual pilot.

Proposed rule (v2) replacing the v1 proxy flag:
  Gate 1 (input change):   plus-context and swap-context differ (normalized).
  Gate 2 (answer removal): gold answer string is NOT visible anywhere in the
                           swap world context (normalized containment, variants
                           >= 4 chars, numeric fallback).
  v2-valid := Gate1 AND Gate2.

Compared against the v1 proxy flag on the same 19-question pilot, with the
manual input-validity audit (s45 output) as reference.  Numbers are expected
to match results/review/a3_input_validity_audit.json.

Usage:
  python -I s51_replacement_validity_gate.py results/review/a3_input_validity_audit.json \
      results/raw/ablation_a2_a3_a6/s51_replacement_gate.md
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "project/scripts"))
import lib_cf as L


def page_map(world, condition):
    return {int(row["page"]): str(row.get("text", ""))
            for row in world.get("worlds", {}).get(condition, [])}


def answer_visible(answer, pages):
    variants = [v for v in (L.norm(x) for x in L.literal_variants(answer)) if len(v) >= 4]
    if not variants:
        return False
    norm_pages = {p: L.norm(t) for p, t in pages.items()}
    for v in variants:
        if any(v in t for t in norm_pages.values()):
            return True
    return False


def main(audit_path, out_path):
    audit = json.loads(Path(audit_path).read_text(encoding="utf-8"))
    rows = audit.get("rows", [])
    worlds_dir = ROOT / "project/archive/week1_pilot/results/worlds"
    world_by_qid = {}
    for path in sorted(worlds_dir.glob("*.json")):
        w = json.loads(path.read_text(encoding="utf-8"))
        world_by_qid[w["qid"]] = w

    detail, v1_valid, v2_valid, both = [], 0, 0, 0
    for row in rows:
        qid = row["qid"]
        w = world_by_qid.get(qid)
        swap_pages = page_map(w, "swap") if w else {}
        gate1 = bool(row.get("actual_context_changed"))
        gate2 = not answer_visible(row.get("swap_answer", ""), swap_pages)
        v1 = bool(row.get("swap_valid_proxy"))
        v2 = gate1 and gate2
        v1_valid += int(v1)
        v2_valid += int(v2)
        both += int(v1 and v2)
        detail.append({"qid": qid, "v1_proxy_valid": v1, "gate1_changed": gate1,
                       "gate2_answer_invisible": gate2, "v2_valid": v2,
                       "answer_unchanged": bool(row.get("answer_unchanged"))})

    out = {
        "protocol": {
            "gate1": "plus 与 swap 上下文规范化后不同（实际输入变化）",
            "gate2": "金标答案串在 swap 世界的全部上下文中不可见（规范化包含，变体长度>=4）",
            "v2_valid": "gate1 AND gate2",
        },
        "funnel": {
            "pilot_questions": len(rows),
            "v1_proxy_valid": v1_valid,
            "v1_false_positive_vs_manual": v1_valid - sum(1 for d in detail if d["gate1_changed"] and d["v1_proxy_valid"]),
            "gate1_changed": sum(1 for d in detail if d["gate1_changed"]),
            "gate2_removed_after_gate1": sum(1 for d in detail if d["gate1_changed"] and not d["gate2_answer_invisible"]),
            "v2_valid": v2_valid,
        },
        "ablation_v1_vs_v2": {
            "v1_marked_valid": v1_valid,
            "v2_marked_valid": v2_valid,
            "v1_and_v2_agree_valid": both,
            "v1_marked_but_v2_rejected": v1_valid - both,
            "manual_audit_changed": sum(1 for d in detail if d["gate1_changed"]),
        },
        "rows": detail,
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    md = ["# 替换有效性双门判据（v2）与 v1 代理标记对比", "",
          "| 阶段 | 数量 |", "| --- | ---: |",
          f"| Pilot 题数 | {len(rows)} |",
          f"| v1 代理标记有效 | {v1_valid} |",
          f"| 门1（输入实际变化）通过 | {sum(1 for d in detail if d['gate1_changed'])} |",
          f"| 门2（答案串不可见）通过 | {sum(1 for d in detail if d['gate1_changed'] and d['gate2_answer_invisible'])} |",
          f"| **v2 判据有效** | **{v2_valid}** |", "",
          f"v1 标记有效但被 v2 拒绝：{v1_valid - both} 例（no-op 或原答案仍可见）。"]
    Path(out_path.replace(".json", ".md")).write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(out["funnel"], ensure_ascii=False, indent=1))
    for d in detail:
        print(d["qid"], "v1=", int(d["v1_proxy_valid"]), "g1=", int(d["gate1_changed"]),
              "g2=", int(d["gate2_answer_invisible"]), "v2=", int(d["v2_valid"]))


if __name__ == "__main__":
    main(*sys.argv[1:3])
