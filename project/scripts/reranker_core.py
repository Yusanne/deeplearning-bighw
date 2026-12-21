"""Shared query construction, label mapping and ranking for MiniLM experiments."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L

MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2"
MAX_CHARS = 3500
NO_ANSWER = "[NO_ANSWER]"


def query(question, answer=NO_ANSWER):
    return f"Question: {question}\nAnswer: {answer}"


def gold_indices(pages, row, strict_evidence):
    """QASPER stores paragraph indices. MMLongBench strict1 stores 1-based pages."""
    raw = row.get("evidence_pages") or []
    if strict_evidence:
        return [int(p) for p in raw if int(p) in pages], "strict-field"
    if L.GOLD_BASE_MODE not in ("strict1", "strict0", "dual"):
        raise ValueError(f"Unknown GOLD_BASE_MODE: {L.GOLD_BASE_MODE}")
    offsets = {"strict1": (1,), "strict0": (0,), "dual": (1, 0)}[L.GOLD_BASE_MODE]
    indices = list(dict.fromkeys(int(p)-off for p in raw for off in offsets if int(p)-off in pages))
    # Retain unscorable questions as misses, never infer gold from answer text.
    return indices, "official" if indices else "missing-official"


def hit_metrics(order, gold):
    gold = set(gold)
    return (int(bool(gold.intersection(order[:1]))), int(bool(gold.intersection(order[:5]))),
            next((1.0 / i for i, p in enumerate(order, 1) if p in gold), 0.0))


def encode_pairs(tokenizer, pairs, max_length, padding=True):
    # Keep all model inputs, including token_type_ids when the tokenizer supplies them.
    return tokenizer([(q, text[:MAX_CHARS]) for q, text in pairs], padding=padding,
                     truncation=True, max_length=max_length, return_tensors="pt")


def score_pairs(model, tokenizer, pairs, device, max_length=512, batch_size=32):
    import torch
    scores = []
    with torch.inference_mode():
        for i in range(0, len(pairs), batch_size):
            batch = encode_pairs(tokenizer, pairs[i:i + batch_size], max_length)
            logits = model(**{k: v.to(device) for k, v in batch.items()}).logits.view(-1)
            scores.extend(logits.float().cpu().tolist())
    return scores


def rank(model, tokenizer, pages, candidates, question, device, max_length=512,
         batch_size=32, answer=NO_ANSWER):
    q = query(question, answer)
    pairs = [(q, pages[p]) for p in candidates]
    scores = score_pairs(model, tokenizer, pairs, device, max_length, batch_size)
    return [p for _, p in sorted(zip(scores, candidates), key=lambda x: -x[0])]


def latest_epoch(path):
    path = Path(path)
    if path.is_dir():
        choices = [p for p in path.glob("epoch*.pt") if p.stem[5:].isdigit()]
        if not choices:
            raise FileNotFoundError(f"No epoch checkpoint in {path}")
        path = max(choices, key=lambda p: int(p.stem[5:]))
    return os.fspath(path)
