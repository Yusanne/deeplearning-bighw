"""FP32 MiniLM replay shared by candidate ranking and the reader-order control."""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reranker_core import encode_pairs
from workshop_common import CFG, load, sha256

HISTORICAL = {
    "mixed": Path("models/formal_mixed/epoch2.pt"),
    "qasper_only": Path("models/formal_qasper_only/epoch2.pt")
}


def batches(tokenizer, pairs, batch_size, max_length):
    """Sort by true length. Slice right padding only, retaining all tokenizer fields."""
    if tokenizer.padding_side != "right":
        raise ValueError("This encoder requires right padding")
    import torch
    parts = [encode_pairs(tokenizer, pairs[i:i+512], max_length, padding="max_length")
             for i in range(0, len(pairs), 512)]
    fields = {k: torch.cat([part[k] for part in parts]) for k in parts[0]}
    lengths = fields["attention_mask"].sum(dim=1).tolist()
    order = sorted(range(len(pairs)), key=lengths.__getitem__)
    for i in range(0, len(order), batch_size):
        ids = order[i:i + batch_size]
        length = lengths[ids[-1]]
        yield ids, {k: v[ids, :length] for k, v in fields.items()}


def score_many(pairs, checkpoints, threads=2):
    """Pass None for zero-shot. Emit scores in input order, one model at a time."""
    import torch
    import torch_npu  # registers the NPU backend
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    if not torch.npu.is_available():
        raise RuntimeError("Workshop reranking requires Ascend")
    if not 1 <= threads <= 2:
        raise ValueError("Use at most two host threads")
    torch.npu.set_device(0)
    cfg = load(CFG)
    torch.set_num_threads(threads)
    tok = AutoTokenizer.from_pretrained(cfg["model"], revision=cfg["revision"])
    encoded = list(batches(tok, pairs, cfg["train"]["batch_size"], cfg["train"]["max_length"]))
    for name, path in checkpoints.items():
        model = AutoModelForSequenceClassification.from_pretrained(
            cfg["model"], revision=cfg["revision"]).eval()
        digest = None
        if path is not None:
            digest = sha256(path)
            model.load_state_dict(torch.load(path, weights_only=True, map_location="cpu"))
        model.to("npu")
        print(f"{name}: {len(pairs)} input pairs on {torch.npu.get_device_name(0)}", flush=True)
        values = np.full(len(pairs), np.nan)
        with torch.inference_mode():
            for ids, inputs in encoded:
                batch = {k: v.to("npu") for k, v in inputs.items()}
                values[ids] = model(**batch).logits.view(-1).float().cpu().numpy()
        if not np.isfinite(values).all():
            raise ValueError("Missing or non-finite reranker predictions")
        yield name, digest, values


def runtime():
    import torch
    import torch_npu
    import transformers
    return {"device": torch.npu.get_device_name(0), "torch": str(torch.__version__),
            "torch_npu": torch_npu.__version__, "transformers": transformers.__version__,
            "dtype": "float32", "source_sha256": sha256(Path(__file__))}


def descending(candidates, scores):
    if len(scores) != len(candidates):
        raise ValueError("Scores do not align with candidates")
    return [candidates[i] for i in np.argsort(-np.asarray(scores), kind="stable")]
