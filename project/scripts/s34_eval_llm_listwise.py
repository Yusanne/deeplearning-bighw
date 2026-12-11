#!/usr/bin/env python3
"""S34: evaluate an LLM as a listwise evidence reranker.

The script retrieves the same RRF Top-k candidate pages used by the frozen
pipeline, presents them in a deterministic shuffled order, and asks an LLM
to return a complete ranking of candidate page IDs.  It is an additional
baseline/extension and does not modify the frozen main table.

The default backend is local Hugging Face inference, intended for the Huawei
Cloud V100 instance.  An OpenAI-compatible API backend remains available as
an explicit option, but is not required.

Usage (MMLongBench test/dev):
  GOLD_BASE_MODE=strict1 \
  python -I s34_eval_llm_listwise.py \
    data_splits/eval_main80.json data/pages results/raw/llm_listwise_mm \
    --backend local --local-model Qwen/Qwen2.5-7B-Instruct \
    --answer-slot none --device cuda --workers 1

Usage (QASPER expanded test):
  python -I s34_eval_llm_listwise.py \
    data_splits/eval_qasper_test1241.json data/qasper_pages \
    results/raw/llm_listwise_qasper_test1241 \
    --backend local --local-model Qwen/Qwen2.5-7B-Instruct \
    --answer-slot none --device cuda --workers 1

The JSONL cache is resumable.  Use a new output directory when changing the
prompt, model, candidate count, or answer-slot protocol.
"""
import argparse
import hashlib
import json
import os
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import httpx

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_cf as L


DEFAULT_TOPK = 20
DEFAULT_MAX_CHARS = 1500
DEFAULT_SEED = 2024201433
_WRITE_LOCK = threading.Lock()


def eval_qid(eval_path, split, row):
    """Use the same stable IDs as the existing evaluators."""
    is_qasper = "qasper" in os.path.basename(eval_path).lower()
    if is_qasper or row.get("question_id"):
        return f"gen_ev::qasper::{split}::{row['doc_id']}::{row['question_id']}"
    return f"gen_ev::mm::{split}::{row['doc_id']}::{L.norm(row['question'])[:40]}"


def hit_metrics(order, gold):
    hit1 = int(any(p in gold for p in order[:1]))
    hit5 = int(any(p in gold for p in order[:5]))
    mrr = next((1.0 / i for i, p in enumerate(order, 1) if p in gold), 0.0)
    return hit1, hit5, mrr


def load_generated(path):
    if not path:
        return {}
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not row.get("failed") and row.get("gen_answer"):
                out[row["qid"]] = str(row["gen_answer"])
    return out


def prompt_for(question, answer, presented, max_chars):
    blocks = []
    for page_id, text in presented:
        clean = re.sub(r"\s+", " ", str(text)).strip()[:max_chars]
        blocks.append(f"<candidate id=\"{page_id}\">{clean}</candidate>")
    return (
        "Rank evidence candidates for a document question. "
        "Return only a JSON object of the form "
        '{"ranking":[id1,id2,...]}. The list must contain every candidate ID '
        "exactly once, ordered from most useful to least useful. Do not answer "
        "the question, explain the ranking, or use information outside the "
        "candidate texts. A candidate is useful when it directly supports the "
        "answer or contains the information needed to answer the question.\n\n"
        f"Question: {question}\n"
        f"Answer slot: {answer}\n\n"
        "Candidates (the presentation order is randomized; do not treat it as "
        "a relevance ranking):\n" + "\n".join(blocks)
    )


def call_llm(base, key, model, user_text, retries):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": (
                "You are a careful listwise evidence reranker. Follow the output "
                "schema exactly and do not produce any prose."
            )},
            {"role": "user", "content": user_text},
        ],
        "temperature": 0,
        "max_tokens": 256,
    }
    headers = {"Authorization": f"Bearer {key}",
               "Content-Type": "application/json"}
    last_error = ""
    for attempt in range(retries):
        try:
            response = httpx.post(
                f"{base.rstrip('/')}/chat/completions",
                json=payload,
                headers=headers,
                timeout=180,
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"].get("content", "")
            return content, data.get("usage", {}) or {}, ""
        except Exception as exc:  # retry transient API and parse transport errors
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt + 1 < retries:
                time.sleep(2 * (attempt + 1))
    return "", {}, last_error


def load_local_backend(model_name, device_name):
    """Load a causal LM directly on the Huawei Cloud GPU instance."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = torch.device(device_name)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("--device cuda was requested, but CUDA is unavailable")
    dtype = torch.float16 if device.type == "cuda" else torch.float32
    tokenizer = AutoTokenizer.from_pretrained(model_name, use_fast=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=dtype,
        low_cpu_mem_usage=True,
    )
    model.to(device)
    model.eval()
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    return {"kind": "local", "tokenizer": tokenizer, "model": model,
            "device": device}


def call_local(backend, user_text, max_input_tokens, max_new_tokens=256):
    import torch

    tokenizer = backend["tokenizer"]
    model = backend["model"]
    device = backend["device"]
    messages = [
        {"role": "system", "content": (
            "You are a careful listwise evidence reranker. Follow the output "
            "schema exactly and do not produce any prose."
        )},
        {"role": "user", "content": user_text},
    ]
    if hasattr(tokenizer, "apply_chat_template"):
        rendered = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True)
    else:
        rendered = "System: " + messages[0]["content"] + "\nUser: " + user_text + "\nAssistant:"
    inputs = tokenizer(
        rendered,
        return_tensors="pt",
        truncation=True,
        max_length=max_input_tokens,
    )
    inputs = {k: v.to(device) for k, v in inputs.items()}
    with torch.inference_mode():
        output = model.generate(
            **inputs,
            do_sample=False,
            max_new_tokens=max_new_tokens,
            pad_token_id=tokenizer.pad_token_id,
        )
    new_tokens = output[0, inputs["input_ids"].shape[1]:]
    text = tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
    return text, {
        "prompt_tokens": int(inputs["input_ids"].shape[1]),
        "completion_tokens": int(new_tokens.shape[0]),
    }, ""


def call_backend(args, runtime, user_text):
    if runtime["kind"] == "local":
        return call_local(runtime, user_text, args.max_input_tokens)
    return call_llm(args.base_url, runtime["key"], args.model,
                    user_text, args.retries)


def parse_ranking(raw, candidate_ids):
    """Parse strict JSON while tolerating a single markdown code fence."""
    text = (raw or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text,
                      flags=re.IGNORECASE | re.DOTALL).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return [], "json_parse_error"
    ranking = data.get("ranking") if isinstance(data, dict) else None
    if not isinstance(ranking, list):
        return [], "missing_ranking"
    allowed = set(candidate_ids)
    cleaned = []
    for item in ranking:
        try:
            page_id = int(item)
        except (TypeError, ValueError):
            continue
        if page_id in allowed and page_id not in cleaned:
            cleaned.append(page_id)
    if not cleaned:
        return [], "empty_ranking"
    if len(cleaned) != len(candidate_ids):
        return cleaned, "incomplete_ranking"
    return cleaned, "ok"


def make_tasks(args, eval_data, generated):
    dataset = "qasper" if "qasper" in os.path.basename(args.eval_path).lower() else "mmlongbench_doc"
    tasks = []
    skipped = {"missing_pages": 0, "empty_corpus": 0, "empty_gold": 0}
    for split in ("dev", "test"):
        questions = eval_data.get(split) or eval_data.get("questions") or []
        if args.max_questions:
            questions = questions[:args.max_questions]
        for row in questions:
            pages = L.load_pages(args.pages_dir, row["doc_id"])
            if pages is None:
                skipped["missing_pages"] += 1
                continue
            if not L.corpus_pages(pages):
                skipped["empty_corpus"] += 1
                continue
            if eval_data.get("strict_evidence"):
                gold = [int(p) for p in row.get("evidence_pages", []) if int(p) in pages]
                gold_src = "strict-field"
            else:
                gold, gold_src = L.gold_pages_by_answer(
                    pages, row.get("answer", ""), row.get("evidence_pages", []))
            if not gold:
                skipped["empty_gold"] += 1
            _, _, rrf = L.retrieve(pages, row["question"])
            candidates = rrf[:args.topk]
            if not candidates:
                continue
            qid = eval_qid(args.eval_path, split, row)
            answer = "[NO_ANSWER]"
            answer_source = "none"
            if args.answer_slot == "gen":
                answer = generated.get(qid, "[NO_ANSWER]")
                answer_source = "gen" if qid in generated else "missing->none"
            # Shuffle only the prompt order.  Metrics always use the parsed IDs
            # and the original RRF tail, so page IDs are not position labels.
            presented_ids = list(candidates)
            digest = hashlib.sha256(qid.encode("utf-8")).digest()
            q_seed = int.from_bytes(digest[:4], "big")
            random.Random(args.seed ^ q_seed).shuffle(presented_ids)
            tasks.append({
                "split": split,
                "qid": qid,
                "question": row["question"],
                "answer": answer,
                "answer_source": answer_source,
                "gold": gold,
                "gold_src": gold_src,
                "rrf_order": candidates,
                "presented_order": presented_ids,
                "page_text": {str(p): pages[p] for p in candidates},
            })
        if "questions" in eval_data and "dev" not in eval_data:
            break
    return tasks, skipped, dataset


def run_one(args, task, runtime):
    presented = [(p, task["page_text"][str(p)]) for p in task["presented_order"]]
    user_text = prompt_for(task["question"], task["answer"], presented,
                           args.max_chars)
    raw, usage, error = call_backend(args, runtime, user_text)
    candidate_ids = task["rrf_order"]
    ranking, parse_status = parse_ranking(raw, candidate_ids)
    fallback = False
    if not ranking:
        ranking = list(candidate_ids)
        fallback = True
    else:
        # Missing IDs are appended in RRF order.  This keeps the failure
        # visible while preventing an invalid response from changing n.
        ranking += [p for p in candidate_ids if p not in ranking]
        fallback = parse_status != "ok"
    listwise_metrics = hit_metrics(ranking, task["gold"])
    rrf_metrics = hit_metrics(task["rrf_order"], task["gold"])
    return {
        "split": task["split"],
        "qid": task["qid"],
        "gold": task["gold"],
        "gold_src": task["gold_src"],
        "question": task["question"],
        "answer_slot": args.answer_slot,
        "answer_source": task["answer_source"],
        "rrf_order": candidate_ids,
        "presented_order": task["presented_order"],
        "listwise_order": ranking,
        # Keep the same per-row schema as s17/s18 so s19 can produce paired
        # confidence intervals against the RRF candidate order.
        "metrics": {"rrf": rrf_metrics, "llm_listwise": listwise_metrics},
        "parse_status": parse_status,
        "fallback_to_rrf": fallback,
        "api_error": error,
        "raw_response": raw,
        "usage": usage,
    }


def aggregate(rows):
    metrics = {}
    for split in sorted({r["split"] for r in rows}):
        subset = [r for r in rows if r["split"] == split]
        vals = [r["metrics"]["llm_listwise"] for r in subset]
        metrics[split] = {
            "llm_listwise": {
                "hit1": round(sum(v[0] for v in vals) / max(len(vals), 1), 3),
                "hit5": round(sum(v[1] for v in vals) / max(len(vals), 1), 3),
                "mrr": round(sum(v[2] for v in vals) / max(len(vals), 1), 3),
                "n": len(vals),
            },
            "parse_ok_n": sum(r["parse_status"] == "ok" for r in subset),
            "fallback_n": sum(r["fallback_to_rrf"] for r in subset),
            "api_error_n": sum(bool(r["api_error"]) for r in subset),
        }
    return metrics


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eval_path")
    ap.add_argument("pages_dir")
    ap.add_argument("outdir")
    ap.add_argument("--answer-slot", choices=("none", "gen"), default="none")
    ap.add_argument("--answers", default="", help="gen_answers_eval.jsonl for --answer-slot gen")
    ap.add_argument("--backend", choices=("local", "api"), default="local")
    ap.add_argument("--model", default=os.environ.get("OPENAI_MODEL", "qwen-plus"),
                    help="API backend model name")
    ap.add_argument("--local-model", default="Qwen/Qwen2.5-7B-Instruct",
                    help="Hugging Face causal LM for the local backend")
    ap.add_argument("--device", default="cuda",
                    help="local backend device, e.g. cuda or cpu")
    ap.add_argument("--max-input-tokens", type=int, default=8192)
    ap.add_argument("--base-url", default=os.environ.get(
        "OPENAI_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"))
    ap.add_argument("--topk", type=int, default=DEFAULT_TOPK)
    ap.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--max-questions", type=int, default=0)
    args = ap.parse_args()

    if args.backend == "api":
        # DashScope commonly names the compatible-mode credential
        # DASHSCOPE_API_KEY; support both names without writing either value out.
        key = os.environ.get("OPENAI_API_KEY") or os.environ.get("DASHSCOPE_API_KEY")
        if not key:
            raise SystemExit("OPENAI_API_KEY/DASHSCOPE_API_KEY is not set; no API call was made")
        runtime = {"kind": "api", "key": key}
        resolved_model = args.model
    else:
        print(f"loading local model: {args.local_model} on {args.device}", flush=True)
        runtime = load_local_backend(args.local_model, args.device)
        resolved_model = args.local_model
        if args.workers != 1:
            print("local backend uses one worker to avoid concurrent GPU generation", flush=True)
            args.workers = 1
    os.makedirs(args.outdir, exist_ok=True)
    cache_path = os.path.join(args.outdir, "rows.jsonl")
    summary_path = os.path.join(args.outdir, "llm_listwise_rerank.json")
    done = {}
    if os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                    done[row["qid"]] = row
                except (json.JSONDecodeError, KeyError):
                    continue

    eval_data = json.load(open(args.eval_path, encoding="utf-8"))
    generated = load_generated(args.answers)
    tasks, skipped, dataset = make_tasks(args, eval_data, generated)
    todo = [t for t in tasks if t["qid"] not in done]
    print(f"dataset={dataset} total={len(tasks)} cached={len(tasks)-len(todo)} todo={len(todo)}",
          flush=True)

    def work(task):
        return run_one(args, task, runtime)

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = [pool.submit(work, t) for t in todo]
        for idx, future in enumerate(as_completed(futures), 1):
            row = future.result()
            done[row["qid"]] = row
            with _WRITE_LOCK:
                with open(cache_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
            if idx % 10 == 0 or idx == len(todo):
                print(f"completed={idx}/{len(todo)}", flush=True)

    rows = [done[t["qid"]] for t in tasks if t["qid"] in done]
    result = {
        "method": "llm_listwise_rerank",
        "backend": args.backend,
        "model": resolved_model,
        "dataset": dataset,
        "eval_path": args.eval_path,
        "pages_dir": args.pages_dir,
        "answer_slot": args.answer_slot,
        "gold_base_mode": L.GOLD_BASE_MODE,
        "candidate_source": "RRF(BM25+TF-IDF)",
        "candidate_topk": args.topk,
        "page_max_chars": args.max_chars,
        "max_input_tokens": args.max_input_tokens,
        "temperature": 0,
        "prompt_order": "deterministically shuffled per qid",
        "metrics": aggregate(rows),
        "skipped": skipped,
        "rows": rows,
        "note": "Additional LLM listwise baseline; not merged into the frozen main table.",
    }
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps({"model": args.model, "metrics": result["metrics"],
                      "skipped": skipped}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
