#!/usr/bin/env python
"""S36: score answer-quality runs — fixed or expanded paired manifests.

Scoring per answer_format:
  Str   normalized exact match; containment (either direction) = lenient hit
  Int   first integer == gold
  Float first float within 0.5% relative
  List  normalized element sets equal
Behavior tiers: empty / literal_refusal / substantive_abstain / answered.

Usage: python -I s36_score_answer_quality.py <aq_manifest> <aq_answers> <outdir>
"""
import json
import os
import re
import sys
from collections import defaultdict

PUNCT = re.compile(r"[%$€£'\"\s(),.:;!?]+")
NUM = re.compile(r"-?\d+(?:\.\d+)?")
ABSTAIN = re.compile(
    r"insufficient|do(es)? not (provide|contain|mention)|cannot be (answered|determined)|"
    r"no (information|mention|data)|not described|not specified", re.I)


def norm(s):
    return PUNCT.sub("", str(s)).lower()


def parse_list(s):
    items = re.findall(r'"([^"]*)"', str(s)) or re.findall(r"'([^']*)'", str(s))
    if not items:
        items = NUM.findall(str(s))
    return sorted(norm(x) for x in items)


def extract_answer(raw):
    """Accept plain answers and JSON strings emitted by different providers."""
    if isinstance(raw, dict):
        return str(raw.get("answer", "")).strip()
    text = str(raw or "").strip()
    if text.startswith("```"):
        text = text.replace("```json", "", 1).replace("```", "", 1).strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict) and "answer" in parsed:
            return str(parsed["answer"]).strip()
    except (TypeError, json.JSONDecodeError):
        pass
    match = re.search(r'["\']answer["\']\s*:\s*["\'](.*?)["\']', text, re.S)
    return match.group(1).strip() if match else text


def tier_of(a):
    a = (a or "").strip()
    if not a:
        return "empty"
    low = a.lower()
    if "insufficient" in low:
        return "literal_refusal"
    if ABSTAIN.search(low):
        return "substantive_abstain"
    return "answered"


def score(gold, fmt, out):
    a = (out or "").strip()
    low = a.lower()
    g = norm(gold)
    em = int(norm(a) == g and bool(g))
    hit_len = int((g in norm(a) or (norm(a) in g and len(norm(a)) >= max(3, len(g) - 4))) and bool(g))
    fl = fmt.lower()
    if fl == "int":
        na = NUM.findall(a.replace(",", ""))
        ok = bool(na) and int(float(na[0])) == int(float(g))
        return max(ok, hit_len), em
    if fl == "float":
        na = NUM.findall(a.replace(",", ""))
        ok = bool(na) and abs(float(na[0]) - float(g)) <= max(0.01, abs(float(g)) * 0.005)
        return max(ok, hit_len), em
    if fl == "list":
        return int(parse_list(a) == parse_list(gold)), em
    return max(hit_len, em), em


def load_gold_by_key():
    """doc_id + 归一化问题前缀 → (gold_answer, answer_format)；键与 s35 manifest 一致。"""
    out = {}
    ev_mm = json.load(open("data_splits/eval_main80.json", encoding="utf-8"))["test"]
    ev_q = json.load(open("data_splits/eval_qasper40.json", encoding="utf-8"))["test"]
    for ds, ev in (("mm", ev_mm), ("qasper", ev_q)):
        for r in ev:
            key = f"{ds}::{r['doc_id']}::{norm(r['question'])[:40]}"
            out[key] = (r["answer"], str(r.get("answer_format", "Str")))
    return out


def main(manifest_path, answers_path, outdir):
    os.makedirs(outdir, exist_ok=True)
    manifest = {}
    for line in open(manifest_path, encoding="utf-8"):
        m = json.loads(line)
        manifest[m["qid"]] = m
    answers = {}
    for line in open(answers_path, encoding="utf-8"):
        d = json.loads(line)
        answers[d["qid"]] = {
            "answer": extract_answer(d.get("gen_answer")),
            "failed": bool(d.get("failed")),
            "error": d.get("error"),
        }

    gold = load_gold_by_key()
    stats = defaultdict(lambda: defaultdict(int))
    strat = defaultdict(lambda: defaultdict(int))
    for qid, m in manifest.items():
        st = stats[(m["dataset"], m["config"])]
        sst = strat[(m["dataset"], m["config"], str(m.get("stratum", "-")))] \
            if m.get("stratum") is not None else None
        if sst is not None:
            sst["requested"] += 1
        st["requested"] += 1
        record = answers.get(qid)
        if not record or record["failed"] or not record["answer"]:
            st["failed"] += 1
            continue
        st["valid"] += 1
        if sst is not None:
            sst["valid"] += 1
        a = record["answer"]
        # qid 形如 aq::<config>::<ds>::<doc>::<问题前缀/ID>
        doc = qid.split("::")[3]
        key = f'{m["dataset"]}::{doc}::{norm(m["question"])[:40]}'
        # Expanded manifests carry scoring metadata explicitly.  Fixed legacy
        # manifests do not, so retain the old dataset lookup as a fallback.
        if m.get("answer") not in (None, ""):
            g = m["answer"]
            fmt = str(m.get("answer_format", "Str"))
        else:
            g, fmt = gold.get(key, (None, "Str"))
        tier = tier_of(a)
        if tier == "empty":
            st["failed"] += 1
            st["valid"] -= 1
            if sst is not None:
                sst["valid"] -= 1
            continue
        if tier == "literal_refusal":
            st["literal"] += 1
            if sst is not None:
                sst["literal"] += 1
            continue
        if tier == "substantive_abstain":
            st["sub"] += 1
            # 实质弃答也算未作答，不给正确性分
            if sst is not None:
                sst["sub"] += 1
            continue
        st["n_ans"] += 1
        h, e = score(g, fmt, a)
        st["ans_em"] += e
        st["ans_len"] += h
        if sst is not None:
            sst["n_ans"] += 1
            sst["ans_em"] += e
            sst["ans_len"] += h

    lines = ["# 答案质量统一表（strict1 gold；统一生成模型，温度 0）", "",
             "| 数据集 | 检索配置 | 请求 n | 有效 n | 覆盖率 | 作答率 | 实质弃答率 | 字面拒答率 | 已答 EM | 已答宽松命中 |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    csv_rows = [["dataset", "config", "requested_n", "valid_n", "coverage", "answer_rate",
                 "substantive_refusal_rate", "literal_refusal_rate", "ans_em", "ans_lenient"]]
    for (ds, cfg), st in sorted(stats.items()):
        requested = st["requested"]
        n = st["valid"]
        ans_n = st.get("n_ans", 0)
        rate = lambda k: round(st[k] / max(n, 1), 3)
        coverage = n / max(requested, 1)
        ans_em = round(st.get("ans_em", 0) / max(ans_n, 1), 3)
        ans_len = round(st.get("ans_len", 0) / max(ans_n, 1), 3)
        lines.append(f"| {ds} | {cfg} | {requested} | {n} | {coverage:.3f} | "
                     f"{ans_n/max(n, 1):.3f} | {rate('sub'):.3f} | "
                     f"{rate('literal'):.3f} | {ans_em:.3f} | {ans_len:.3f} |")
        csv_rows.append([ds, cfg, requested, n, f"{coverage:.4f}",
                         f"{ans_n/max(n, 1):.4f}", f"{rate('sub'):.4f}",
                         f"{rate('literal'):.4f}", f"{ans_em:.4f}", f"{ans_len:.4f}"])
    md = "\n".join(lines) + "\n"
    open(os.path.join(outdir, "answer_quality.md"), "w", encoding="utf-8").write(md)
    with open(os.path.join(outdir, "answer_quality.csv"), "w", encoding="utf-8") as f:
        for r in csv_rows:
            f.write(",".join(map(str, r)) + "\n")
    if strat:
        with open(os.path.join(outdir, "answer_quality_by_stratum.csv"), "w",
                  encoding="utf-8") as f:
            f.write("dataset,config,stratum,requested,valid,answer_rate,"
                    "sub_rate,literal_rate,ans_em,ans_lenient\n")
            for (ds, cfg, st_name), s in sorted(strat.items()):
                n = s["valid"]
                ans_n = s.get("n_ans", 0)
                rate = lambda k: round(s.get(k, 0) / max(n, 1), 4)
                f.write(f"{ds},{cfg},{st_name},{s['requested']},{n},"
                        f"{ans_n/max(n,1):.4f},{rate('sub'):.4f},{rate('literal'):.4f},"
                        f"{s.get('ans_em',0)/max(ans_n,1):.4f},"
                        f"{s.get('ans_len',0)/max(ans_n,1):.4f}\n")
    print(md)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "results/tables")
