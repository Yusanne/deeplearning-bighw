#!/usr/bin/env python3
"""Generate from a label-free manifest on the historical Ascend reader stack."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from s40_gen_local_qwen_npu import SYSTEM, MAX_NEW
from workshop_common import check_ids, content_id, index, load, save, sha256, stream


def check_requests(path):
    rows = index(stream(path))
    for key, row in rows.items():
        if set(row) != {"qid", "question", "context_text"}:
            raise ValueError("Reader inputs must have exactly three fields")
        if (not row["question"].strip() or not row["context_text"].strip()
                or key != content_id(row["question"], row["context_text"])):
            raise ValueError(f"Input text or ID changed: {key}")
    return rows


def parse(text):
    """Keep the raw response. Malformed or empty answers count as failed requests."""
    value = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return "", "invalid_json"
    if not isinstance(parsed, dict):
        return "", "not_object"
    answer = parsed.get("answer")
    if isinstance(answer, bool):
        answer = "yes" if answer else "no"
    if isinstance(answer, list) and all(isinstance(x, (str, float, int)) for x in answer):
        answer = ", ".join(map(str, answer))
    if not isinstance(answer, (str, int, float)) or not str(answer).strip():
        return "", "missing_answer"
    return str(answer).strip(), None


def format_prompt(tok, row):
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": row["context_text"] + "\n\nQuestion: " + row["question"]}]
    return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)


def group_ids(tokens, batch, cap=170_000_000):
    ids = sorted(tokens, key=lambda k: len(tokens[k]["input_ids"]), reverse=True)
    group = []
    for key in ids:
        if group and (len(group) == batch or (len(group) + 1) * len(tokens[group[0]]["input_ids"])**2 > cap):
            yield group
            group = []
        group.append(key)
    if group:
        yield group


def continuation(previous, run, rows):
    """Accept only a prefix from the original run under the same reader and task."""
    old = load(previous / "generation.json")
    baseline = {k: v for k, v in run.items() if k not in
                {"min_width", "fill_last_batch", "template_special_tokens", "scripts"}}
    if (old.get("scripts", {}).get("workshop_generate.py") !=
            "ecd474dea6b1156f814975acbdbbd8a5ec2398a25fe99ebee7e38da31da2f8b2" or
            any(old["scripts"].get(k) != v for k, v in run["scripts"].items()
                if k != "workshop_generate.py") or
            {k: v for k, v in old.items() if k != "scripts"} != baseline):
        raise ValueError("Incompatible continuation source")
    pred = previous / "predictions.jsonl"
    ids = index(stream(pred))
    if not ids or ids.keys() - rows.keys() or len(ids) == len(rows):
        raise ValueError("Expected an incomplete subset of this manifest")
    return {"metadata": old, "count": len(ids), "sha256": sha256(pred)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("model_dir", type=Path)
    ap.add_argument("model_files", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--cann", required=True, help="Installed CANN version for run metadata")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--continue-from", type=Path, help="Keep every completed v1 response, including failures")
    ap.add_argument("--min-width", type=int, default=0, help="Left-pad short prompts on Ascend")
    ap.add_argument("--fill-last-batch", action="store_true")
    args = ap.parse_args()
    if args.batch < 1 or args.min_width < 0:
        ap.error("Specify a positive batch size and a nonnegative width")
    rows = check_requests(args.manifest)
    spec = load(args.model_files)
    for file, expected in spec["files"].items():
        if Path(file).name != file or sha256(args.model_dir / file) != expected:
            raise ValueError(f"Model integrity error: {file}")
    import torch
    import torch_npu
    import transformers
    import transformers.modeling_utils as modeling
    from transformers import AutoModelForCausalLM, AutoTokenizer

    args.out.mkdir(parents=True, exist_ok=True)
    dest, meta = args.out / "predictions.jsonl", args.out / "generation.json"
    run = {"requests_sha256": sha256(args.manifest), "requests": len(rows),
           "scripts": {name: sha256(Path(__file__).with_name(name)) for name in
                       ("workshop_generate.py", "s40_gen_local_qwen_npu.py", "workshop_common.py")},
           "reader": spec, "python": sys.version.split()[0], "torch": str(torch.__version__),
           "torch_npu": torch_npu.__version__, "transformers": transformers.__version__,
           "device": torch.npu.get_device_name(0), "cann": args.cann, "batch_size": args.batch, "padding": "left",
           "dtype": "bf16", "sdpa": True, "system": SYSTEM,
           "do_sample": False, "max_new_tokens": MAX_NEW, "min_width": args.min_width,
           "fill_last_batch": args.fill_last_batch, "template_special_tokens": "template_only"}
    if args.continue_from:
        run["prefix"] = continuation(args.continue_from, run, rows)
    if meta.exists() and run != load(meta):
        raise ValueError("Cannot resume with altered generator, model or requests")
    if dest.exists() and not meta.exists():
        raise ValueError("Predictions have no provenance")
    save(meta, run)
    if args.continue_from:
        if not dest.exists():
            shutil.copyfile(args.continue_from / dest.name, dest)
        with dest.open("rb") as completed, (args.continue_from / dest.name).open("rb") as partial:
            prefix = partial.read()
            if not prefix.endswith(b"\n") or completed.read(len(prefix)) != prefix:
                raise ValueError("The original responses were not preserved")
    done = index(stream(dest)) if dest.exists() and dest.stat().st_size else {}
    if done.keys() - rows.keys():
        raise ValueError("Unknown prediction IDs")
    print(f"requests={len(rows)}, completed={len(done)}", flush=True)
    if done.keys() == rows.keys():
        return

    tok = AutoTokenizer.from_pretrained(args.model_dir, padding_side="left", local_files_only=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    # Verified on the two Ascend adapters below, using a BF16 causal attention smoke test.
    if str(torch.__version__).split("+")[0] == "2.1.0" and torch_npu.__version__ in (
            "2.1.0.post17", "2.1.0.rc1", "2.1.0rc1"):
        modeling.is_torch_sdpa_available = lambda: True
    model = AutoModelForCausalLM.from_pretrained(
        args.model_dir, torch_dtype=torch.bfloat16, attn_implementation="sdpa",
        local_files_only=True).to("npu").eval()
    prompts = {k: format_prompt(tok, row) for k, row in rows.items()}
    tokens = {k: tok(prompt, truncation=False, add_special_tokens=False) for k, prompt in prompts.items()}
    if args.continue_from and any(tokens[k]["input_ids"] != tok(prompt)["input_ids"]
                                  for k, prompt in prompts.items()):
        raise ValueError("Tokenizer behavior changed since the original requests")
    longest = max(args.min_width, max(len(x["input_ids"]) for x in tokens.values()))
    if longest + MAX_NEW > model.config.max_position_embeddings:
        raise ValueError("A prompt exceeds the reader context. Refusing silent truncation.")
    stops = model.generation_config.eos_token_id
    stops = set(stops if isinstance(stops, (tuple, list)) else [stops])
    stops.add(tok.eos_token_id)
    groups = list(group_ids(tokens, args.batch))
    print(f"longest={longest}, batches={len(groups)}", flush=True)

    def infer(keys):
        padded = list(keys)
        width = max(args.min_width, max(len(tokens[k]["input_ids"]) for k in keys))
        if args.fill_last_batch and len(keys) < args.batch and width**2 * args.batch <= 170_000_000:
            padded += [keys[-1]] * (args.batch - len(keys))
        enc = tok.pad([tokens[k] for k in padded], padding="max_length",
                      max_length=width, return_tensors="pt").to("npu")
        generated = model.generate(**enc, max_new_tokens=MAX_NEW, do_sample=False,
                                   temperature=None, top_p=None, pad_token_id=tok.pad_token_id)
        return generated[:len(keys), enc["input_ids"].shape[1]:].cpu().tolist()

    def generate(keys):
        try:
            return infer(keys)
        except RuntimeError as exc:
            if "out of memory" not in str(exc).lower() or len(keys) == 1:
                raise
        torch.npu.empty_cache()
        half = len(keys) // 2
        print(f"Resizing out-of-memory batch of {len(keys)}", flush=True)
        return generate(keys[:half]) + generate(keys[half:])

    start = time.monotonic()
    failed = sum(r["failed"] for r in done.values())
    with dest.open("a", encoding="utf-8") as output, torch.inference_mode():
        for number, keys in enumerate(groups, 1):
            if all(k in done for k in keys):
                continue
            batch = generate(keys)
            if len(batch) != len(keys):
                raise ValueError("Incomplete model output for batch")
            for key, generated in zip(keys, batch):
                if key in done:
                    continue
                end = next((i + 1 for i, token in enumerate(generated) if token in stops), None)
                text = tok.decode(generated[:end], skip_special_tokens=True).strip()
                answer, reason = parse(text)
                record = {"qid": key, "gen_answer": answer, "raw": text,
                          "prompt_tokens": len(tokens[key]["input_ids"]),
                          "completion_tokens": end or len(generated), "truncated": end is None,
                          "failed": bool(reason), "error": reason}
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
                done[key] = record
                failed += int(bool(reason))
            output.flush()
            print(f"batch={number}/{len(groups)} completed={len(done)} failed={failed} "
                  f"seconds={time.monotonic()-start:.1f}", flush=True)
    check_ids(done, rows)


if __name__ == "__main__":
    main()
