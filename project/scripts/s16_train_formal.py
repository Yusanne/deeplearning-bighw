#!/usr/bin/env python3
"""Train MiniLM with explicit answer slots, aligned pair encoding and resumable batches.

Use --slots none for the reproducible workshop protocol. The historical three-slot
setting requires complete, matching generation inputs. Run from project/.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import random
import sys
import time

if __name__ == "__main__":
    # Bound library pools before loading NumPy or Torch, even in preflight mode.
    host = Path("/proc/loadavg")
    if host.is_file():
        print("Host load and runnable/total threads:", " ".join(host.read_text().split()[:4]), flush=True)
    for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "RAYON_NUM_THREADS"):
        os.environ[var] = "1"
    os.environ.update(OMP_NUM_THREADS="2", TOKENIZERS_PARALLELISM="false")

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L
from reranker_core import (MAX_CHARS, MODEL, NO_ANSWER, encode_pairs, gold_indices,
                           hit_metrics, query, rank)
from workshop_common import content_id, sha256

EVAL_SPLITS = {"mm": ("data_splits/eval_main80.json", "data/pages"),
               "qasper": ("data_splits/eval_qasper40.json", "data/qasper_pages")}


def jsonl(path):
    with Path(path).open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def source_key(r):
    return (r.get("source_dataset") or "qasper", r["doc_id"], r["question"])


def load_generated(gen_path, manifest_path):
    for path in (gen_path, manifest_path):
        if not path or not Path(path).is_file():
            raise FileNotFoundError(f"Missing gen input {path!r}. Supply both files or select --slots none")
    answers = {}
    for r in jsonl(gen_path):
        if r["qid"] in answers:
            raise ValueError(f"Duplicate generated training answer: {r['qid']}")
        answers[r["qid"]] = r
    result, ids = {}, set()
    for item in jsonl(manifest_path):
        qid, key = item["qid"], source_key(item)
        if qid in ids or key in result:
            raise ValueError(f"Duplicate training manifest entry: {qid}")
        ids.add(qid)
        record = answers.get(qid, {})
        answer = record.get("gen_answer")
        if isinstance(answer, list):
            answer = " ".join(map(str, answer))
        result[key] = "" if record.get("failed") or answer is None else str(answer).strip()
    unknown = answers.keys() - ids
    if unknown:
        raise ValueError(f"{len(unknown)} generated IDs outside the specified training manifest")
    return result


def load_pairs(pairs_path, gen_path=None, manifest_path=None, source_filter="", max_questions=0,
               answer_slots=("gold", "gen", "none"), study=False):
    if (not answer_slots or len(set(answer_slots)) != len(answer_slots)
            or set(answer_slots) - {"none", "gen", "gold"}):
        raise ValueError(f"Invalid answer slots: {answer_slots}")
    generated = load_generated(gen_path, manifest_path) if "gen" in answer_slots else {}
    groups = {}
    for r in jsonl(pairs_path):
        key = source_key(r)
        if source_filter and key[0] != source_filter:
            continue
        if max_questions and key not in groups and len(groups) >= max_questions:
            continue
        candidates = groups.setdefault(key, {})
        page = int(r["page"])
        if page < 0 or r["label"] not in (0, 1) or not r["page_text"].strip():
            raise ValueError(f"Invalid pair in {r['qid']}")
        if page in candidates:
            if any(candidates[page][k] != r[k] for k in ("label", "page_text", "gold_answer")):
                raise ValueError(f"Conflicting duplicate pair in {r['qid']}, page {page}")
            continue
        candidates[page] = r
    if not groups:
        raise ValueError("No training questions after filtering")
    rows, counts = [], Counter()
    for key, candidates in groups.items():
        base = next(iter(candidates.values()))
        if {v["label"] for v in candidates.values()} != {0, 1}:
            raise ValueError(f"Missing positive or negative candidate in {base['qid']}")
        values = {"gold": base["gold_answer"], "none": NO_ANSWER, "gen": generated.get(key)}
        for slot in answer_slots:
            if not values[slot]:
                raise ValueError(f"Missing {slot} answer for {base['qid']}. No partial slot expansion.")
            for r in candidates.values():
                rows.append({"query": query(base["question"], values[slot]),
                             "page_text": r["page_text"][:MAX_CHARS],
                             "source": key[0], "label": r["label"]})
                if study:
                    gold = base["gold_answer"]
                    if not str(gold or "").strip() or any(x["gold_answer"] != gold for x in candidates.values()):
                        raise ValueError(f"Missing or inconsistent training answer in {base['qid']}")
                    rows[-1].update(question_key=content_id(*key), gold_query=query(base["question"], gold))
                counts[slot] += 1
    return rows, counts, len(groups)


def evaluate(model, tok, device, max_length=512):
    """Use the same label indexing, query, truncation and inputs as S17/S22."""
    out = {}
    model.eval()
    for name, (split_path, pages_dir) in EVAL_SPLITS.items():
        ev = json.loads(Path(split_path).read_text(encoding="utf-8"))
        metrics = []
        for row in ev["dev"]:
            pages = L.load_pages(pages_dir, row["doc_id"])
            if not pages or not L.corpus_pages(pages):
                continue
            gold, _ = gold_indices(pages, row, ev.get("strict_evidence"))
            cand = L.retrieve(pages, row["question"])[2][:20]
            order = rank(model, tok, pages, cand, row["question"], device, max_length)
            metrics.append(hit_metrics(order, gold))
        if not metrics:
            raise ValueError(f"No usable {name} dev data in {pages_dir}")
        out[name + "_dev"] = dict(n=len(metrics), **{
            metric: round(sum(z) / len(z), 6)
            for metric, z in zip(("hit1", "hit5", "mrr"), zip(*metrics))})
    model.train()
    return out


def batches_for_epoch(lengths, extra_start, size, seed):
    """Shuffle within local length buckets. Keep base batches identical between arms."""
    rng = random.Random(seed)
    batches = []
    for start, stop in ((0, extra_start), (extra_start, len(lengths))):
        ids = list(range(start, stop))
        rng.shuffle(ids)
        width = size * 32
        for i in range(0, len(ids), width):
            window = sorted(ids[i:i+width], key=lengths.__getitem__)
            batches.extend(window[j:j+size] for j in range(0, len(window), size))
    rng.shuffle(batches)
    return batches


def slot_schedule(rows, seed):
    """Complement a balanced question-level randomization across the two epochs."""
    questions = sorted({r["question_key"] for r in rows})
    random.Random(seed).shuffle(questions)
    first = set(questions[:len(questions)//2])
    mask = [r["question_key"] in first for r in rows]
    return [mask, [not flag for flag in mask]]


def select_view(enc, alt, idx, width, use_gold, device):
    batch = {}
    for k, values in enc.items():
        x = values[idx, :width]
        if alt is not None:
            x = torch.where(use_gold, alt[k][idx, :width], x)
        batch[k] = x.to(device)
    return batch


def encoded_rows(rows, tok, max_length):
    parts = []
    for start in range(0, len(rows), 512):
        pairs = [(r["query"], r["page_text"]) for r in rows[start:start+512]]
        parts.append(encode_pairs(tok, pairs, max_length, padding="max_length"))
    return {k: torch.cat([part[k] for part in parts]) for k in parts[0]}


def atomic_save(state, path):
    tmp = path.with_suffix(".tmp")
    torch.save(state, tmp)
    os.replace(tmp, path)


def cpu_copy(value):
    """Keep saved states portable, including optimizer tensors on an Ascend device."""
    if torch.is_tensor(value):
        return value.detach().cpu()
    if isinstance(value, dict):
        return {key: cpu_copy(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return type(value)(cpu_copy(item) for item in value)
    return value


def training_rows(args):
    slots = tuple(args.slots.split(","))
    study = getattr(args, "slot_study", None)
    if study and (args.epochs != 2 or slots != ("none",) or args.extra_qasper):
        raise ValueError("The slot study uses two epochs, the none base slot and no replay")
    rows, counts, n_questions = load_pairs(
        args.pairs, args.gen, args.manifest, args.source_filter, args.max_questions, slots, bool(study))
    rows.sort(key=lambda r: r["source"] != "qasper")
    extra_start = sum(r["source"] == "qasper" for r in rows)
    if args.extra_qasper:
        if len(rows) != extra_start or args.extra_qasper > len(rows) or slots != ("none",):
            raise ValueError("Matched sampling needs enough QASPER-only, none-slot rows")
        extra = random.Random(args.seed).sample(rows, args.extra_qasper)
        rows.extend(extra)
        counts["none"] += len(extra)
    if args.expected_rows and len(rows) != args.expected_rows:
        raise ValueError(f"Expected {args.expected_rows} rows, got {len(rows)}")
    info = {"slots": dict(counts), "questions": n_questions, "examples": len(rows),
            "sources": dict(Counter(r["source"] for r in rows)),
            "positives": sum(r["label"] for r in rows), "pairs_sha256": sha256(args.pairs)}
    if "gen" in slots:
        info.update(gen_sha256=sha256(args.gen), manifest_sha256=sha256(args.manifest))
    if study:
        schedule = slot_schedule(rows, args.seed)
        n_gold = [sum(m) if study == "privileged" else 0 for m in schedule]
        info.update(slot_study=study, question_schedule_sha256=content_id(schedule),
                    slots_by_epoch=[{"none": len(rows)-g, "gold": g} for g in n_gold])
    return rows, extra_start, info


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pairs", required=True)
    ap.add_argument("--gen")
    ap.add_argument("--manifest")
    ap.add_argument("--slots", default="gold,gen,none", help="comma-separated subset of gold,gen,none")
    ap.add_argument("--out", required=True)
    ap.add_argument("--base-model", default=MODEL)
    ap.add_argument("--revision", default=None)
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--device", default="npu", help="Explicit accelerator. No device fallback.")
    ap.add_argument("--threads", type=int, default=2, choices=(1, 2))
    ap.add_argument("--slot-study", choices=("control", "privileged"))
    ap.add_argument("--seed", type=int, default=2024201433)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--source-filter", default="")
    ap.add_argument("--max-questions", type=int, default=0)
    ap.add_argument("--expected-rows", type=int, default=0)
    ap.add_argument("--extra-qasper", type=int, default=0, help="QASPER replay rows for matched budget")
    ap.add_argument("--checkpoint-steps", type=int, default=200)
    ap.add_argument("--skip-eval", action="store_true", help="smoke tests only")
    ap.add_argument("--preflight", action="store_true")
    args = ap.parse_args()
    if args.device == "cpu" and not args.preflight:
        loadavg = Path("/proc/loadavg")
        if not loadavg.is_file() or not hasattr(os, "sched_getaffinity"):
            ap.error("CPU training requires a readable Linux thread and load preflight")
        one, _, _, tasks, _ = loadavg.read_text().split()
        available = len(os.sched_getaffinity(0))
        if max(float(one), int(tasks.split("/")[0])-1) + args.threads > available:
            ap.error("Insufficient host CPU headroom. No training started")
    if min(args.threads, args.batch_size, args.epochs, args.max_length) < 1 or min(
            args.extra_qasper, args.max_questions, args.expected_rows, args.checkpoint_steps) < 0:
        ap.error("Invalid training dimensions")
    rows, extra_start, info = training_rows(args)
    print(json.dumps(info), flush=True)
    if args.preflight:
        return
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    last = out / "last.pt"
    if not args.resume and (last.exists() or any(out.glob("epoch*.pt"))):
        raise FileExistsError(f"Existing training run in {out}. Use --resume or choose a new output path")
    if args.resume and not last.exists():
        raise FileNotFoundError(last)

    import transformers
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    use_npu = args.device.split(":")[0] == "npu"
    if use_npu:
        import torch_npu
        if not torch.npu.is_available():
            raise RuntimeError("Ascend requested but not available")
        torch.npu.set_device(int(args.device.split(":")[1]) if ":" in args.device else 0)
        torch.npu.manual_seed_all(args.seed)
        info.update(torch_npu=torch_npu.__version__, accelerator=torch.npu.get_device_name(0))
    torch.manual_seed(args.seed)
    random.seed(args.seed)
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    tok = AutoTokenizer.from_pretrained(args.base_model, revision=args.revision)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.base_model, revision=args.revision).to(args.device)
    positive = info["positives"]
    weight = (len(rows) - positive) / positive
    lossf = torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor([weight], device=args.device))
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, foreach=False)
    enc = encoded_rows(rows, tok, args.max_length)
    labels = torch.tensor([r["label"] for r in rows], dtype=torch.float32)
    lengths = enc["attention_mask"].sum(dim=1).tolist()
    alt, schedule, widths = None, None, lengths
    if args.slot_study:
        alt = encoded_rows([dict(r, query=r["gold_query"]) for r in rows], tok, args.max_length)
        alt_lengths = alt["attention_mask"].sum(dim=1).tolist()
        widths = [max(i, j) for i, j in zip(lengths, alt_lengths)]
        schedule = slot_schedule(rows, args.seed)
        info["padding_sha256"] = content_id(widths)
        info["batch_sha256"] = [content_id(batches_for_epoch(lengths, extra_start, args.batch_size, args.seed+ep))
                                for ep in range(1, args.epochs+1)]
    info.update(base=args.base_model, revision=getattr(model.config, "_commit_hash", None),
                inputs=list(enc), pos_weight=weight, torch=str(torch.__version__),
                transformers=transformers.__version__, max_chars=MAX_CHARS,
                seed=args.seed, gold_mode=L.GOLD_BASE_MODE, runtime_slot="none")
    spec = {k: v for k, v in vars(args).items() if k not in
            ("out", "resume", "epochs", "checkpoint_steps", "preflight")}
    info["code_sha256"] = {p.name: sha256(p) for p in
                           (Path(__file__), Path(__file__).with_name("reranker_core.py"),
                            Path(__file__).with_name("lib_cf.py"), Path(__file__).with_name("workshop_common.py"))}
    signature = {"info": info, "settings": spec}
    epoch, start, total, processed, history = 1, 0, 0., 0, []
    use_cuda = torch.device(args.device).type == "cuda"
    if args.resume:
        state = torch.load(last, map_location="cpu", weights_only=True)
        if state.get("signature") != signature:
            raise ValueError("Cannot resume a legacy or incompatible run. Check input hashes and settings.")
        model.load_state_dict(state["model"])
        opt.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["rng"])
        if use_cuda:
            torch.cuda.set_rng_state_all(state["cuda_rng"])
        if use_npu:
            torch.npu.set_rng_state(state["npu_rng"])
        epoch, start, total, processed, history = state["progress"]
        del state

    def checkpoint(progress):
        atomic_save({"model": cpu_copy(model.state_dict()), "optimizer": cpu_copy(opt.state_dict()),
                     "signature": signature, "progress": progress,
                     "rng": torch.get_rng_state(),
                     "npu_rng": torch.npu.get_rng_state() if use_npu else None,
                     "cuda_rng": torch.cuda.get_rng_state_all() if use_cuda else None}, last)

    for ep in range(epoch, args.epochs + 1):
        model.train()
        batches = batches_for_epoch(lengths, extra_start, args.batch_size, args.seed + ep)
        launched = time.monotonic()
        for bi in range(start, len(batches)):
            indices = batches[bi]
            n_tokens = max(widths[i] for i in indices)
            # Slice padding only. Preserve every tokenizer field (including BERT segments).
            mask = None
            if schedule is not None:
                mask = torch.tensor([args.slot_study == "privileged" and schedule[ep-1][i]
                                     for i in indices], dtype=torch.bool).unsqueeze(1)
            batch = select_view(enc, alt, indices, n_tokens, mask, args.device)
            y = labels[indices].to(args.device)
            opt.zero_grad(set_to_none=True)
            logits = model(**batch).logits.view(-1)
            loss = lossf(logits, y)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True, foreach=False)
            opt.step()
            total += loss.item() * len(indices)
            processed += len(indices)
            if bi == start or (bi+1) % 50 == 0:
                print(f"epoch={ep} step={bi+1}/{len(batches)} loss={total/processed:.5f} "
                      f"elapsed={time.monotonic()-launched:.1f}s", flush=True)
            if args.checkpoint_steps and (bi+1) % args.checkpoint_steps == 0:
                checkpoint((ep, bi+1, total, processed, history))
        if processed != len(rows):
            raise RuntimeError("Training epoch lost examples")
        dev = {} if args.skip_eval else evaluate(model, tok, args.device, args.max_length)
        dest = out / f"epoch{ep}.pt"
        atomic_save(cpu_copy(model.state_dict()), dest)
        history.append({"epoch": ep, "loss": round(total/processed, 6), "dev": dev,
                        "steps": len(batches), "sha256": sha256(dest)})
        print(json.dumps(history[-1]), flush=True)
        log = {**info, "args": vars(args), "history": history}
        (out / "train_log.json").write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")
        start, total, processed = 0, 0., 0
        checkpoint((ep+1, start, total, processed, history))


if __name__ == "__main__":
    main()
