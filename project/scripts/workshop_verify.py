#!/usr/bin/env python3
"""Replay the release in a temporary directory. No downloads, training or inference."""
import argparse
import contextlib
import io
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
if __name__ == "__main__":
    from runtime_limits import prepare_replay
    prepare_replay()

import workshop_answers as answers
import workshop_budget as budget
import workshop_controls as controls
import workshop_dashboard as dashboard
import workshop_human as human
import workshop_intervention as intervention
import workshop_portability as portability
import workshop_reader_inputs as prompts
import workshop_replication as replication
import workshop_restart as restart
import workshop_retrieval as retrieval
import workshop_sensitivity as sensitivity
import workshop_slots as slots
import workshop_tables as tables
import workshop_trained_reader as trained
from s36_score_answer_quality import main as fixed_score, norm_answer
from workshop_common import (CFG, RESULTS, check_ids, index, load, save, save_lines, sha256,
                             stream, write_text)
from workshop_train import execution, study_spec, STUDY_DIR

SECTIONS = ("retrieval", "controls", "answers", "replication", "budget", "trained", "sensitivity",
            "portability", "slots", "human")


def compare(root):
    paths = sorted(p for p in root.rglob("*") if p.is_file())
    if not paths:
        raise ValueError("No files were recomputed")
    diff = [p.relative_to(root) for p in paths if sha256(p) != sha256(RESULTS / p.relative_to(root))]
    if diff:
        raise ValueError("Byte differences in replayed outputs: " + ", ".join(map(str, diff)))
    print(f"Verified {len(paths)} recomputed files against the published bytes.", flush=True)
    return len(paths)


def validate_generation(name, replica=False):
    assignments, records, _ = answers.check_generation(name, replica)
    source = (answers.REPLICATION if replica else answers.ROOT) / name
    run = load(source / "generation.json")
    required = {"workshop_generate.py", "workshop_common.py", "s40_gen_local_qwen_npu.py"}
    check_ids(run["scripts"], required, "generator scripts")
    if any(sha256(Path("scripts") / file) != sig for file, sig in run["scripts"].items()):
        raise ValueError(f"Unrecognized generator source in {source}")
    if name == "validation":
        links = ((r["question_id"], r["config"], r["request"]) for r in assignments)
        population = set(prompts.cohort())
        methods = load(answers.METRICS)["contrasts"]["validation"]
        expected = {(q, m) for q in population for pair in methods for m in pair}
    else:
        links = ((r["qid"], m, rid) for r in assignments for m, rid in r["requests"].items())
        methods = load(answers.ROOT / name / "design.json")["methods"]
        expected = {(q, m) for q in index(assignments) for m in methods}
    links = list(links)
    if len(links) != len(expected):
        raise ValueError(f"Duplicate or missing method assignment in {name}")
    check_ids(((q, m) for q, m, _ in links), expected)
    check_ids((rid for _, _, rid in links), records)
    print(f"Verified {source} ({len(links)} assignments, {len(records)} distinct responses).", flush=True)


def validate_references(questions, references):
    """Check that the single-reference controls use the same first answerable label."""
    for q, row in index(questions, "question_id").items():
        first = next((r for r in references[q] if r["type"] != "none"), None)
        if first is None or norm_answer(first["answer"]) != norm_answer(row["answer"]):
            raise ValueError(f"Single-reference answer differs from the official label for {q}")
    print(f"Verified {len(questions)} normalized first answerable references.", flush=True)


def validate_weights(study):
    cfg = load(CFG)
    root = slots.OUT if study else retrieval.ROOT
    run_dir = STUDY_DIR if study else execution()["run_dir"]
    arms = study_spec()["arms"] if study else cfg["train"]["arms"]
    for seed in cfg["train"]["seeds"]:
        for arm in arms:
            published = root / "training" / f"{arm}_{seed}.json"
            model_dir = Path("models") / run_dir / arm / str(seed)
            if sha256(published) != sha256(model_dir / "train_log.json"):
                raise ValueError(f"Training log changed for {arm}/{seed}")
            for ep in load(published)["history"]:
                if sha256(model_dir / f"epoch{ep['epoch']}.pt") != ep["sha256"]:
                    raise ValueError(f"Checkpoint changed for {arm}/{seed}")
    if not study:
        for name, path in retrieval.HISTORICAL.items():
            if sha256(path) != load(root / f"mm_{name}.json")["checkpoint_sha256"]:
                raise ValueError(f"Historical checkpoint changed for {name}")
    print(f"Verified weights for {run_dir}.", flush=True)


def validate_prompts(root, scratch, sections):
    if "answers" in sections or "replication" in sections:
        assignments = answers.ROOT / "validation/assignments.jsonl"
        questions = prompts.cohort()
        orders = {k: {} for k in questions}
        for row in stream(assignments):
            orders[row["question_id"]][row["config"]] = row["retrieval_top5"]
        spec = load(prompts.CONTROLS)
        requests, records = prompts.make_requests(questions, orders, list(spec["cells"]) + spec["other_orders"])
        save_lines(root / "answers/validation/assignments.jsonl", records)
        save_lines(scratch / "validation.jsonl", requests)
        if sha256(scratch / "validation.jsonl") != load(assignments.with_name("design.json"))["requests_sha256"]:
            raise ValueError("The validation prompts do not match the exact input manifest")
        intervention.prepare(root / "answers/intervention", scratch / "intervention.jsonl")
    if "trained" in sections:
        trained.prepare(root / "answers/trained", scratch / "trained.jsonl")
    if "budget" in sections:
        budget.prepare(root / "answers/budget", scratch / "budget.jsonl")
    if "portability" in sections:
        for ds in load(portability.SPEC)["sets"]:
            retrieval.prepare(ds, root / "portability/stable", portability.stable_sparse)


def replay(sections, official=False, requests=False, weights=False, vectors=False):
    if requests and not official:
        raise ValueError("Prompt reconstruction requires the official test data. Specify --official.")
    if vectors and "portability" not in sections:
        raise ValueError("The vector-cache replay requires the portability section")
    evaluator, refs = answers.official_data() if official else (None, None)
    if official:
        validate_references(load(answers.QASPER)["test"], refs)
    with tempfile.TemporaryDirectory(prefix="citefaith-replay-") as directory:
        scratch = Path(directory)
        out = scratch / "results"
        if "retrieval" in sections:
            for ds in ("mm", "qasper"):
                summary = tables.evaluate(ds)
                save(out / f"retrieval/{ds}_summary.json", summary)
                write_text(out / f"retrieval/{ds}_summary.md", tables.render(summary))
            if weights:
                validate_weights(False)
        if "controls" in sections:
            for ds in ("mm", "qasper"):
                summary = controls.summarize(ds)
                save(out / f"controls/{ds}_summary.json", summary)
                write_text(out / f"controls/{ds}_summary.md", controls.render(summary))
        if "answers" in sections:
            fixed = Path("results/reproducibility/aq_fixed_kimi")
            with contextlib.redirect_stdout(io.StringIO()):
                fixed_score(fixed / "aq_manifest.jsonl", fixed / "aq_answers_kimi_cached.jsonl",
                            out / "scoring", single_integer=True)
            validate_generation("validation")
            validate_generation("intervention")
            for name in load(answers.METRICS)["contrasts"]:
                answers.recompute(name, out / "answers" / name, evaluator, refs)
            dest = out / "answers/intervention"
            bundle = intervention.score(dest=dest) if official else None
            intervention.summarize(dest, scores=bundle)
        if "replication" in sections:
            for name in load(answers.SECOND)["cohorts"]:
                validate_generation(name, True)
            replication.run(out / "replication", official)
        if "budget" in sections:
            validate_generation("budget")
            validate_generation("budget", True)
            budget.summarize(out, official)
            restart.summarize(out / "restart")
        if "trained" in sections:
            validate_generation("trained")
            dest = out / "answers/trained"
            trained.summarize(dest, trained.score(dest) if official else None)
        if "sensitivity" in sections:
            sensitivity.run(out / "sensitivity")
        if "portability" in sections:
            portability.summarize(out / "portability")
            if vectors:
                portability.dense_replay(out / "portability", Path("work/workshop/qwen3.sqlite"), native=False)
        if "slots" in sections:
            slots.summarize(out / "slots")
            if weights:
                validate_weights(True)
        if "human" in sections:
            save(out / "human/design.json", human.sample())
        if requests:
            validate_prompts(out, scratch, sections)
        if set(sections) == set(SECTIONS):
            write_text(out / "index.html", dashboard.render())
        return compare(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sections", choices=SECTIONS, nargs="+", default=SECTIONS)
    ap.add_argument("--official", action="store_true", help="Also rescore raw answers using QASPER v0.3")
    ap.add_argument("--requests", action="store_true", help="Rebuild prompts and stable pools from page text")
    ap.add_argument("--weights", action="store_true", help="Verify local model files and both epochs")
    ap.add_argument("--vectors", action="store_true", help="Rebuild stable dense ranks from the read-only cache")
    args = ap.parse_args()
    replay(args.sections, args.official, args.requests, args.weights, args.vectors)
