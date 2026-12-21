#!/usr/bin/env python3
"""Rebuild candidate pools and infer full RRF@20 rankings. Never use answer slots."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L
from reranker_core import gold_indices, query
from workshop_common import (CFG, MM, QASPER, RAW, RESULTS, WORK, archived_id, check_ids,
                             content_id, index, load, question_id, save, sha256)
from workshop_rank import HISTORICAL, descending, runtime, score_many
from workshop_train import STUDY_DIR, execution, study_spec
from workshop_evidence import EXTRA

ROOT = RESULTS / "retrieval"
ARCHIVED = {
    "later": {},
    "qasper": {
        "zero": "zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json",
        "mixed": "formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json",
        "qwen3": "qwen3_reranker_qasper_test1241/expanded_zeroshot_rerank.json",
        "bge": "bge_reranker_qasper_test1241/expanded_zeroshot_rerank.json"
    },
    "mm": {
        "zero": "zeroshot_current_mm/zeroshot_rerank.json",
        "qasper_only": "formal_qasper_mm_eval/reranker_eval.json",
        "mixed": "formal_mixed_mm_eval/reranker_eval.json",
        "qwen3": "qwen3_reranker_mm/expanded_zeroshot_rerank.json",
        "bge": "bge_reranker_mm/zeroshot_rerank.json"
    },
}


def get_archive(ds, name):
    rows = load(RAW / ARCHIVED[ds][name])["rows"]
    return index(r for r in rows if r["split"] == "test")


def split_path(ds):
    return {"mm": MM, "qasper": QASPER, "later": EXTRA}[ds]


def read_pages(ds, doc):
    pages = L.load_pages("data/qasper_pages" if ds != "mm" else "data/pages", doc)
    if not pages:
        raise FileNotFoundError(f"Missing native page file: {doc}")
    ocr = ds == "mm" and not L.corpus_pages(pages)
    if ocr:
        pages = L.load_pages(WORK / "ocr_pages", doc)
        if not pages:
            raise FileNotFoundError(f"Run workshop_ocr.py first for {doc}")
    return pages, ocr


def prepare(ds, out, ranker=L.retrieve):
    rows, hashes = [], {}
    cfg = load(CFG)
    if L.GOLD_BASE_MODE != cfg["retrieval"]["gold_mode"]:
        raise ValueError("Set GOLD_BASE_MODE=strict1")
    for question in load(split_path(ds))["test"]:
        doc = question["doc_id"]
        pages, ocr = read_pages(ds, doc)
        hashes[doc] = content_id(pages)
        gold, source = gold_indices(pages, question, ds != "mm")
        bm, _, rrf = ranker(pages, question["question"])
        rows.append({"qid": question_id(question), "doc": doc, "ocr": ocr, "gold": gold,
                     "indexed_gold": [g for g in gold if g in rrf], "source": source,
                     "units": len(rrf), "bm25": bm[:20], "rrf": rrf[:20],
                     "archive": None if ocr else archived_id(question, "qasper" if ds == "later" else ds)})
    index(rows)
    n_native = sum(not r["ocr"] for r in rows)
    expected = (load("configs/candidate_controls_v1.json")["secondary_evidence"]["union_later_only"]
                if ds == "later" else cfg["retrieval"]["sets"][ds])
    if n_native != expected or (ds == "mm" and len(rows) != 60):
        raise ValueError(f"Unexpected evaluation population in {ds}")
    native_ids = [r["archive"] for r in rows if not r["ocr"]]
    if len(set(native_ids)) != len(native_ids):
        raise ValueError("Ambiguous historical question key")
    for name in ARCHIVED[ds]:
        archived = get_archive(ds, name)
        check_ids(archived, native_ids, name)
        for row in rows:
            if not row["ocr"] and set(archived[row["archive"]]["gold"]) != set(row["gold"]):
                raise ValueError(f"Reference disagreement in {name}: {row['qid']}")
    save(out / f"{ds}_pool.json", {"dataset": ds, "split_sha256": sha256(split_path(ds)),
         "text_sha256": hashes, "gold_mode": "official-paragraph" if ds != "mm" else "strict1",
         "rows": rows}, compact=True)
    print(f"{ds}: {n_native} native + {len(rows)-n_native} OCR", flush=True)


def run_spec(names=None, seeds=None):
    cfg = load(CFG)
    plan = cfg["train"]
    study = study_spec()
    specs = {}
    for name in names or ["zero", *HISTORICAL, *plan["arms"]]:
        if name == "zero":
            specs[name] = None
        elif name in HISTORICAL:
            specs[name] = HISTORICAL[name]
        else:
            paired_slots = name in study["arms"]
            source = study["source"] if paired_slots else name
            for seed in seeds or plan["seeds"]:
                path = Path("models") / (STUDY_DIR if paired_slots else execution()["run_dir"]) / name / str(seed)
                meta = load(path / "train_log.json")
                ck = path / f"epoch{plan['epoch_for_test']}.pt"
                if (meta["pairs_sha256"] != plan["arms"][source]["sha256"] or meta["seed"] != seed
                        or meta["args"].get("slot_study") != (name if paired_slots else None)
                        or meta["revision"] != cfg["revision"] or meta["runtime_slot"] != "none"
                        or meta["history"][plan["epoch_for_test"]-1]["sha256"] != sha256(ck)):
                    raise ValueError(f"Wrong checkpoint: {ck}")
                specs[f"{name}_{seed}"] = ck
    return specs


def predict(ds, out, names, seeds, threads, pool_root=None):
    pool_path = (pool_root or out) / f"{ds}_pool.json"
    pool = load(pool_path)
    questions = {question_id(r): r for r in load(split_path(ds))["test"]}
    if pool["split_sha256"] != sha256(split_path(ds)):
        raise ValueError("Split changed after candidate selection")
    check_ids(index(pool["rows"]), questions)
    specs = run_spec(names, seeds)
    pairs, offsets = [], []
    for row in pool["rows"]:
        q = questions[row["qid"]]
        pages, ocr = read_pages(ds, row["doc"])
        if ocr != row["ocr"] or content_id(pages) != pool["text_sha256"][row["doc"]]:
            raise ValueError(f"Input text changed for {row['doc']}")
        offsets.append(len(pairs))
        pairs.extend((query(q["question"]), pages[p]) for p in row["rrf"])
    for name, digest, scores in score_many(pairs, specs, threads):
        archived = get_archive(ds, name) if name in ARCHIVED[ds] else {}
        rankings, disagreements = {}, []
        for row, start in zip(pool["rows"], offsets):
            candidates = row["rrf"]
            order = descending(candidates, scores[start:start+len(candidates)])
            rankings[row["qid"]] = order
            if archived and not row["ocr"]:
                field = "zs_none_top5" if name == "zero" else "finetuned_none_top5"
                if order[:5] != archived[row["archive"]][field]:
                    disagreements.append(row["qid"])
        result = dict(name=name, dataset=ds, checkpoint_sha256=digest, runtime=runtime(),
                      model_revision=load(CFG)["revision"], pool_sha256=sha256(pool_path),
                      archive_top5_mismatches=disagreements if archived else None, rankings=rankings)
        save(out / f"{ds}_{name}.json", result, compact=True)
        if any(name.startswith(arm + "_") for arm in [*load(CFG)["train"]["arms"], *study_spec()["arms"]]):
            save(out / "training" / f"{name}.json", load(specs[name].parent / "train_log.json"))
        print(f"{name} {ds}: {len(rankings)} questions, archived differences="
              f"{len(disagreements) if archived else 'n/a'}", flush=True)


def main():
    cfg = load(CFG)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("prepare", "predict"))
    ap.add_argument("--slot-study", action="store_true", help="Rank with the six answer-exposure models")
    ap.add_argument("--dataset", nargs="+", choices=ARCHIVED, default=["mm", "qasper", "later"])
    ap.add_argument("--models", nargs="+", choices=["zero", *HISTORICAL, *cfg["train"]["arms"]])
    ap.add_argument("--seeds", type=int, nargs="+", choices=cfg["train"]["seeds"])
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--out", type=Path, help="Defaults to a separate work directory when preparing pools")
    args = ap.parse_args()
    if args.slot_study:
        if args.stage != "predict" or args.models or args.out or args.seeds:
            ap.error("The slot study predicts both arms for all seeds using the frozen pools")
        for ds in ("mm", "qasper"):
            predict(ds, RESULTS / "slots", study_spec()["arms"], None, args.threads, ROOT)
        return
    if args.out is None:
        args.out = WORK / "rebuilt_pool" if args.stage == "prepare" else ROOT
    if args.stage == "prepare" and args.out.resolve() == ROOT.resolve():
        ap.error("Rebuild into a separate directory. The released rankings use the frozen pool files.")
    print(f"Using candidate directory {args.out}", flush=True)
    for ds in args.dataset:
        if args.stage == "prepare":
            prepare(ds, args.out)
        else:
            predict(ds, args.out, args.models, args.seeds, args.threads)


if __name__ == "__main__":
    main()
