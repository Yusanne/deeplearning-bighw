"""Shared IDs, integrity checks and I/O. Run workshop commands from project/."""
import hashlib
import json
from pathlib import Path


CFG = Path("configs/workshop_v1.json")
WORK = Path("work/workshop")
RESULTS = Path("results/workshop")
RAW = Path("results/raw")
QASPER = Path("data_splits/eval_qasper_test1241.json")
MM = Path("data_splits/eval_main80.json")


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def content_id(*parts):
    payload = json.dumps(parts, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def stream(path):
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def index(rows, field="qid"):
    by_id = {}
    for r in rows:
        if not r[field] or r[field] in by_id:
            raise ValueError(f"Empty or duplicate {field}: {r[field]}")
        by_id[r[field]] = r
    if not by_id:
        raise ValueError("Empty input")
    return by_id


def check_ids(actual, expected, label="input"):
    a, e = set(actual), set(expected)
    if a != e:
        raise ValueError(f"{label}: {len(e-a)} missing and {len(a-e)} unexpected IDs")


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def save(path, data, compact=False):
    opts = dict(separators=(",", ":")) if compact else dict(indent=2)
    write_text(path, json.dumps(data, ensure_ascii=False, allow_nan=False, **opts) + "\n")


def save_lines(path, rows):
    write_text(path, "".join(json.dumps(r, ensure_ascii=False, allow_nan=False,
                                        separators=(",", ":")) + "\n" for r in rows))


def question_id(row):
    """Never join by a question prefix. QASPER can repeat the same text in one paper."""
    return row.get("question_id") or content_id(row["doc_id"], row["question"])


def archived_id(row, dataset, split="test"):
    # Only for joining the historical rank streams. Reject collisions when indexing.
    import lib_cf
    suffix = row["question_id"] if dataset == "qasper" else lib_cf.norm(row["question"])[:40]
    return f'gen_ev::{dataset}::{split}::{row["doc_id"]}::{suffix}'
