#!/usr/bin/env python
"""S40: local generation-answer runner on Ascend 910B3 (Qwen2.5-7B-Instruct).

Mirrors s6b exactly: same SYSTEM prompt, same user text format
(context + "\\n\\nQuestion: " + q), temperature 0, JSON-only answer.
Fresh output file for all rows — no mixing with earlier API runs.

Usage: python s40_gen_local_qwen_npu.py <manifest.jsonl> <out.jsonl> <model_dir> [batch]
"""
import json
import os
import sys
import time

SYSTEM = ("You are a careful document QA assistant. Read the provided document pages and answer "
          'the question. Reply with ONLY a JSON object: {"answer": "<short answer>"}; if the '
          'pages do not contain the answer, reply {"answer": "insufficient information"}.')

MAX_NEW = 1500  # matches the s6b API protocol bound (truncation-only effect)


def main(manifest_path, out_path, model_dir, batch=8):
    import torch
    import torch_npu  # noqa: F401  (registers the npu device)
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = [json.loads(l) for l in open(manifest_path, encoding="utf-8")]
    done = set()
    if os.path.exists(out_path):
        for line in open(out_path, encoding="utf-8"):
            try:
                d = json.loads(line)
                if not d.get("failed") and d.get("gen_answer"):
                    done.add(d["qid"])
            except Exception:
                pass
    todo = [m for m in rows if m["qid"] not in done]
    print(f"total={len(rows)} done={len(done)} todo={len(todo)}", flush=True)

    tok = AutoTokenizer.from_pretrained(model_dir, padding_side="left")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    # transformers gates sdpa behind torch>=2.1.1 for a CPU/GPU bug; the NPU
    # adapter (torch_npu 2.1.0) provides working fused sdpa. Force-enable it:
    # eager attention on the 910B is numerically unstable and degenerates into
    # repeated tokens on long answers. bf16 (fp32 exponent range) prevents the
    # fp16 overflow that produced NaN logits and pure "!" (token 0) output.
    import transformers.modeling_utils as _mmu
    _mmu.is_torch_sdpa_available = lambda: True
    model = AutoModelForCausalLM.from_pretrained(
        model_dir, torch_dtype=torch.bfloat16, attn_implementation="sdpa")
    model = model.to("npu").eval()

    # Sort longest-first; eager attention peak ≈ B × S_max² × heads × 6B, so a
    # group may only hold rows whose padded attention area stays bounded.
    todo.sort(key=lambda m: len(m["context_text"]), reverse=True)
    ATTN_AREA_CAP = 170_000_000  # B × S_max² (tokens); 13k² rows run alone

    def est_tok(m):
        return max(1, (len(m["context_text"]) + len(m["question"])) // 4)

    groups, cur = [], []
    for m in todo:
        s2 = est_tok(cur[0]) ** 2 if cur else est_tok(m) ** 2
        if cur and ((len(cur) + 1) * s2 > ATTN_AREA_CAP or len(cur) >= batch):
            groups.append(cur)
            cur = []
        cur.append(m)
    if cur:
        groups.append(cur)

    def answer_one(m):
        msgs = [{"role": "system", "content": SYSTEM},
                {"role": "user",
                 "content": m["context_text"] + f"\n\nQuestion: {m['question']}"}]
        text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        enc = tok(text, return_tensors="pt", truncation=True, max_length=30000).to("npu")
        out = model.generate(**enc, max_new_tokens=MAX_NEW, do_sample=False,
                             temperature=None, top_p=None, pad_token_id=tok.pad_token_id)
        generated = out[0, enc["input_ids"].shape[1]:].tolist()
        completion_tokens = len(generated)
        if tok.eos_token_id in generated:
            completion_tokens = generated.index(tok.eos_token_id) + 1
        return {
            "text": tok.decode(generated, skip_special_tokens=True).strip(),
            "prompt_tokens": int(enc["attention_mask"].sum().item()),
            "completion_tokens": completion_tokens,
        }

    def run_group(chunk):
        prompts = []
        for m in chunk:
            msgs = [{"role": "system", "content": SYSTEM},
                    {"role": "user",
                     "content": m["context_text"] + f"\n\nQuestion: {m['question']}"}]
            prompts.append(tok.apply_chat_template(msgs, tokenize=False,
                                                   add_generation_prompt=True))
        enc = tok(prompts, return_tensors="pt", padding=True, truncation=True,
                  max_length=30000).to("npu")
        out = model.generate(**enc, max_new_tokens=MAX_NEW, do_sample=False,
                             temperature=None, top_p=None, pad_token_id=tok.pad_token_id)
        new = out[:, enc["input_ids"].shape[1]:]
        records = []
        prompt_lengths = enc["attention_mask"].sum(dim=1).tolist()
        for j in range(len(chunk)):
            generated = new[j].tolist()
            completion_tokens = len(generated)
            if tok.eos_token_id in generated:
                completion_tokens = generated.index(tok.eos_token_id) + 1
            records.append({
                "text": tok.decode(generated, skip_special_tokens=True).strip(),
                "prompt_tokens": int(prompt_lengths[j]),
                "completion_tokens": completion_tokens,
            })
        return records

    def emit(m, record, out_f):
        text = record["text"]
        ans = ""
        try:
            parsed = json.loads(text.removeprefix("```json").removesuffix("```").strip())
            if isinstance(parsed, dict):
                ans = str(parsed.get("answer", "")).strip()
        except Exception:
            import re
            mm = re.search(r'["\']answer["\']\s*:\s*["\'](.*?)["\']', text, re.S)
            if mm:
                ans = mm.group(1).strip()
            else:
                # Recover the answer value when max_new_tokens cuts the JSON
                # before the closing quote (same fallback as s6b).
                mm = re.search(r'["\']answer["\']\s*:\s*["\'](.+)$', text, re.S)
                if mm:
                    ans = mm.group(1).rstrip('"\'}`\n ').strip()
        failed = not ans
        d = {"qid": m["qid"], "gen_answer": ans,
             "prompt_tokens": record["prompt_tokens"],
             "completion_tokens": record["completion_tokens"],
             "token_count_status": "tokenizer_count_including_generated_eos",
             "failed": failed,
             "error": "no_answer_extracted" if failed else None,
             "raw": text}
        out_f.write(json.dumps(d, ensure_ascii=False) + "\n")
        return not failed

    t0 = time.time()
    n_ok = n_fail = 0
    with open(out_path, "a", encoding="utf-8") as out_f, torch.no_grad():
        for gi, chunk in enumerate(groups):
            try:
                records = run_group(chunk)
                for m, record in zip(chunk, records):
                    ok = emit(m, record, out_f)
                    n_ok += int(ok)
                    n_fail += int(not ok)
            except RuntimeError as e:
                if "out of memory" not in str(e):
                    raise
                torch.npu.empty_cache()
                print(f"[group {gi+1}] OOM, falling back to row-by-row", flush=True)
                for m in chunk:
                    try:
                        record = answer_one(m)
                        ok = emit(m, record, out_f)
                    except RuntimeError as e2:
                        torch.npu.empty_cache()
                        ok = False
                        out_f.write(json.dumps(
                            {"qid": m["qid"], "gen_answer": "", "prompt_tokens": None,
                             "completion_tokens": None, "token_count_status": "unavailable_due_to_generation_error",
                             "failed": True,
                             "error": f"oom:{str(e2)[:80]}"}, ensure_ascii=False) + "\n")
                    n_ok += int(ok)
                    n_fail += int(not ok)
            print(f"[group {gi+1}/{len(groups)} rows={len(chunk)} ok={n_ok} fail={n_fail} "
                  f"{time.time()-t0:.0f}s]", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 8)
