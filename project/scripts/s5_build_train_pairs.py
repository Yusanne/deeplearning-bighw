#!/usr/bin/env python3
"""Build official strict1 page pairs for a new experiment (never the 660-row archive).

Each physical question/page occurs once. S16 expands the requested answer slots.
Reject incomplete, ambiguous or unindexable annotations rather than deriving
training labels from a reference answer. The legacy input is separately audited.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L

ALLOWED = {"Pure-text (Plain-text)", "Table"}
MAX_CHARS = 3500
HARD_NEG_K = 8


def strict_pages(field, corpus):
    values = L.parse_maybe_list(field)
    if not values or any(not str(x).isdigit() or int(x) < 1 for x in values):
        return []
    gold = sorted({int(x) - 1 for x in values})
    return gold if set(gold) <= set(corpus) else []


def exclusions(splits, audit, pilot):
    def documents(path, field):
        with Path(path).open(encoding="utf-8") as f:
            return {row["doc_id"] for row in json.load(f)[field]}

    return {
        "main": documents(Path(splits) / "eval_main80.json", "questions"),
        "unanswerable": documents(Path(splits) / "eval_unans40.json", "questions"),
        "selected_audit": documents(audit, "audit_set"),
        "pilot": documents(pilot, "questions"),
    }


def main(samples_path, splits_dir, audit_path, pages_dir, outdir, pilot_path=None):
    samples_path, outdir = Path(samples_path), Path(outdir)
    if outdir.resolve() == Path(__file__).resolve().parents[1] / "results/raw":
        raise ValueError("Choose a new output directory to preserve the historical training stream")
    excluded = exclusions(splits_dir, audit_path, pilot_path or samples_path.with_name("selected20.json"))
    blocked = set.union(*excluded.values())
    data = json.loads(samples_path.read_text(encoding="utf-8"))
    items = data["samples"] if isinstance(data, dict) else data
    pairs, manifest, skipped = [], [], Counter()
    seen = set()
    for idx, item in enumerate(items):
        doc = item["doc_id"]
        if doc in blocked:
            skipped["held_out_document"] += 1
            continue
        srcs = L.parse_maybe_list(item.get("evidence_sources", []))
        if not srcs or not set(srcs) <= ALLOWED:
            skipped["modality"] += 1
            continue
        fmt = str(item.get("answer_format", "")).strip().lower()
        ans = str(item.get("answer") or "").strip()
        if fmt in ("none", "null", "") or not ans:
            skipped["unanswerable"] += 1
            continue
        pages = L.load_pages(pages_dir, doc)
        if pages is None:
            raise FileNotFoundError(f"Missing page extraction for {doc}")
        corpus = L.corpus_pages(pages)
        gold = strict_pages(item.get("evidence_pages", []), corpus)
        if not gold:
            skipped["no_complete_indexed_strict1_gold"] += 1
            continue
        question = item["question"].strip()
        if (doc, question) in seen:
            raise ValueError(f"Duplicate page training question in {doc}: {question}")
        seen.add((doc, question))
        _, _, rrf = L.retrieve(pages, question)
        negs = [p for p in rrf if p not in gold][:HARD_NEG_K]
        if not negs:
            skipped["no_negatives"] += 1
            continue
        base = {"qid": f"mm_train_{idx:06d}", "doc_id": doc, "question": question,
                "source_dataset": "mmlongbench_doc", "source_unit": "page",
                "label_source": "official_strict1", "gold_answer": ans,
                "gold_pages": gold, "neg_pages": negs}
        for page in gold + negs:
            pairs.append({**base, "page": page, "label": int(page in gold),
                          "page_text": pages[page][:MAX_CHARS]})
        context = list(dict.fromkeys(gold + rrf[:5]))
        manifest.append({**base, "context_pages": context,
                         "context_text": "\n\n".join(f"[Page {p}]\n{pages[p][:MAX_CHARS]}"
                                                   for p in context)})
    outdir.mkdir(parents=True, exist_ok=True)
    for name, rows in (("train_pairs", pairs), ("gen_manifest", manifest)):
        with (outdir / f"{name}.jsonl").open("w", encoding="utf-8") as f:
            for row in rows:
                print(json.dumps(row, ensure_ascii=False), file=f)
    docs = {x["doc_id"] for x in manifest}
    pos = sum(r["label"] for r in pairs)
    stats = {"label_source": "official_strict1", "questions": len(manifest),
             "documents": len(docs), "pairs": len(pairs), "pos": pos,
             "neg": len(pairs) - pos, "blocked_docs": len(blocked),
             "document_overlap": {k: len(docs & v) for k, v in excluded.items()},
             "skipped": dict(skipped)}
    (outdir / "train_pairs_stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, indent=2))
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("samples_path", "splits_dir", "audit_path", "pages_dir", "outdir"):
        parser.add_argument(key)
    parser.add_argument("--pilot-path")
    main(**vars(parser.parse_args()))
