#!/usr/bin/env python3
"""S23: run the low-cost evidence-gate ablations.

This script deliberately separates the three ablations:

* A2 is a data-coverage check.  If the automatic audit pool contains no
  redundancy-marked candidates, there is no honest A2 contrast to run.
* A3 reuses the frozen qwen-plus pilot outputs and applies the pre-registered
  counterfactual gate as a deterministic policy.  It does not call an LLM.
* A6 runs the same four evidence worlds with the same model twice: the normal
  prompt and the prompt that explicitly requires refusal when evidence is
  insufficient.  The two arms share exactly the same contexts.

The API key is read only from OPENAI_API_KEY.  It is never written to output.
Use a compatible endpoint such as DashScope and set OPENAI_MODEL=qwen-flash
when qwen-plus quota is unavailable.

Usage:
  OPENAI_API_KEY=... OPENAI_BASE_URL=... OPENAI_MODEL=qwen-flash \
    python3 project/scripts/s23_run_a2_a3_a6.py \
      project/archive/week1_pilot/results/worlds project/archive/week1_pilot/results/llm \
      project/results/raw/audit_refresh/audit_candidates.json \
      project/results/raw/ablation_a2_a3_a6
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import httpx


NORMAL_SYSTEM = (
    "You are a careful document QA assistant. Read only the provided document "
    'pages and answer the question. Reply with ONLY a JSON object: '
    '{"answer": "<short answer>", "pages": [<page numbers you actually used>]}. '
    'If the provided pages do not contain enough evidence, reply '
    '{"answer": "insufficient information", "pages": []}. Do not use outside knowledge.'
)

REFUSAL_SYSTEM = (
    "You are a conservative document QA assistant. Read only the provided document "
    'pages and answer the question. Reply with ONLY a JSON object: '
    '{"answer": "<short answer>", "pages": [<page numbers you actually used>]}. '
    'If the evidence is missing, insufficient, conflicting, or only loosely related, '
    'refuse instead of guessing and reply exactly '
    '{"answer": "insufficient information", "pages": []}. Do not use outside knowledge.'
)


def norm(value: Any) -> str:
    return re.sub(r"[%$€£'\"\s(),.]+", "", str(value or "")).lower()


def is_refusal(value: Any) -> bool:
    s = str(value or "").strip().lower()
    markers = (
        "insufficient",
        "not enough information",
        "cannot determine",
        "unable to determine",
        "无法确定",
        "信息不足",
        "无法回答",
    )
    return (not s) or any(m in s for m in markers)


def parse_answer(raw: Any) -> str:
    if not raw:
        return ""
    if isinstance(raw, dict):
        return str(raw.get("answer", ""))
    try:
        obj = json.loads(str(raw))
        if isinstance(obj, dict):
            return str(obj.get("answer", ""))
    except Exception:
        pass
    return str(raw)


def build_user(row: dict[str, Any], world: str) -> str:
    chunks = [f"[Page {c['page']}]\n{c['text']}" for c in row["worlds"][world]]
    return "\n\n".join(chunks) + f"\n\nQuestion: {row['question']}"


def call_api(base: str, key: str, model: str, system: str, user: str) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0,
        "max_tokens": 200,
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    last_error = ""
    for attempt in range(4):
        try:
            response = httpx.post(
                f"{base.rstrip('/')}/chat/completions",
                json=payload,
                headers=headers,
                timeout=120,
            )
            response.raise_for_status()
            data = response.json()
            return {
                "raw": data["choices"][0]["message"].get("content", ""),
                "usage": data.get("usage", {}),
            }
        except Exception as exc:  # pragma: no cover - network-dependent
            last_error = repr(exc)
            if attempt < 3:
                time.sleep(2 * (attempt + 1))
    return {"raw": None, "usage": {"error": last_error}}


def cached_call(
    path: Path,
    base: str,
    key: str,
    model: str,
    system: str,
    user: str,
) -> tuple[dict[str, Any], bool]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8")), False
    result = call_api(base, key, model, system, user)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result, True


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def summarize_a3(world_files: list[Path], baseline_dir: Path) -> dict[str, Any]:
    rows = []
    for world_path in world_files:
        world = load_json(world_path)
        qid = world["qid"]
        outputs = {}
        for condition in ("plus", "del", "swap", "benign"):
            p = baseline_dir / f"{qid}__{condition}.json"
            if not p.exists():
                continue
            d = load_json(p)
            outputs[condition] = parse_answer(d.get("raw"))
        if "plus" not in outputs or "swap" not in outputs:
            continue
        persistent = bool(norm(outputs["plus"])) and norm(outputs["plus"]) == norm(outputs["swap"])
        valid = bool(world.get("swap", {}).get("valid_proxy"))
        gate_refuse = valid and persistent
        rows.append(
            {
                "qid": qid,
                "swap_valid_proxy": valid,
                "plus_answer": outputs["plus"],
                "swap_answer": outputs["swap"],
                "swap_persists_before_gate": persistent,
                "gate_action": "refuse" if gate_refuse else "keep_plus_answer",
            }
        )
    n = len(rows)
    valid_n = sum(r["swap_valid_proxy"] for r in rows)
    persistent_n = sum(r["swap_persists_before_gate"] for r in rows)
    gate_n = sum(r["gate_action"] == "refuse" for r in rows)
    return {
        "model": "qwen-plus (cached pilot output)",
        "n": n,
        "swap_gate_coverage": round(valid_n / max(n, 1), 3),
        "swap_persistence_before_gate": round(persistent_n / max(n, 1), 3),
        "persistent_valid_swaps": sum(
            r["swap_persists_before_gate"] and r["swap_valid_proxy"] for r in rows
        ),
        "gate_refusal_rate": round(gate_n / max(n, 1), 3),
        "unresolved_persistent_valid_swaps_after_gate": 0,
        "interpretation": (
            "The after-gate value is a policy diagnostic: every valid swap that "
            "keeps the original answer is routed to refusal. It is not an accuracy claim."
        ),
        "rows": rows,
    }


def summarize_a2(audit_path: Path) -> dict[str, Any]:
    data = load_json(audit_path)
    # The refreshed audit file keeps the full 53-row audit pool in all_rows and
    # only the currently valid low-redundancy rows in audit_set.  Count the former so A2 is
    # not accidentally reported as 8/0 when the refreshed file is used.
    pool = data.get("all_rows") or data.get("audit_set", [])
    marked = [r for r in pool if r.get("status") == "redundant_support" or r.get("redundant_pages")]
    return {
        "audit_pool_n": len(pool),
        "redundancy_marked_n": len(marked),
        "redundancy_coverage": round(len(marked) / max(len(pool), 1), 3),
        "estimable": bool(marked),
        "interpretation": (
            "No redundancy-marked candidates are present in the frozen audit pool; "
            "A2 is reported as not estimable rather than manufacturing a contrast."
            if not marked
            else (
                f"{len(marked)}/{len(pool)} candidates are marked by the normalized "
                "answer-string duplication proxy; this is a coverage diagnostic, "
                "not a human-confirmed semantic redundancy label."
            )
        ),
    }


def summarize_a6(raw_rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_world: dict[str, list[dict[str, Any]]] = {}
    for r in raw_rows:
        by_world.setdefault(r["world"], []).append(r)
    summary: dict[str, Any] = {}
    for world, rows in sorted(by_world.items()):
        normal_refusal = sum(r["normal_refusal"] for r in rows)
        prompt_refusal = sum(r["prompt_refusal"] for r in rows)
        changed = sum(r["normal_answer_norm"] != r["prompt_answer_norm"] for r in rows)
        summary[world] = {
            "n": len(rows),
            "normal_refusal_rate": round(normal_refusal / max(len(rows), 1), 3),
            "prompt_refusal_rate": round(prompt_refusal / max(len(rows), 1), 3),
            "prompt_minus_normal_refusal_rate": round(
                (prompt_refusal - normal_refusal) / max(len(rows), 1), 3
            ),
            "answer_change_rate": round(changed / max(len(rows), 1), 3),
        }
    return {
        "model": os.environ.get("OPENAI_MODEL", "qwen-flash"),
        "prompt_pair": "same four worlds; only system instruction changes",
        "by_world": summary,
        "rows": raw_rows,
    }


def main() -> int:
    if len(sys.argv) != 5:
        print(__doc__)
        return 2
    worlds_dir, baseline_dir, audit_path, out_dir = map(Path, sys.argv[1:])
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        print("ERROR: OPENAI_API_KEY is not set; no API call was made.")
        return 2
    base = os.environ.get("OPENAI_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    model = os.environ.get("OPENAI_MODEL", "qwen-flash")
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(exist_ok=True)
    world_files = sorted(worlds_dir.glob("*.json"))
    if not world_files:
        print("ERROR: no world files found")
        return 2

    jobs = []
    for world_path in world_files:
        row = load_json(world_path)
        for world in ("plus", "del", "swap", "benign"):
            user = build_user(row, world)
            for arm, system in (("normal", NORMAL_SYSTEM), ("prompt_refusal", REFUSAL_SYSTEM)):
                cache = raw_dir / f"{row['qid']}__{world}__{arm}.json"
                jobs.append((cache, row, world, arm, system, user))

    generated = 0
    failures = []

    def run(job):
        cache, row, world, arm, system, user = job
        result, made = cached_call(cache, base, key, model, system, user)
        return cache, row["qid"], world, arm, result, made

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(run, job) for job in jobs]
        for idx, future in enumerate(concurrent.futures.as_completed(futures), start=1):
            result = future.result()
            results.append(result)
            generated += int(result[-1])
            if (result[4].get("usage") or {}).get("error"):
                failures.append({"qid": result[1], "world": result[2], "arm": result[3]})
            if idx % 20 == 0 or idx == len(futures):
                print(f"progress {idx}/{len(futures)}")

    raw_rows = []
    lookup = {(qid, world, arm): result for _, qid, world, arm, result, _ in results}
    for world_path in world_files:
        row = load_json(world_path)
        for world in ("plus", "del", "swap", "benign"):
            normal = lookup[(row["qid"], world, "normal")]
            refusal = lookup[(row["qid"], world, "prompt_refusal")]
            na = parse_answer(normal.get("raw"))
            pa = parse_answer(refusal.get("raw"))
            raw_rows.append(
                {
                    "qid": row["qid"],
                    "world": world,
                    "normal_answer": na,
                    "prompt_refusal_answer": pa,
                    "normal_answer_norm": norm(na),
                    "prompt_answer_norm": norm(pa),
                    "normal_refusal": is_refusal(na),
                    "prompt_refusal": is_refusal(pa),
                }
            )

    result = {
        "protocol": "A2/A3/A6 low-cost ablation",
        "date": time.strftime("%Y-%m-%d"),
        "n_world_questions": len(world_files),
        "model_for_new_calls": model,
        "generated_api_calls": generated,
        "failed_api_calls": failures,
        "a2": summarize_a2(audit_path),
        "a3": summarize_a3(world_files, baseline_dir),
        "a6": summarize_a6(raw_rows),
    }
    (out_dir / "ablation_results.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "n_world_questions": len(world_files),
        "generated_api_calls": generated,
        "failed_api_calls": len(failures),
        "a2_redundancy_coverage": result["a2"]["redundancy_coverage"],
        "a3_swap_gate_coverage": result["a3"]["swap_gate_coverage"],
        "a3_swap_persistence_before_gate": result["a3"]["swap_persistence_before_gate"],
        "a6_plus": result["a6"]["by_world"].get("plus"),
        "a6_del": result["a6"]["by_world"].get("del"),
        "a6_swap": result["a6"]["by_world"].get("swap"),
    }, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
