#!/usr/bin/env python3
"""Reproducible CPU inference-cost probe for the MiniLM Cross-Encoder.

Uses real QASPER question/paragraph pairs sampled from the frozen 200-question
answer-quality manifest. Measures model scoring only (model load excluded).
This is a local CPU reference measurement, not a production serving benchmark.
"""
import argparse
import json
import os
import platform
import re
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runtime_limits


BASE = "cross-encoder/ms-marco-MiniLM-L6-v2"
PARA = re.compile(r"\[Paragraph\s+\d+\]\s*(.*?)(?=\n\n\[Paragraph\s+\d+\]|\Z)", re.S)


def load_pairs(manifest, limit):
    rows = {}
    with open(manifest, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row.get("config") != "mixed":
                continue
            rows.setdefault(row["question_id"], row)
    pairs = []
    for row in rows.values():
        paragraphs = [m.group(1).strip() for m in PARA.finditer(row["context_text"])]
        for paragraph in paragraphs:
            if paragraph:
                pairs.append((row["question"], paragraph))
    if len(pairs) <= limit:
        return pairs
    # Evenly spaced deterministic selection covers the manifest instead of
    # timing only the first few questions.
    return [pairs[(i * len(pairs)) // limit] for i in range(limit)]


def cpu_name():
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for line in f:
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def prompt_size_summary(manifest):
    sizes = {}
    with open(manifest, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            sizes.setdefault(row["config"], []).append(len(row["context_text"]))
    return {
        name: {
            "n": len(values),
            "mean_context_characters": round(statistics.mean(values), 1),
            "median_context_characters": int(statistics.median(values)),
            "max_context_characters": max(values),
        }
        for name, values in sorted(sizes.items())
    }


def benchmark(model, tok, pairs, batch_size, repeats):
    import torch
    encoded = tok([p[0] for p in pairs], [p[1] for p in pairs],
                  padding=True, truncation=True, max_length=512,
                  return_tensors="pt")
    batches = [{k: v[i:i + batch_size] for k, v in encoded.items()}
               for i in range(0, len(pairs), batch_size)]
    model.eval()
    with torch.inference_mode():
        for _ in range(2):
            for batch in batches:
                model(**batch)
        elapsed = []
        for _ in range(repeats):
            start = time.perf_counter()
            for batch in batches:
                model(**batch)
            elapsed.append(time.perf_counter() - start)
    return {
        "pairs": len(pairs),
        "batch_size": batch_size,
        "repeats": repeats,
        "seconds_per_pass_median": round(statistics.median(elapsed), 4),
        "milliseconds_per_pair_median": round(1000 * statistics.median(elapsed) / len(pairs), 3),
        "pairs_per_second_median": round(len(pairs) / statistics.median(elapsed), 2),
        "seconds_per_pass_all": [round(x, 4) for x in elapsed],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("checkpoint")
    ap.add_argument("output")
    ap.add_argument("--pairs", type=int, default=100)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()
    runtime_limits.configure_device("cpu", args.threads)
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    pairs = load_pairs(args.manifest, args.pairs)
    if not pairs:
        raise SystemExit("No question/paragraph pairs found in manifest")
    tok = AutoTokenizer.from_pretrained(BASE, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(BASE, local_files_only=True)
    base_parameters = sum(p.numel() for p in model.parameters())
    base_result = benchmark(model, tok, pairs, args.batch_size, args.repeats)
    state = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    model.load_state_dict(state)
    tuned_result = benchmark(model, tok, pairs, args.batch_size, args.repeats)
    result = {
        "purpose": "CPU reranker inference cost; model loading excluded",
        "dataset": "QASPER 200-question expanded manifest, mixed Top-5 paragraphs",
        "sampling": "100 pairs selected at evenly spaced indices from ordered mixed-config Top-5 paragraphs",
        "sample_pairs": len(pairs),
        "max_length": 512,
        "torch": torch.__version__,
        "transformers": __import__("transformers").__version__,
        "device": "CPU",
        "cpu": cpu_name(),
        "logical_cpus": os.cpu_count(),
        "threads": args.threads,
        "parameter_count": base_parameters,
        "qwen_generation_context_size": prompt_size_summary(args.manifest),
        "base_zero_shot": base_result,
        "mixed_finetuned": tuned_result,
        "caveat": "Microbenchmark on this host; excludes BM25 retrieval, model load, generation, and end-to-end I/O.",
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
