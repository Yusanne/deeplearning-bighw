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
import argparse
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PUNCT = re.compile(r"[^\w]+", re.UNICODE)
NUM = re.compile(r"-?\d+(?:\.\d+)?")
from answer_labels import classify_answer


def norm(s):
    """Legacy normalization for stable question keys."""
    return re.sub(r"[%$€£'\"\s(),.:;!?]+", "", str(s)).lower()


def norm_answer(s):
    """Normalize text while preserving decimal points and token boundaries."""
    text = ("" if s is None else str(s)).lower()
    text = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", text)
    text = re.sub(r"(?<=\d)\.(?=\d)", " decimalpoint ", text)
    return " ".join(PUNCT.sub(" ", text).split())


def parse_list(s):
    items = re.findall(r'"([^"]*)"', str(s)) or re.findall(r"'([^']*)'", str(s))
    if not items:
        items = NUM.findall(str(s))
    return sorted(norm_answer(x) for x in items)


def extract_answer(raw):
    """Accept plain answers and JSON strings emitted by different providers."""
    if isinstance(raw, dict):
        return str(raw.get("answer", "")).strip()
    text = "" if raw is None else str(raw).strip()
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
    category = classify_answer(a)
    if category == "concrete_nonrefusal_output":
        return "answered"
    if category == "substantive_refusal":
        return "substantive_abstain"
    return category


def _first_number(value):
    cleaned = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", "" if value is None else str(value))
    values = NUM.findall(cleaned)
    return float(values[0]) if values else None


def score(gold, fmt, out, single_integer=False):
    a = "" if out is None else str(out).strip()
    g = norm_answer(gold)
    na = norm_answer(a)
    em = int(na == g and bool(g))
    fl = fmt.lower()
    if em and _first_number(a) != _first_number(gold) and (
            fl in ("int", "float") or re.fullmatch(r"\s*-?\d+(?:\.\d+)?\s*", str(gold))):
        em = 0  # punctuation normalization alone can hide a sign change
    if fl == "int":
        actual, expected = _first_number(a), _first_number(gold)
        cleaned = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", a)
        ok = (actual is not None and expected is not None and (not single_integer or len(NUM.findall(cleaned)) == 1)
              and expected.is_integer() and actual == expected)
        return int(ok), em
    if fl == "float":
        actual, expected = _first_number(a), _first_number(gold)
        ok = (actual is not None and expected is not None
              and abs(actual - expected) <= max(0.01, abs(expected) * 0.005))
        return int(ok), em
    if fl == "list":
        expected = parse_list(gold)
        return int(bool(expected) and parse_list(a) == expected), em
    # Numeric-only answers use a numeric comparison, never substring matching
    # (e.g. 3 must not match 13, and 1.9 must not match 19).
    gold_num = _first_number(gold) if re.fullmatch(r"\s*-?\d+(?:\.\d+)?\s*", str(gold)) else None
    if gold_num is not None:
        answer_nums = NUM.findall(re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", a))
        return int(len(answer_nums) == 1 and float(answer_nums[0]) == gold_num), em
    # Lenient text hit requires token/phrase boundaries. Very short answers
    # are exact-match only because words such as "yes" often occur in
    # contradictory sentences.
    tokens = g.split()
    answer_tokens = na.split()
    phrase_hit = False
    if g and (len(tokens) >= 2 or len(g) >= 5) and len(tokens) <= len(answer_tokens):
        phrase_hit = any(answer_tokens[i:i + len(tokens)] == tokens
                         for i in range(len(answer_tokens) - len(tokens) + 1))
    return int(bool(em or phrase_hit)), em


def load_gold_by_key():
    """doc_id + 归一化问题前缀 → (gold_answer, answer_format)；键与 s35 manifest 一致。"""
    out = {}
    splits = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data_splits")
    ev_mm = json.load(open(os.path.join(splits, "eval_main80.json"), encoding="utf-8"))["test"]
    ev_q = json.load(open(os.path.join(splits, "eval_qasper40.json"), encoding="utf-8"))["test"]
    for ds, ev in (("mm", ev_mm), ("qasper", ev_q)):
        for r in ev:
            key = f"{ds}::{r['doc_id']}::{norm(r['question'])[:40]}"
            out[key] = (r["answer"], str(r.get("answer_format", "Str")))
    return out


def main(manifest_path, answers_path, outdir, single_integer=False):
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
        h, e = score(g, fmt, a, single_integer=single_integer)
        st["ans_em"] += e
        st["ans_len"] += h
        st["all_request_em"] += e
        st["all_request_len"] += h
        if sst is not None:
            sst["n_ans"] += 1
            sst["ans_em"] += e
            sst["ans_len"] += h
            sst["all_request_em"] += e
            sst["all_request_len"] += h

    lines = ["# 答案质量统一表（strict1 gold；统一生成模型，温度 0）", "",
             "修正版评分。已答指标以作答题为分母；全请求指标将拒答、空输出和生成失败计为错误。", "",
             "| 数据集 | 检索配置 | 请求 n | 有效 n | 覆盖率 | 作答率 | 实质弃答率 | 字面拒答率 | 已答 EM | 已答宽松命中 | 全请求 EM | 全请求宽松命中 |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    csv_rows = [["dataset", "config", "requested_n", "valid_n", "coverage", "answer_rate",
                 "substantive_refusal_rate", "literal_refusal_rate", "answered_em", "answered_lenient",
                 "all_request_em", "all_request_lenient"]]
    for (ds, cfg), st in sorted(stats.items()):
        requested = st["requested"]
        n = st["valid"]
        ans_n = st.get("n_ans", 0)
        rate = lambda k: round(st[k] / max(n, 1), 3)
        coverage = n / max(requested, 1)
        ans_em = round(st.get("ans_em", 0) / max(ans_n, 1), 3)
        ans_len = round(st.get("ans_len", 0) / max(ans_n, 1), 3)
        all_em = round(st.get("all_request_em", 0) / max(requested, 1), 3)
        all_len = round(st.get("all_request_len", 0) / max(requested, 1), 3)
        lines.append(f"| {ds} | {cfg} | {requested} | {n} | {coverage:.3f} | "
                     f"{ans_n/max(n, 1):.3f} | {rate('sub'):.3f} | "
                     f"{rate('literal'):.3f} | {ans_em:.3f} | {ans_len:.3f} | {all_em:.3f} | {all_len:.3f} |")
        csv_rows.append([ds, cfg, requested, n, f"{coverage:.4f}",
                         f"{ans_n/max(n, 1):.4f}", f"{rate('sub'):.4f}",
                         f"{rate('literal'):.4f}", f"{ans_em:.4f}", f"{ans_len:.4f}",
                         f"{all_em:.4f}", f"{all_len:.4f}"])
    md = "\n".join(lines) + "\n"
    open(os.path.join(outdir, "answer_quality.md"), "w", encoding="utf-8").write(md)
    with open(os.path.join(outdir, "answer_quality.csv"), "w", encoding="utf-8") as f:
        for r in csv_rows:
            f.write(",".join(map(str, r)) + "\n")
    if strat:
        with open(os.path.join(outdir, "answer_quality_by_stratum.csv"), "w",
                  encoding="utf-8") as f:
            f.write("dataset,config,stratum,requested,valid,answer_rate,"
                    "sub_rate,literal_rate,answered_em,answered_lenient,all_request_em,all_request_lenient\n")
            for (ds, cfg, st_name), s in sorted(strat.items()):
                n = s["valid"]
                ans_n = s.get("n_ans", 0)
                rate = lambda k: round(s.get(k, 0) / max(n, 1), 4)
                f.write(f"{ds},{cfg},{st_name},{s['requested']},{n},"
                        f"{ans_n/max(n,1):.4f},{rate('sub'):.4f},{rate('literal'):.4f},"
                        f"{s.get('ans_em',0)/max(ans_n,1):.4f},"
                        f"{s.get('ans_len',0)/max(ans_n,1):.4f},"
                        f"{s.get('all_request_em',0)/max(s['requested'],1):.4f},"
                        f"{s.get('all_request_len',0)/max(s['requested'],1):.4f}\n")
    print(md)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("answers")
    parser.add_argument("output", nargs="?", default="results/tables")
    parser.add_argument("--single-integer", action="store_true",
                        help="Sensitivity only: require exactly one number for integer targets")
    args = parser.parse_args()
    main(args.manifest, args.answers, args.output, args.single_integer)
