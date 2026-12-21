#!/usr/bin/env python3
"""Run the fixed workshop training plan from project/. Resume incomplete runs safely."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workshop_common import CFG, load, sha256 as digest

STUDY = Path("configs/slot_study_v1.json")
STUDY_DIR = "workshop_slot_v1_ascend"


def code_versions():
    sources = {name: digest(Path("scripts") / name)
               for name in ("s16_train_formal.py", "reranker_core.py", "lib_cf.py", "workshop_common.py")}
    original = dict(sources)
    original["s16_train_formal.py"] = digest("configs/provenance/s16_ascend_v1.py.txt")
    original["lib_cf.py"] = digest("configs/provenance/lib_cf_ascend_v1.py.txt")
    return sources, original


def study_spec():
    spec = load(STUDY)
    cfg = load(CFG)
    if (spec["base_protocol_sha256"] != digest(CFG) or spec["seeds"] != cfg["train"]["seeds"]
            or spec["epochs"] != cfg["train"]["epochs"]):
        raise ValueError("Training plan changed after defining the slot study")
    return spec


def execution():
    runtime = load("configs/ascend_execution_v1.json")
    if runtime["protocol_sha256"] != digest(CFG) or runtime["backend"] != "npu":
        raise ValueError("Execution plan does not match the locked Ascend protocol")
    return runtime


def train(config, arm, seed, threads, preflight=False):
    plan = config["train"]
    study = study_spec()
    paired_slots = arm in study["arms"]
    inputs = plan["arms"][study["source"] if paired_slots else arm]
    if digest(inputs["pairs"]) != inputs["sha256"]:
        raise ValueError(f"{arm}: input checksum mismatch. Rebuild the workshop data first")
    runtime = execution()
    out = Path("models") / (STUDY_DIR if paired_slots else runtime["run_dir"]) / arm / str(seed)
    params = {k: plan[k] for k in ("epochs", "lr", "max_length", "batch_size", "expected_rows", "slots")}
    params.update(seed=seed, threads=threads, base_model=config["model"], revision=config["revision"],
                  out=str(out), device=runtime["backend"], pairs=inputs["pairs"], extra_qasper=inputs["extra_qasper"])
    if paired_slots:
        params.update(slot_study=arm)
    cmd = [sys.executable, "-u", "scripts/s16_train_formal.py"]
    for key, value in params.items():
        cmd.extend(["--" + key.replace("_", "-"), str(value)])
    env = dict(os.environ, GOLD_BASE_MODE="strict1", OMP_NUM_THREADS=str(threads),
               OPENBLAS_NUM_THREADS="1", RAYON_NUM_THREADS="1", MKL_NUM_THREADS="1",
               TOKENIZERS_PARALLELISM="false")
    if preflight:
        subprocess.run(cmd + ["--preflight"], check=True, env=env)
        return
    log_file = out / "train_log.json"
    versions = code_versions()

    def complete():
        if not log_file.exists():
            return False
        meta = json.loads(log_file.read_text(encoding="utf-8"))
        if (meta["code_sha256"] not in versions or meta["pairs_sha256"] != inputs["sha256"] or
                meta["revision"] != config["revision"] or not meta.get("accelerator") or
                meta["args"].get("slot_study") != params.get("slot_study") or
                meta["examples"] != plan["expected_rows"] or
                any(meta["args"][k] != v for k, v in params.items())):
            raise ValueError(f"Conflicting run in {out}")
        for i, e in enumerate(meta["history"], 1):
            if (e["epoch"] != i or e["steps"] != plan["steps_per_epoch"] or
                    digest(out / f"epoch{i}.pt") != e["sha256"]):
                raise ValueError(f"Invalid checkpoint in {out}")
        return len(meta["history"]) == plan["epochs"]

    if complete():
        print(f"Verified {out}", flush=True)
        return
    if log_file.exists() and load(log_file)["code_sha256"] != versions[0]:
        raise ValueError("Only complete historical runs can be verified under a newer trainer")
    if (out / "last.pt").exists():
        cmd.append("--resume")
    print(f"Running {out}", flush=True)
    subprocess.run(cmd, check=True, env=env)
    if not complete():
        raise ValueError(f"Training incomplete in {out}")


def main():
    cfg = json.loads(Path("configs/workshop_v1.json").read_text(encoding="utf-8"))
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--slot-study", action="store_true", help="Separate matched training-answer intervention")
    ap.add_argument("--arm", choices=[*cfg["train"]["arms"], *study_spec()["arms"]])
    ap.add_argument("--seed", type=int, choices=cfg["train"]["seeds"])
    ap.add_argument("--threads", type=int, default=execution()["host_threads"])
    ap.add_argument("--preflight", action="store_true")
    args = ap.parse_args()
    if not 1 <= args.threads <= execution()["host_threads"]:
        ap.error("Use one or two host threads for the Ascend plan")
    arms = study_spec()["arms"] if args.slot_study else cfg["train"]["arms"]
    if args.arm and args.arm not in arms:
        ap.error("Arm does not belong to the chosen study")
    for seed in [args.seed] if args.seed else cfg["train"]["seeds"]:
        for arm in [args.arm] if args.arm else arms:
            train(cfg, arm, seed, args.threads, args.preflight)


if __name__ == "__main__":
    main()
