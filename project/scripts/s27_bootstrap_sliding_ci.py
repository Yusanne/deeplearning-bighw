#!/usr/bin/env python3
"""Paired bootstrap for the auxiliary sliding-window comparison."""
import json
import random
import sys


def mean(xs):
    xs = list(xs)
    return sum(xs) / max(len(xs), 1)


def ci(values, rng, n_boot):
    observed = mean(values)
    boots = sorted(mean(values[rng.randrange(len(values))] for _ in values)
                   for _ in range(n_boot))
    return {"value": round(observed, 4),
            "ci95": [round(boots[int(0.025 * n_boot)], 4),
                     round(boots[min(int(0.975 * n_boot), n_boot - 1)], 4)]}


def main():
    src, dst = sys.argv[1:3]
    n_boot = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
    data = json.load(open(src, encoding="utf-8"))
    rng = random.Random(2024201433)
    out = {"source": src, "n_boot": n_boot, "splits": {}}
    for split in ("dev", "test"):
        rows = [r for r in data["rows"] if r["split"] == split]
        if not rows:
            continue
        result = {"n": len(rows), "absolute": {}, "delta_sliding_minus_baseline": {}}
        for label in ("baseline_finetuned_gen", "sliding_finetuned_gen"):
            result["absolute"][label] = {}
            for idx, metric in enumerate(("hit1", "hit5", "mrr")):
                result["absolute"][label][metric] = ci(
                    [r["metrics"][label][idx] for r in rows], rng, n_boot)
        for idx, metric in enumerate(("hit1", "hit5", "mrr")):
            result["delta_sliding_minus_baseline"][metric] = ci(
                [r["metrics"]["sliding_finetuned_gen"][idx] -
                 r["metrics"]["baseline_finetuned_gen"][idx] for r in rows],
                rng, n_boot)
        out["splits"][split] = result
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
