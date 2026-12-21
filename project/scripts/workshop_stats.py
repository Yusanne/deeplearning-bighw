"""Document-cluster uncertainty for paired, question-weighted effects."""
from collections import Counter
import numpy as np


class Clusters:
    """Reuse one set of document draws for all columns and paired contrasts.

    Multiple training seeds are averaged per question before estimating uncertainty.
    This interval conditions on the trained runs. It does not describe seed variation.
    """
    def __init__(self, docs, seed=20261218, draws=10000, level=0.95, unit="document"):
        if unit != "document" or len(docs) < 1 or draws < 1 or not 0 < level < 1:
            raise ValueError("Invalid cluster bootstrap settings")
        labels, inverse = np.unique(docs, return_inverse=True)
        self.inverse = inverse
        self.counts = np.bincount(inverse)
        self.tail = (1 - level) / 2
        rng = np.random.default_rng(seed)
        m = len(labels)
        self.weights = np.zeros((draws, m), dtype=np.float64)
        for start in range(0, draws, 500):
            batch = self.weights[start:start+500]
            sampled = rng.integers(0, m, (len(batch), m))
            np.add.at(batch, (np.arange(len(batch))[:, None], sampled), 1)
        self.weights /= (self.weights @ self.counts)[:, None]

    def intervals(self, rows):
        data = np.asarray(rows, dtype=np.float64)
        if data.ndim == 1:
            data = data[:, None]
        if len(self.inverse) != len(data) or data.ndim != 2 or not np.isfinite(data).all():
            raise ValueError("One finite row per paired question required")
        sums = np.zeros((len(self.counts), data.shape[1]))
        np.add.at(sums, self.inverse, data)
        draws = self.weights @ sums
        bounds = np.quantile(draws, [self.tail, 1-self.tail], axis=0)
        return np.vstack([data.mean(axis=0), bounds]).T.round(6).tolist()


def paired_sign_flip(differences, docs):
    """Exact two-sided document sign-flip p under independent symmetric signs.

    Integer question contrasts permit dynamic programming, including ties. A sum
    across paired seeds is valid here, as its scale cancels in the comparison.
    """
    if len(differences) != len(docs) or not docs:
        raise ValueError("Unpaired samples")
    totals = Counter()
    for doc, value in zip(docs, differences):
        if int(value) != value:
            raise ValueError("Only integer-valued contrasts supported")
        totals[doc] += int(value)
    observed = abs(sum(totals.values()))
    distribution = Counter({0: 1})
    for delta in totals.values():
        if not delta:
            continue
        expanded = Counter()
        for value, count in distribution.items():
            expanded[value+delta] += count
            expanded[value-delta] += count
        distribution = expanded
    extreme = sum(c for s, c in distribution.items() if abs(s) >= observed)
    return {"nonzero_documents": sum(v != 0 for v in totals.values()),
            "p_two_sided": round(extreme / sum(distribution.values()), 8)}


def fmt(interval, precision=3):
    point, low, high = interval
    return f"{point:+.{precision}f} [{low:+.{precision}f}, {high:+.{precision}f}]"
