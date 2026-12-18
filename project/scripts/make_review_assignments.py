#!/usr/bin/env python3
"""Create an optional fair two-person review assignment.

The refreshed automatic audit may contain fewer than 20 valid candidates.
This script assigns all currently valid candidates (at most 20), keeps a
small overlap for agreement analysis, and never fabricates a 20-item audit.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "project/results/raw/audit_refresh/audit_candidates.json"
OUTPUT_DIR = ROOT / "project/results/raw"
FULL_OUTPUT = OUTPUT_DIR / "review_assignments.csv"
PAN_OUTPUT = OUTPUT_DIR / "review_task_pan.csv"
ZHANG_OUTPUT = OUTPUT_DIR / "review_task_zhang.csv"


def clean(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return "|".join(clean(item) for item in value)
    return " ".join(str(value).replace("\r", " ").replace("\n", " ").split())


def load_candidates() -> list[dict[str, Any]]:
    payload = json.loads(INPUT.read_text(encoding="utf-8"))
    candidates = [item for item in payload["audit_set"] if item.get("status") == "candidate_valid"]
    return candidates[:20]


def assignment_for(index: int, total: int) -> tuple[str, str, str]:
    overlap = min(2, total)
    split_end = overlap + (total - overlap + 1) // 2
    if index < overlap:
        return "共同复核", "潘雨萱;张轩晨", "张轩晨"
    if index < split_end:
        return "潘雨萱独立主审", "潘雨萱", ""
    return "张轩晨独立主审", "张轩晨", ""


def row_for(index: int, item: dict[str, Any], total: int) -> dict[str, str]:
    mode, reviewers, secondary = assignment_for(index, total)
    primary = "共同" if index < min(2, total) else ("潘雨萱" if "潘雨萱" in reviewers else "张轩晨")
    return {
        "assignment_id": f"cf20_{index + 1:03d}",
        "pilot_qid": clean(item.get("pilot_qid")),
        "doc_id": clean(item.get("doc_id")),
        "doc_type": clean(item.get("doc_type")),
        "question": clean(item.get("question")),
        "gold_answer": clean(item.get("answer")),
        "gold_pages": clean(item.get("evidence_pages")),
        "swap_page": clean(item.get("swap_page")),
        "swap_rule": clean(item.get("swap_rule")),
        "swap_replacement": clean(item.get("swap_replacement")),
        "benign_pages": clean(item.get("benign_pages")),
        "primary_reviewer": primary,
        "reviewers": reviewers,
        "secondary_reviewer": secondary,
        "review_mode": mode,
        "pdf_path": f"project/data/documents/{clean(item.get('doc_id'))}",
        "page_text_path": f"project/data/pages/{clean(item.get('doc_id'))}.json",
    }


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    fieldnames = list(rows[0])
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    candidates = load_candidates()
    rows = [row_for(index, item, len(candidates)) for index, item in enumerate(candidates)]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    write_csv(FULL_OUTPUT, rows)
    write_csv(PAN_OUTPUT, [row for row in rows if "潘雨萱" in row["reviewers"]])
    write_csv(ZHANG_OUTPUT, [row for row in rows if "张轩晨" in row["reviewers"]])
    print(f"wrote {FULL_OUTPUT}: {len(rows)} unique candidates")
    print(f"wrote {PAN_OUTPUT}: {sum('潘雨萱' in row['reviewers'] for row in rows)} review actions")
    print(f"wrote {ZHANG_OUTPUT}: {sum('张轩晨' in row['reviewers'] for row in rows)} review actions")
    overlap = sum(row["review_mode"] == "共同复核" for row in rows)
    pan_only = sum(row["review_mode"] == "潘雨萱独立主审" for row in rows)
    zhang_only = sum(row["review_mode"] == "张轩晨独立主审" for row in rows)
    print(f"overlap: {overlap}; pan-only: {pan_only}; zhang-only: {zhang_only}")


if __name__ == "__main__":
    main()
