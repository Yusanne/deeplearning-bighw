#!/usr/bin/env python3
"""Audit first-answerable-reference evidence and add a secondary union-of-annotations target."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s21_build_qasper_test_eval as qasper
from workshop_common import QASPER, RESULTS, WORK, check_ids, index, load, save, sha256

OFFICIAL = Path("data/qasper_official/raw_test/qasper-test-v0.3.json")
PUBLISHED = RESULTS / "data/qasper_evidence.json"
EXTRA = WORK / "later_reference.json"


def reference_maps(paras, answers):
    """Follow the archived S21 mapper separately for each non-refusal annotation."""
    maps, incomplete = [], []
    for ann in answers:
        matches = [qasper.evidence_indices(paras, [ev]) for ev in ann["evidence"]]
        maps.append(set(i for result in matches for i in result))
        incomplete.append(not matches or not all(matches))
    return maps, incomplete


def main():
    if sha256(OFFICIAL) != load("configs/answer_metrics_v1.json")["qasper_test_sha256"]:
        raise ValueError("Wrong test data")
    selected = index(load(QASPER)["test"], "question_id")
    rows, extra, counts = [], [], Counter()
    for paper_id, paper in sorted(load(OFFICIAL).items()):
        doc = f"qasper_{paper_id}"
        paras = qasper.flatten(paper)
        if load(Path("data/qasper_pages") / (doc + ".json")) != {str(i): p for i, p in enumerate(paras)}:
            raise ValueError(f"Document parsing mismatch in {doc}")
        for qa in paper["qas"]:
            key = qa["question_id"]
            answers = [a["answer"] for a in qa["answers"] if not a["answer"]["unanswerable"]]
            maps, missing = reference_maps(paras, answers)
            union = sorted(set().union(*maps))
            first = sorted(maps[0]) if maps else []
            counts["official"] += 1
            if key in selected:
                if selected[key]["doc_id"] != doc or first != selected[key]["evidence_pages"]:
                    raise ValueError(f"First reference mismatch: {key}")
                status = "retained"
                counts["first_partially_mapped"] += int(missing[0])
                counts["union_differs"] += int(first != union)
            elif first:
                raise ValueError(f"Unexpected exclusion of a mapped first reference: {key}")
            elif union:
                status = "later_only"
                extra.append({"question_id": key, "doc_id": doc, "question": qasper.clean(qa["question"]),
                              "evidence_pages": union})
            else:
                status = "unmapped" if answers else "all_unanswerable"
            counts[status] += 1
            rows.append({"qid": key, "doc": doc, "status": status, "first": first,
                         "first_complete": bool(maps and not missing[0]), "union": union,
                         "annotations": len(qa["answers"]), "answerable_annotations": len(answers)})
    index(rows)
    check_ids((r["qid"] for r in rows if r["status"] == "retained"), selected)
    extra.sort(key=lambda r: (r["doc_id"], r["question_id"]))
    save(EXTRA, {"test": extra, "strict_evidence": True}, compact=True)
    counts["union_eligible"] = counts["retained"] + counts["later_only"]
    save(PUBLISHED, {"counts": dict(counts), "official_sha256": sha256(OFFICIAL),
          "primary_sha256": sha256(QASPER), "later_only_sha256": sha256(EXTRA), "rows": rows}, compact=True)
    print(dict(counts))


if __name__ == "__main__":
    main()
