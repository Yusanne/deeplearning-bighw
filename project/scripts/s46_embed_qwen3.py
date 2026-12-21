#!/usr/bin/env python3
"""Full-document Qwen3 embedding and BM25 fusion with a resumable local vector cache.

Run from project/ with IAH_API_KEY in the environment. Use --offline to forbid requests.
Only test questions and passage text are submitted. No labels or answer slots are sent.
"""
import argparse
from collections import defaultdict
from contextlib import closing, contextmanager
import os
from pathlib import Path
import sqlite3
import ssl
import sys
import time

import httpx
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L
from reranker_core import gold_indices
from workshop_common import (CFG, MM, QASPER, RESULTS, WORK, content_id, index, load,
                             question_id, save, sha256)

DENSE = Path("configs/dense_v1.json")
DEFAULT_URL = "https://llm.ruciah.com/v1"


@contextmanager
def open_cache(path, offline):
    """Read-only replay must neither initialize a missing cache nor change its schema."""
    if offline:
        if not path.is_file():
            raise FileNotFoundError(f"Missing offline embedding cache: {path}")
        database = path.resolve().as_uri() + "?mode=ro"
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        database = path
    with closing(sqlite3.connect(database, uri=offline)) as db:
        if not offline:
            db.execute("CREATE TABLE IF NOT EXISTS embeddings (k TEXT PRIMARY KEY, v BLOB NOT NULL)")
        yield db


def validate(data, count, dims):
    """The provider may return rows in any order. Fail closed on partial responses."""
    output = np.empty((count, dims), dtype="<f4")
    seen = set()
    for row in data:
        i = row["index"]
        if type(i) is not int or not 0 <= i < count or i in seen:
            raise ValueError("Duplicate or invalid embedding index")
        vector = np.asarray(row["embedding"], dtype=np.float64)
        if vector.shape != (dims,) or not np.isfinite(vector).all():
            raise ValueError("Incorrect shape or non-finite embedding")
        norm = np.linalg.norm(vector)
        if not np.isfinite(norm) or norm <= 0:
            raise ValueError("Invalid embedding norm")
        output[i] = vector / norm
        seen.add(i)
    if len(seen) != count:
        raise ValueError("Incomplete embedding response")
    return output


def request(client, url, cfg, texts):
    for attempt in range(5):
        try:
            r = client.post(url + "/embeddings", json={"model": cfg["model"], "input": texts})
            if r.status_code in (400, 413, 422) and len(texts) > 1:
                k = len(texts) // 2
                return np.vstack([request(client, url, cfg, texts[:k]),
                                  request(client, url, cfg, texts[k:])])
            if r.status_code in (408, 429) or r.status_code >= 500:
                reason = f"HTTP {r.status_code}"
            elif not r.is_success:
                raise RuntimeError(f"Embedding request rejected (HTTP {r.status_code})")
            else:
                return validate(r.json()["data"], len(texts), cfg["dimensions"])
        except httpx.TransportError as exc:
            reason = type(exc).__name__
        if attempt == 4:
            raise RuntimeError(f"Embedding service unavailable ({reason}). Resume from cache.")
        print(f"Retry {attempt + 1}: {reason}", flush=True)
        time.sleep(2 ** (attempt + 1))


def vectors(db, client, url, cfg, texts, batch):
    keys = [content_id(url, cfg["model"], cfg["dimensions"], x) for x in texts]
    by_key = dict(zip(keys, texts))
    found, todo = {}, []
    for k in by_key:
        saved = db.execute("SELECT v FROM embeddings WHERE k=?", (k,)).fetchone()
        if saved:
            value = np.frombuffer(saved[0], dtype="<f4")
            if value.shape != (cfg["dimensions"],) or not np.isclose(np.linalg.norm(value), 1.0):
                raise ValueError("Invalid cached vector")
            found[k] = value
        else:
            todo.append(k)
    if todo and client is None:
        raise ValueError(f"Offline cache is missing {len(todo)} vectors in this document")
    for i in range(0, len(todo), batch):
        group = todo[i:i + batch]
        matrix = request(client, url, cfg, [by_key[k] for k in group])
        with db:
            for key, vec in zip(group, matrix):
                db.execute("INSERT OR IGNORE INTO embeddings VALUES (?, ?)", (key, vec.tobytes()))
                found[key] = vec
    return np.stack([found[k] for k in keys])


def run(ds, db, client, url, cfg, batch, out, *, ranker=None, decimals=None):
    stable = ranker is not None
    if stable != (decimals is not None):
        raise ValueError("Stable dense and sparse ranking must be selected together")
    qa = ds == "qasper"
    path, folder = (QASPER, "data/qasper_pages") if qa else (MM, "data/pages")
    rows, groups, skipped, inputs = [], defaultdict(list), [], {}
    for row in load(path)["test"]:
        groups[row["doc_id"]].append(row)
    for n, (doc, questions) in enumerate(groups.items(), 1):
        pages = L.load_pages(folder, doc)
        corpus = L.corpus_pages(pages, cfg["min_chars"]) if pages else []
        if not corpus:
            skipped.extend(question_id(r) for r in questions)
            continue
        texts = [cfg["passage_prefix"] + pages[p][:cfg["max_chars"]] for p in corpus]
        queries = [cfg["query_format"].format(question=r["question"]) for r in questions]
        inputs[doc] = content_id(corpus, texts, queries)
        vecs = vectors(db, client, url, cfg, texts + queries, batch)
        if stable:
            scores = np.einsum("ik,jk->ij", vecs[len(corpus):], vecs[:len(corpus)],
                               dtype=np.float64, optimize=False)
        else:
            scores = vecs[len(corpus):] @ vecs[:len(corpus)].T
        for q, sims in zip(questions, scores):
            if stable:
                dense = [p for _, p in sorted(zip(sims, corpus),
                         key=lambda pair: (-round(float(pair[0]), decimals), pair[1]))]
            else:
                dense = [corpus[i] for i in np.argsort(-sims, kind="stable")]
            bm25, _, _ = (ranker or L.retrieve)(pages, q["question"])
            hybrid = L.rrf_fuse([bm25, dense], cfg["rrf_k0"])
            gold, _ = gold_indices(pages, q, qa)
            rows.append({"qid": question_id(q), "doc": doc, "gold": gold,
                         "qwen_dense": dense[:cfg["top_k"]], "qwen_hybrid": hybrid[:cfg["top_k"]]})
        if n % 5 == 0 or n == len(groups):
            print(f"{ds} docs={n}/{len(groups)}, scored={len(rows)}, excluded={len(skipped)}", flush=True)
    index(rows)
    if len(rows) != load(CFG)["retrieval"]["sets"][ds]:
        raise ValueError(f"Incomplete {ds} data, found {len(rows)} eligible questions")
    result = {"spec_sha256": sha256(DENSE), "split_sha256": sha256(path),
          "inputs_sha256": content_id(inputs), "deployment": cfg["model"],
          "revision": None, "excluded": skipped, "rows": rows}
    if stable:
        result["numeric_policy"] = {"precision": "float64", "decimals": decimals, "tie": "ascending_unit"}
    save(out / f"{ds}_dense.json", result, compact=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dataset", nargs="+", choices=["mm", "qasper"], default=["mm", "qasper"])
    ap.add_argument("--batch", type=int, default=24)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--cache", type=Path, default=WORK / "qwen3.sqlite")
    ap.add_argument("--out", type=Path, default=RESULTS / "retrieval")
    args = ap.parse_args()
    if args.batch < 1 or L.GOLD_BASE_MODE != "strict1":
        ap.error("Positive batch and GOLD_BASE_MODE=strict1 required")
    base = os.getenv("IAH_BASE_URL", DEFAULT_URL).rstrip("/")
    if base != DEFAULT_URL:
        ap.error("Unexpected IAH_BASE_URL. Use the configured IAH service.")
    client = None
    cfg = load(DENSE)
    if not args.offline:
        token = os.environ.get("IAH_API_KEY")
        if not token:
            ap.error("Set IAH_API_KEY or specify --offline")
        context = ssl.create_default_context()
        bundle = Path.home() / ".config/iah/ca-bundle.crt"
        if bundle.exists():
            context.load_verify_locations(cafile=str(bundle))
        client = httpx.Client(headers={"Authorization": f"Bearer {token}"},
                              timeout=120, verify=context, follow_redirects=False)
    try:
        with open_cache(args.cache, args.offline) as db:
            for ds in args.dataset:
                run(ds, db, client, base, cfg, args.batch, args.out)
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    main()
