"""Explore metric sensitivity on fixed outputs, matching by question and reader."""
from collections import Counter
from html import escape

import numpy as np

import workshop_answers as answers
from workshop_common import CFG, RESULTS, check_ids, index, load, save, sha256, write_text
from workshop_stats import Clusters, fmt

FIELDS = ("lenient", "lenient_multi", "f1_first_answered", "f1_multi_answered", "answer_f1")
SOURCES = {
    "historical": answers.ROOT / "historical/scores.json",
    "qwen": answers.ROOT / "validation/scores.json",
    "mistral": answers.REPLICATION / "validation/scores.json",
}
READERS = {"historical": "旧 200 题", "qwen": "Qwen", "mistral": "Mistral"}
ARMS = {"bm25": "BM25", "zero": "零样本", "qwen3": "Qwen3"}


def values(rows, method):
    indices = [answers.FIELDS.index(f) for f in FIELDS]
    scores = np.array([[r["scores"][method][j] for j in indices] for r in rows], dtype=float)
    if (not ((0 <= scores) & (scores <= 1)).all() or not np.isin(scores[:, :2], [0, 1]).all()
            or np.any(scores[:, 0] > scores[:, 1]) or np.any(scores[:, 2] > scores[:, 3])
            or np.any(scores[:, 3] > scores[:, 4])):
        raise ValueError("Invalid scores or non-monotone reference expansion")
    return scores


def decompose(differences):
    """Average both paths from single/binary to multiple/F1, then restore refusals."""
    s, m, f, g, official = differences.T
    result = {"references": ((m-s) + (g-f))/2, "scoring": ((f-s) + (g-m))/2,
              "refusal": official-g}
    if not np.allclose(sum(result.values()), official-s, rtol=0, atol=1e-12):
        raise ValueError("Inconsistent score decomposition")
    return {**result, "total_change": official-s, "interaction": (g-f)-(m-s)}


def sign(x):
    return int(x > 1e-12) - int(x < -1e-12)


def directions(binary, f1):
    """Each comparison contributes once, including both kinds of ties."""
    if len(binary) != len(f1) or len(f1) == 0 or not np.isfinite([binary, f1]).all():
        raise ValueError("Missing or unpaired scores")
    counts = Counter((sign(a), sign(b)) for a, b in zip(binary, f1))
    return [[counts[i, j] for j in (-1, 0, 1)] for i in (-1, 0, 1)]


def examples(rows, excluded):
    """One lower-median absolute F1 gap per nonempty disagreement group."""
    by_group = {"mixed": [], "bm25": [], "opposite": []}
    for q, item in rows.items():
        a, b = (item["scores"][m] for m in ("bm25", "mixed"))
        if q in excluded or not (a[0] and b[0]):
            continue
        binary = sign(b[answers.FIELDS.index("lenient")] - a[answers.FIELDS.index("lenient")])
        gap = b[-1] - a[-1]
        if not sign(gap) or binary == sign(gap):
            continue
        group = "opposite" if binary else ("mixed" if gap > 0 else "bm25")
        by_group[group].append((abs(gap), q))
    return {group: (len(items), sorted(items)[(len(items)-1)//2][1])
            for group, items in by_group.items() if items}


def literal(text):
    """Keep model output and document text out of Markdown syntax."""
    safe = escape(" ".join(text.split())).replace("|", "&#124;")
    for token in ("\\", "*", "_", "~", chr(96), "[", "]"):
        safe = safe.replace(token, f"&#{ord(token)};")
    return safe


def render_examples():
    sampled = {q for s in load(RESULTS / "human/design.json")["strata"].values() for q in s["questions"]}
    population = answers.cohort()
    labels = {"mixed": "宽松判平，F1 偏向原混合模型", "bm25": "宽松判平，F1 偏向 BM25",
              "opposite": "两种规则给出相反方向"}
    lines = ["# 两套评分怎样看待同一题", "",
             "以下例子来自新增 657 题。先排除抽入双人盲评的全部问题，以及任一侧输出无效的比较。"
             "在每种阅读器的各个分歧组内，按官方 F1 差值的绝对值从小到大、再按完整题号排序。"
             "取中间一题，偶数时取靠前的一题。仅列有样本的分组。"
             "选例规则在查看汇总后制定，用来解释评分，不能代替独立判定。", "",
             "表内为解析后的模型回答。宽松列与单参考 F1 都针对首个可答标注，拒答计零。"
             "官方 F1 考虑全部参考且保留有效拒答。编号从零开始，按输入顺序列出。"
             "表格将连续空白压成一个空格，原始输出和所有参考的来源见[复现指南](../../../README.md)。"]
    for reader in ("qwen", "mistral"):
        ledger, outputs, _ = answers.check_generation("validation", replica=reader == "mistral")
        rows = index(load(SOURCES[reader])["rows"])
        arms = {"bm25": "BM25", "mixed": "原混合"}
        assignments = {m: index((r for r in ledger if r["config"] == m), "question_id") for m in arms}
        for group, (n, q) in examples(rows, sampled).items():
            question = population[q]
            gold = ", ".join(map(str, question["evidence_pages"]))
            lines += ["", f"## {READERS[reader]} · {labels[group]}", "",
                      f"组内 {n} 题。论文 {question['paper_id']}，题号 `{q}`。", "",
                      f"**问题**　{literal(question['question'])}", "",
                      f"**首个可答参考**　{literal(question['answer'])}", "",
                      f"该参考映射到段落 {gold}。本题共 {rows[q]['references']} 条参考标注。", "",
                      "| 选段 | 输入段号 | 回答 | 宽松 | 单参考 F1 | 官方 F1 |", "|---|---|---|---:|---:|---:|"]
            for m, name in arms.items():
                row = assignments[m][q]
                a = answers.answer_for(outputs[row["request"]])
                order = ", ".join(map(str, row["retrieval_top5"]))
                s = rows[q]["scores"][m]
                lines.append(f"| {name} | {order} | {literal(a)} | {s[answers.FIELDS.index('lenient')]} | "
                             f"{s[answers.FIELDS.index('f1_first_answered')]:.4f} | {s[-1]:.4f} |")
    return "\n".join(lines) + "\n"


def summary():
    results = {}
    sampling = load(RESULTS / "human/design.json")
    sampled = {q for s in sampling["strata"].values() for q in s["questions"]}
    if sampling["scores_sha256"] != sha256(SOURCES["qwen"]) or len(sampled) != sampling["sampled"]:
        raise ValueError("Review design and scores disagree")
    prior, current = set(), answers.cohort()
    for reader, path in SOURCES.items():
        bundle = load(path)
        lookup = index(bundle["rows"])
        if tuple(bundle["fields"]) != answers.FIELDS:
            raise ValueError("Unexpected score vector")
        keys = sorted(lookup)
        rows = [lookup[q] for q in keys]
        docs = [r["doc"] for r in rows]
        if reader == "historical":
            prior = set(docs)
            if len(rows) != 200 or len(prior) != 161:
                raise ValueError("Unexpected discovery cohort")
        else:
            check_ids(lookup, current)
            if prior.intersection(docs) or any(lookup[q]["doc"] != current[q]["doc_id"] for q in keys):
                raise ValueError("Inconsistent or overlapping paper IDs")
        boot = Clusters(docs, **load(CFG)["inference"])
        mixed = values(rows, "mixed")
        result = {"n": len(keys), "papers": len(set(docs)), "scores_sha256": sha256(path), "contrasts": {}}
        for arm in ARMS:
            if reader == "historical" and arm == "qwen3":
                continue
            method = "zs_ce" if reader == "historical" and arm == "zero" else arm
            delta = mixed - values(rows, method)
            paths = decompose(delta)
            contrast = {"deltas": dict(zip(FIELDS, boot.intervals(delta))),
                        "change": dict(zip(paths, boot.intervals(np.column_stack(list(paths.values()))))),
                        "directions": directions(delta[:, 0], delta[:, -1])}
            if reader == "qwen" and arm == "bm25":
                if not sampled <= lookup.keys():
                    raise ValueError("Unknown question in review sample")
                subset = delta[[q in sampled for q in keys]]
                contrast["sampled_directions"] = directions(subset[:, 0], subset[:, -1])
            result["contrasts"][arm] = contrast
        results[reader] = result
    return {"matrix": "Rows: single-reference lenient. Columns: official Answer F1. "
            "Both axes ordered by mixed minus baseline: negative, tie, positive.", "readers": results}


def render(data):
    cases = [(f"{READERS[name]} · {ARMS[arm]}", row) for name, run in data["readers"].items()
             for arm, row in run["contrasts"].items()]
    lines = ["# 换评分方式后，两种检索方法的差距如何变化", "",
             "固定每条回答，计算原混合模型减所列基线。旧 200 题来自 161 篇论文。"
             "两个阅读器的新增实验共用另外 244 篇论文的 657 题。各组独立列出，不合并样本。", "",
             "| 样本与基线 | 单参考宽松 | 多参考宽松 | 单参考 F1 | 多参考 F1 | 官方 F1 |",
             "|---|---:|---:|---:|---:|---:|"]
    for label, r in cases:
        lines.append(f"| {label} | " + " | ".join(f"{r['deltas'][k][0]:+.4f}" for k in FIELDS) + " |")
    lines += ["", "前四列将失败和拒答计零。单参考用首个可答标注，多参考取全部参考的最高分。"
              "宽松匹配用课程二值规则。官方列保留可解析拒答的词元 F1，失败仍计零。", "",
              "## 评分差距变化的来源", "",
              "从第一列到第四列，可以先增加参考，也可以先改用词元 F1。"
              "分别对两种次序中的改变量取平均，再加上第四列到第五列的拒答处理差异，就得到总变化。"
              "不同评分量表的数值含义不同。这里量化的是报告的分差有多敏感，不能直接解释成答对了多少题。", "",
              "| 样本与基线 | 增加参考 | 改用 F1 | 恢复拒答得分 | 总变化与 95% 区间 |",
              "|---|---:|---:|---:|---:|"]
    for label, r in cases:
        v = r["change"]
        lines.append(f"| {label} | {v['references'][0]:+.4f} | {v['scoring'][0]:+.4f} | "
                     f"{v['refusal'][0]:+.4f} | {fmt(v['total_change'], 4)} |")
    lines += ["", "## 同一题上两套规则是否给出相同判断", "",
              "按单参考宽松和官方 F1 的分差方向分类。前两列表示二值判平后，F1 进一步区分了两个回答。"
              "反向要求两套规则都能区分，且偏向相反的方法。差值绝对值不超过 10⁻¹² 计为持平。", "",
              "| 样本与基线 | 宽松判平，F1 偏混合 | 宽松判平，F1 偏基线 | 仅 F1 判平 | 反向 | 同向有别 | 均平 |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    selected = data["readers"]["qwen"]["contrasts"]["bm25"]["sampled_directions"]
    for label, v in [(k, r["directions"]) for k, r in cases] + [("Qwen · BM25 盲样", selected)]:
        counts = [v[1][2], v[1][0], v[0][1]+v[2][1], v[0][2]+v[2][0], v[0][0]+v[2][2], v[1][1]]
        lines.append(f"| {label} | " + " | ".join(map(str, counts)) + " |")
    lines += ["", "最后一行仅核查抽样表覆盖的自动评分情形，按样本原始题数计数。"
              f"盲样是按命中变化分层抽取的 {sum(map(sum, selected))} 题，未加入人工判断。"
              "其他各行使用完整的对应样本。分析在已知结果后设计，区间按论文配对重采样 10,000 次，"
              "仅作逐项描述。两套评分都不能单独验证事实正确性。"
              "各单项区间与完整方向矩阵见[计算明细](metric_choices.json)。"
              "另列[按固定规则选取的分歧实例](examples.md)。"]
    return "\n".join(lines) + "\n"


def run(out):
    report = summary()
    save(out / "metric_choices.json", report)
    write_text(out / "metric_choices.md", render(report))
    write_text(out / "examples.md", render_examples())
