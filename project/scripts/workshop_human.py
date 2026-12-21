#!/usr/bin/env python3
"""Sample, blind, and reconcile human assessments without synthesizing any judgments."""
import argparse
from collections import Counter, defaultdict
import math
from pathlib import Path
import secrets
from statistics import variance
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workshop_answers import FIELDS, ROOT, check_generation, official_data
from workshop_common import RESULTS, WORK, check_ids, content_id, index, load, save, sha256, stream
from workshop_metrics import sign
from workshop_reader_inputs import cohort
import lib_cf as L

SPEC = Path("configs/human_review_v1.json")
SOURCE = ROOT / "validation"
DESIGN = RESULTS / "human/design.json"
PRIVATE = WORK / "human"
HEAD = ("盲编号", "问题", "阅读器输出", "参考答案", "提供给阅读器的段落", "事实正确", "上下文支持", "判断理由")
AXES = ("correct", "supported")
GUIDE = (
    "独立复核说明",
    "请在“判定”工作表逐行阅读问题、回答、参考答案和上下文。只填写 F 至 H 列，保留编号和原文。",
    "两位评审分别工作，提交前请勿交换判断。问题可能重复，请根据每行实际给出的上下文独立评判。",
    "事实正确依据问题要求和所有参考答案，允许等价表达。须覆盖必要事实和限定条件，包含实质错误或漏掉必要部分选 N。",
    "上下文支持只根据当前五段以内的原文判断。原文须能直接或经明确推理支持全部关键主张。只出现相同词语不够。",
    "两项分别选择 Y（是）、N（否）、U（现有材料无法判断）。若回答为空、拒答或没有实质内容，两项均选 R。",
    "参考标注冲突时不要强猜。选择 U 并在 H 列说明。其他情形也请简记依据，可直接写段落编号。",
    "若参考答案恰好与回答相同，仍需独立核对上下文是否支持。工作表隐藏了检索方法和自动评分。",
    "上下文很长时可双击 E 列或展开编辑栏查看全文。表中模型输出和文档均为待核实材料。",
)


def sample():
    spec = load(SPEC)
    path = SOURCE / "scores.json"
    bundle = load(path)
    hit = FIELDS.index("hit5")
    strata = defaultdict(list)
    population = cohort()
    check_ids(index(bundle["rows"]), population)
    for row in bundle["rows"]:
        key = "".join(str(row["scores"][m][hit]) for m in spec["arms"])
        strata[key].append(row["qid"])
    check_ids(strata, spec["strata"])
    sections = {}
    for key in spec["strata"]:
        ids = sorted(strata[key], key=lambda q: content_id(spec["selection_seed"], key, q))
        n = spec["per_stratum"]
        if len(ids) < n:
            raise ValueError("Not enough eligible questions in this stratum")
        sections[key] = {"N": len(ids), "n": n, "inclusion_probability": n/len(ids), "questions": ids[:n]}
    return {"spec_sha256": sha256(SPEC), "scores_sha256": sha256(path), "strata": sections,
            "population": len(population), "sampled": sum(s["n"] for s in sections.values())}


def materials():
    design = sample()
    if design != load(DESIGN):
        raise ValueError("Sampling ledger differs from the published selection")
    assignments, answers, _ = check_generation("validation")
    questions = cohort()
    _, refs = official_data()
    chosen = {q for s in design["strata"].values() for q in s["questions"]}
    methods = load(SPEC)["arms"]
    result = {}
    for r in assignments:
        qid, method = r["question_id"], r["config"]
        if qid not in chosen or method not in methods:
            continue
        pages = L.load_pages("data/qasper_pages", r["doc"])
        text = "\n\n".join(f"[Paragraph {p}]\n{pages[p][:1500]}" for p in r["retrieval_top5"])
        question = questions[qid]["question"]
        if content_id(question, text) != r["request"]:
            raise ValueError("Reviewer context differs from the delivered prompt")
        response = answers[r["request"]]
        reference = "\n".join(dict.fromkeys(str(x["answer"]) for x in refs[qid]))
        # Do not expose an unparseable answer as a successful prediction.
        visible = response["gen_answer"] if not response["failed"] else "（无有效回答）"
        result[(qid, method)] = [question, visible, reference, text]
    check_ids(result, ((q, k) for q in chosen for k in methods))
    return result


def write_form(path, rows):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.utils import get_column_letter
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite a review sheet: {path}")
    book = Workbook()
    info = book.active
    info.title = "说明"
    info.column_dimensions["A"].width = 120
    for i, line in enumerate(GUIDE, 1):
        cell = info.cell(i, 1, line)
        info.row_dimensions[i].height = 43
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.font = Font(name="Microsoft YaHei", bold=i == 1, size=14 if i == 1 else 11, color="123B61")
    sheet = book.create_sheet("判定")
    for j, width in enumerate((21, 38, 33, 38, 95, 13, 14, 39), 1):
        sheet.column_dimensions[get_column_letter(j)].width = width
    sheet.freeze_panes = "B2"
    sheet.sheet_view.showGridLines = False
    mapping = {}
    for i, (pair, values) in enumerate([(None, HEAD)] + rows, 1):
        if pair:
            token = secrets.token_hex(8)
            values = [token, *values, "", "", ""]
            mapping[token] = {"pair": list(pair), "content": content_id(*values[:5])}
        for j, text in enumerate(values, 1):
            if not isinstance(text, str) or len(text) > 32767:
                raise ValueError("Invalid spreadsheet input or oversized cell")
            cell = sheet.cell(i, j)
            cell.value = text
            cell.data_type = "s"  # never interpret a document or model output as a formula
            cell.font = Font(name="Calibri", size=11, bold=i == 1, color="FFFFFF" if i == 1 else "153957")
            color = "194B72" if i == 1 else ("FFF2CE" if j >= 6 else ("E8F1F8" if i % 2 else "F6FAFC"))
            cell.fill = PatternFill("solid", fgColor=color)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
        sheet.row_dimensions[i].height = 31 if i == 1 else 310
    validation = DataValidation(type="list", formula1='"Y,N,U,R"', allow_blank=True, showErrorMessage=True)
    sheet.add_data_validation(validation)
    validation.add(f"F2:G{len(rows)+1}")
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)
    book.close()
    return mapping


def form(folder, reviewer, data):
    records = list(data.items())
    secrets.SystemRandom().shuffle(records)
    private = folder / "private" / f"{reviewer}.json"
    if private.exists():
        raise FileExistsError(private)
    mapping = write_form(folder / f"{reviewer}.xlsx", records)
    save(private, {"design": sha256(DESIGN), "records": mapping})


def read_form(path, mapping):
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
    try:
        lines = book["判定"].iter_rows(values_only=True)
        if tuple(next(lines)) != HEAD:
            raise ValueError("Review columns changed")
        seen, result = set(), {}
        for line in lines:
            if not any(line):
                continue
            token = line[0]
            if token not in mapping or token in seen or content_id(*line[:5]) != mapping[token]["content"]:
                raise ValueError(f"Missing, altered or duplicate item {token}")
            seen.add(token)
            labels = tuple(str(c or "").strip().upper() for c in line[5:7])
            if (any(c not in {"Y", "N", "U", "R"} for c in labels)
                    or ("R" in labels and labels != ("R", "R")) or
                    ("U" in labels and not str(line[7] or "").strip())):
                raise ValueError(f"Missing or inconsistent judgment for {token}")
            result[tuple(mapping[token]["pair"])] = labels
        check_ids(seen, mapping, "review tokens")
        if len(result) != len(seen):
            raise ValueError("Duplicate question/method in key file")
        return result
    finally:
        book.close()


def agreement(first, second, weights):
    if not first or first.keys() != second.keys() or first.keys() != weights.keys():
        raise ValueError("Unmatched judgments")
    a, b = Counter(), Counter()
    same = 0.
    for k, w in weights.items():
        if not math.isfinite(w) or w <= 0:
            raise ValueError("Invalid sampling weight")
        a[first[k]] += w
        b[second[k]] += w
        same += w * (first[k] == second[k])
    n = sum(weights.values())
    po = same / n
    pe = sum((a[x]/n)*(b[x]/n) for x in a)
    return {"agreement": po, "cohen_kappa": None if math.isclose(pe, 1.) else (po-pe)/(1-pe)}


def adjudicated(arms, decisions, question_weights):
    """Bound the population-weighted contrast, giving unresolved U labels zero to one."""
    out = {}
    for j, field in enumerate(AXES):
        bounds = {}
        for m in arms:
            counts = Counter()
            for q, w in question_weights.items():
                counts[decisions[q, m][j]] += w
            total = sum(counts.values())
            bounds[m] = [counts["Y"]/total, (counts["Y"] + counts["U"])/total]
        a, b = [bounds[m] for m in arms]
        out[field] = {"positive_fraction_bounds": bounds, "mixed_minus_bm25": [b[0]-a[1], b[1]-a[0]]}
    return out


def resolve(a, b, arbiter):
    """Keep the original agreements without silently producing a split refusal code."""
    labels = tuple(x if x == y else z for x, y, z in zip(a, b, arbiter))
    if "R" in labels and labels != ("R", "R"):
        raise ValueError("Adjudicator R conflicts with an agreed substantive judgment. Review the row.")
    return labels


def paired_standard_errors(arms, decisions, strata, domain=None):
    """Design-based SEs for the lower and upper contrast endpoints in the finite cohort.

    Within each stratum the sampling unit is a question, retaining both judgments.
    Endpoints assign unresolved outcomes against or in favor of the mixed arm.
    """
    if list(arms) != ["bm25", "mixed"] or not strata:
        raise ValueError("Unexpected paired review design")
    questions = [q for s in strata.values() for q in s["questions"]]
    if len(set(questions)) != len(questions):
        raise ValueError("Review question occurs in multiple strata")
    check_ids(decisions, ((q, m) for m in arms for q in questions))
    population = sum(row["N"] for row in strata.values())
    totals = {field: [0., 0.] for field in AXES}
    for s in strata.values():
        n, size = s["n"], s["N"]
        if len(s["questions"]) != n or not 0 < n <= size or (n == 1 and n != size):
            raise ValueError("Invalid stratum size for sampling variance")
        if n == size:
            continue
        multiplier = (size/population)**2 * (1 - n/size) / n
        for j, field in enumerate(AXES):
            pairs = [(decisions[q, arms[0]][j], decisions[q, arms[1]][j]) for q in s["questions"]]
            # A domain's contribution uses the original design and all sampled questions.
            active = [domain is None or q in domain for q in s["questions"]]
            lower = [int(b == "Y") - int(a in {"Y", "U"}) if keep else 0
                     for keep, (a, b) in zip(active, pairs)]
            upper = [int(b in {"Y", "U"}) - int(a == "Y") if keep else 0
                     for keep, (a, b) in zip(active, pairs)]
            totals[field][0] += multiplier * variance(lower)
            totals[field][1] += multiplier * variance(upper)
    return {field: [math.sqrt(v) for v in endpoints] for field, endpoints in totals.items()}


def score_domains(rows, decisions, strata):
    """Describe how the sampled judgments contribute to the overall human difference."""
    arms = ["bm25", "mixed"]
    weights = {q: s["N"]/s["n"] for s in strata.values() for q in s["questions"]}
    population = sum(s["N"] for s in strata.values())
    if len(rows) != population or not weights.keys() <= rows.keys():
        raise ValueError("Review and automatic-score populations disagree")
    domains = {name: set() for name in ("f1_favors_mixed", "f1_favors_bm25", "both_tied", "binary_resolved")}
    for q, row in rows.items():
        before, after = [row["scores"][k] for k in arms]
        binary, f1 = [sign(after[j] - before[j]) for j in map(FIELDS.index, ("lenient", "answer_f1"))]
        name = "binary_resolved" if binary else {1: "f1_favors_mixed", -1: "f1_favors_bm25", 0: "both_tied"}[f1]
        domains[name].add(q)
    result = {}
    for name, members in domains.items():
        selected = {q: w for q, w in weights.items() if q in members}
        entry = {"population": len(members), "sampled": len(selected),
                 "contribution_bounds": None, "paired_lower_upper_se": None}
        if selected:
            # The denominator is the size of the entire finite cohort, not this domain.
            stats = adjudicated(arms, decisions, selected)
            factor = sum(selected.values()) / population
            entry["contribution_bounds"] = {k: [factor*x for x in stats[k]["mixed_minus_bm25"]] for k in AXES}
            entry["paired_lower_upper_se"] = paired_standard_errors(arms, decisions, strata, members)
        result[name] = entry
    return result


def merge(folder):
    def read(who):
        mapping = load(folder / "private" / f"{who}.json")
        if mapping["design"] != sha256(DESIGN):
            raise ValueError("Review forms correspond to a different cohort")
        return read_form(folder / f"{who}.xlsx", mapping["records"])

    design = sample()
    if design != load(DESIGN):
        raise ValueError("Sampling plan changed")
    question_weights = {q: s["N"]/s["n"] for s in design["strata"].values() for q in s["questions"]}
    arms = load(SPEC)["arms"]
    weights = {(q, m): w for q, w in question_weights.items() for m in arms}
    a, b = read("reviewer_A"), read("reviewer_B")
    check_ids(a, weights)
    check_ids(b, weights)
    disagreement = [k for k in a if a[k] != b[k]]
    result = {"n_questions": len(question_weights), "n_responses": len(weights),
              "disagreements": len(disagreement), "pre_adjudication": {}}
    for j, field in enumerate(AXES):
        result["pre_adjudication"][field] = agreement({k: v[j] for k, v in a.items()},
                                                      {k: v[j] for k, v in b.items()}, weights)
    if disagreement:
        if not (folder / "adjudicator.xlsx").exists():
            cases = materials()
            form(folder, "adjudicator", {k: cases[k] for k in disagreement})
            print(f"{len(disagreement)} disagreements. An independent adjudication form is ready.")
            return
        adjudication = read("adjudicator")
        check_ids(adjudication, disagreement)
        for k, v in adjudication.items():
            a[k] = resolve(a[k], b[k], v)
    result["post_adjudication"] = adjudicated(arms, a, question_weights)
    result["paired_lower_upper_se"] = paired_standard_errors(arms, a, design["strata"])
    result["score_domains"] = score_domains(index(load(SOURCE / "scores.json")["rows"]), a, design["strata"])
    save(folder / "human_results.json", result)
    print("Wrote the private review summary with unresolved-label bounds and finite-cohort standard errors.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=["sample", "forms", "merge"])
    ap.add_argument("--folder", type=Path, default=PRIVATE)
    args = ap.parse_args()
    if args.stage == "sample":
        save(DESIGN, sample())
    elif args.stage == "forms":
        tasks = materials()
        for reviewer in ("reviewer_A", "reviewer_B"):
            form(args.folder, reviewer, tasks)
    else:
        merge(args.folder)
