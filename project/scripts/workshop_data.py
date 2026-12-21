#!/usr/bin/env python3
"""Prepare and audit the frozen splits and leakage-controlled training streams.

Use --fetch for public downloads. Outputs are isolated from all historical inputs.
Run from project/. Use --verified-pages for a hash-checked text-only replay.
"""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L
from s5_build_train_pairs import exclusions
from workshop_common import (CFG, RESULTS, WORK, content_id, load, save, sha256, stream)

W1 = Path("archive/week1_pilot/data")
QA = Path("data/qasper_official")
SPLITS = Path("data_splits")
META = Path("configs/data_v1.json")
PAGE_COMPAT = Path("configs/page_compatibility_v1.json")
REPORT = RESULTS / "data"
LEGACY_SHA = "dd82af81a94b37d853ce1a934939887bf84934f6ddb94297a7f5b981993a6df4"


def run(script, *args):
    env = dict(os.environ, GOLD_BASE_MODE="strict1", PYTHONHASHSEED="0",
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    subprocess.run([sys.executable, "-I", "scripts/" + script + ".py", *map(str, args)],
                   check=True, env=env)


def require_digest(path, digest):
    if sha256(path) != digest:
        raise ValueError(f"Input differs from the frozen file: {path}")


def restore_known_spacing(path, expected, variant, backup):
    """Preserve the alternate extraction. Only publish the exact frozen JSON bytes."""
    require_digest(path, variant["alternate_sha256"])
    pages = load(path)
    key, i = str(variant["page_index"]), variant["character_offset"]
    text = pages[key]
    if not 0 <= i < len(text) or text[i] != " ":
        raise ValueError("Unrecognized extraction variant")
    pages[key] = text[:i] + text[i+1:]
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        dest = Path(folder) / path.name
        dest.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
        require_digest(dest, expected)
        backup.mkdir(exist_ok=True, parents=True)
        archived = backup / path.name
        if not archived.exists():
            shutil.copyfile(path, archived)
        require_digest(archived, variant["alternate_sha256"])
        dest.replace(path)
    print(f"Restored frozen spacing in {path.name}. Retained original at {archived}.", flush=True)


def fetch_archive(kind, spec):
    import requests
    folder = QA / kind
    folder.mkdir(exist_ok=True, parents=True)
    archive = QA / spec["archive"]
    if not archive.exists():
        tmp = archive.with_suffix(".part")
        url = "https://qasper-dataset.s3.us-west-2.amazonaws.com/" + archive.name
        with requests.get(url, stream=True, timeout=180) as r, tmp.open("wb") as f:
            r.raise_for_status()
            for block in r.iter_content(2**20):
                f.write(block)
        require_digest(tmp, spec["sha256"])
        tmp.replace(archive)
    require_digest(archive, spec["sha256"])
    with tarfile.open(archive, "r:gz") as tar:
        for name, digest in spec["files"].items():
            dest = folder / name
            if dest.exists():
                require_digest(dest, digest)
                continue
            candidates = [m for m in tar.getmembers() if m.isfile() and Path(m.name).name == name]
            if len(candidates) != 1:
                raise ValueError(f"Ambiguous or missing archive member: {name}")
            tmp = dest.with_suffix(".part")
            with tar.extractfile(candidates[0]) as src, tmp.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            require_digest(tmp, digest)
            tmp.replace(dest)


def audit_pages(path, audit):
    """Score physical training question/page pairs once, independent of slot expansion."""
    by_key = defaultdict(list)
    for row in load(W1 / "samples.json"):
        by_key[row["doc_id"], row["question"].strip()].append(row)
    docs, positive, negative, labels, records = set(), defaultdict(set), defaultdict(set), {}, {}
    for r in stream(path):
        key = (r["doc_id"], r["question"].strip())
        if len(by_key[key]) != 1:
            raise ValueError(f"Ambiguous page reference for {r['qid']}")
        doc, qid = key[0], r["qid"]
        docs.add(doc)
        if records.setdefault(qid, key) != key:
            raise ValueError("Question ID maps to multiple training examples")
        if r["label"] not in (0, 1):
            raise ValueError("Expected binary labels")
        (positive if r["label"] else negative)[qid].add(r["page"])
        src = by_key[key][0]
        labels[qid] = {int(p)-1 for p in L.parse_maybe_list(src["evidence_pages"]) if int(p) > 0}
    held = exclusions(SPLITS, audit, W1 / "selected20.json")
    return {
        "sha256": sha256(path), "documents": len(docs), "questions": len(labels),
        "positive": sum(map(len, positive.values())), "negative": sum(map(len, negative.values())),
        "positive_strict1_overlap": sum(len(positive[q] & labels[q]) for q in labels),
        "negative_strict1_overlap": sum(len(negative[q] & labels[q]) for q in labels),
        "exact_set": sum(positive[q] == labels[q] for q in labels),
        "no_overlap": sum(not (positive[q] & labels[q]) for q in labels),
        "conflicting_pairs": sum(len(positive[q] & negative[q]) for q in labels),
        "overlapping_documents": {k: len(docs & ids) for k, ids in held.items()},
        "labels": [{"qid": q, "doc": records[q][0], "question_key": content_id(*records[q]),
                    "gold": sorted(labels[q]), "positive": sorted(positive[q]), "negative": sorted(negative[q])}
                   for q in sorted(labels)]
    }


def prepare(fetch, historical, verified_pages=False):
    cfg = load(META)
    for kind, spec in cfg["qasper"].items():
        if fetch:
            fetch_archive(kind, spec)
        for name, digest in spec["files"].items():
            require_digest(QA / kind / name, digest)
    if not verified_pages:
        if fetch:
            run("s2_fetch_docs", W1 / "doc_list.json", "data/documents")
        for doc, hashes in cfg["mmlongbench"].items():
            require_digest(Path("data/documents") / doc, hashes["sha256"])
        run("s3_extract_all", "data/documents", "data/pages")
    variants = load(PAGE_COMPAT)["variants"]
    for doc, hashes in cfg["mmlongbench"].items():
        path = Path("data/pages") / (doc + ".json")
        if not verified_pages and doc in variants and sha256(path) == variants[doc]["alternate_sha256"]:
            restore_known_spacing(path, hashes["pages_sha256"], variants[doc], WORK / "extraction_variants")
        require_digest(path, hashes["pages_sha256"])
    save(REPORT / "mm_page_counts.json", {doc: len(L.load_pages("data/pages", doc))
                                         for doc in cfg["mmlongbench"]})
    train, dev = [QA / "raw_train_dev" / f"qasper-{s}-v0.3.json" for s in ("train", "dev")]
    test = QA / "raw_test/qasper-test-v0.3.json"
    splits = {name: set(load(path)) for name, path in (("train", train), ("dev", dev), ("test", test))}
    if len(set.union(*splits.values())) != sum(map(len, splits.values())):
        raise ValueError("Overlapping QASPER document IDs")
    WORK.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=WORK) as td:
        out = Path(td)
        rebuilt = out / "splits"
        run("s1_freeze_splits", W1 / "samples.json", rebuilt, W1 / "selected20.json")
        run("s11_prepare_qasper", train, dev, test, out / "qasper_pages",
            rebuilt / "eval_qasper40.json", out / "qasper_stats.json")
        run("s21_build_qasper_test_eval", test, out / "qasper_pages", rebuilt / "eval_qasper_test1241.json")
        for file in SPLITS.glob("*.json"):
            require_digest(rebuilt / file.name, sha256(file))
        pages = Path("data/qasper_pages")
        pages.mkdir(parents=True, exist_ok=True)
        for file in (out / "qasper_pages").glob("*.json"):
            dest = pages / file.name
            if dest.exists():
                require_digest(dest, sha256(file))
            else:
                file.replace(dest)
        run("s4_autofilter_audit", rebuilt / "audit_pool.json", "data/pages", out / "audit")
        audit = out / "audit/audit_candidates.json"
        run("s5_build_train_pairs", W1 / "samples.json", rebuilt, audit, "data/pages", out / "mm")
        run("s12_build_qasper_pairs", train, out / "qasper_train_pairs.jsonl", out / "qasper_train_stats.json")
        run("s14_merge_pairs", out / "mixed_train_pairs.jsonl",
            f"qasper={out}/qasper_train_pairs.jsonl", f"mmlongbench_doc={out}/mm/train_pairs.jsonl")
        for arm in load(CFG)["train"]["arms"].values():
            require_digest(out / Path(arm["pairs"]).name, arm["sha256"])
        page = audit_pages(out / "mm/train_pairs.jsonl", audit)
        if (page["questions"] != page["exact_set"] or page["negative_strict1_overlap"]
                or any(page["overlapping_documents"].values())):
            raise ValueError("New page labels or document isolation check failed")
        save(REPORT / "strict_labels.json", page)
        if historical:
            require_digest(historical, LEGACY_SHA)
            save(REPORT / "historical_labels.json", audit_pages(historical, audit))
        keys = defaultdict(set)
        by_doc = set()
        for r in stream(out / "qasper_train_pairs.jsonl"):
            by_doc.add(r["doc_id"].removeprefix("qasper_"))
            keys[r["doc_id"], r["question"]].add(r["qid"])
        if not by_doc <= splits["train"]:
            raise ValueError("Non-training QASPER document in the training pool")
        inventory = {
            "data_sha256": sha256(META), "split_sha256": {f.name: sha256(f) for f in sorted(SPLITS.glob("*.json"))},
            "qasper_documents": {s: len(ids) for s, ids in splits.items()}, "qasper_document_overlap": 0,
            "question_keys": len(keys), "multiple_ids_per_key": sum(len(v) > 1 for v in keys.values()),
            "qasper": load(out / "qasper_train_stats.json"), "mm": load(out / "mm/train_pairs_stats.json"),
            "combined": load(out / "mixed_train_pairs.jsonl.stats.json"), "audit": load(audit)["gate"]}
        save(REPORT / "preparation.json", inventory)
        # Publish only a complete, verified build. Do not rewrite consumed streams.
        for src in out.rglob("*"):
            if src.is_file() and "splits" not in src.relative_to(out).parts:
                dst = WORK / src.relative_to(out)
                if dst.exists() and sha256(dst) == sha256(src):
                    continue
                dst.parent.mkdir(parents=True, exist_ok=True)
                src.replace(dst)
    print("Verified data and training streams", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fetch", action="store_true", help="Download missing public files, then verify every input")
    ap.add_argument("--verified-pages", action="store_true", help="Require exact page hashes and skip PDF extraction")
    ap.add_argument("--test-only", action="store_true", help="Only verify or fetch the QASPER evaluator and test set")
    ap.add_argument("--historical", type=Path, help="Optional archived page stream for independent label audit")
    args = ap.parse_args()
    if args.test_only:
        if args.verified_pages or args.historical:
            ap.error("--test-only does not process pages or training pairs")
        spec = load(META)["qasper"]["raw_test"]
        if args.fetch:
            fetch_archive("raw_test", spec)
        for name, digest in spec["files"].items():
            require_digest(QA / "raw_test" / name, digest)
        print("Verified official test and evaluator")
        return
    prepare(args.fetch, args.historical, args.verified_pages)


if __name__ == "__main__":
    main()
