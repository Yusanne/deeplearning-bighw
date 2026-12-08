#!/usr/bin/env python3
"""Paired bootstrap between two evaluation files with different method keys."""
import json
import random
import sys


def mean(values):
    values = list(values)
    return sum(values) / max(len(values), 1)


def ci(values, rng, n_boot):
    boots = sorted(mean(values[rng.randrange(len(values))] for _ in values)
                   for _ in range(n_boot))
    return {"value": round(mean(values), 4),
            "ci95": [round(boots[int(0.025 * n_boot)], 4),
                     round(boots[min(int(0.975 * n_boot), n_boot - 1)], 4)]}


def main():
    a_path, a_method, b_path, b_method, out_path = sys.argv[1:6]
    n_boot = int(sys.argv[6]) if len(sys.argv) > 6 else 2000
    a = json.load(open(a_path, encoding="utf-8")); b = json.load(open(b_path, encoding="utf-8"))
    ar = {(r["split"], r["qid"]): r for r in a["rows"]}
    br = {(r["split"], r["qid"]): r for r in b["rows"]}
    rng = random.Random(2024201433)
    out = {"a": a_path, "a_method": a_method, "b": b_path, "b_method": b_method,
           "n_boot": n_boot, "splits": {}}
    for split in ("dev", "test"):
        keys = sorted(set(ar) & set(br))
        keys = [k for k in keys if k[0] == split]
        if not keys:
            continue
        metrics = {}
        for i, name in enumerate(("hit1", "hit5", "mrr")):
            diffs = [br[k]["metrics"][b_method][i] - ar[k]["metrics"][a_method][i] for k in keys]
            metrics[name] = ci(diffs, rng, n_boot)
        out["splits"][split] = {"n": len(keys), "delta_b_minus_a": metrics}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
