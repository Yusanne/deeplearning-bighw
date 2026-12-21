"""Descriptive changes along both paths of the reader experiment."""
import numpy as np

from workshop_answers import CELLS, FIELDS, coefficient_effects
from workshop_stats import fmt


def path_changes(scores, requests, boot):
    """Record both comparisons per question without treating them as independent."""
    values = np.asarray(scores, dtype=float)
    ids = np.asarray(requests, dtype=object)
    if (values.ndim != 3 or values.shape[1:] != (len(CELLS), len(FIELDS))
            or ids.shape != values.shape[:2] or not values.shape[0]
            or not all(isinstance(k, str) and k for k in ids.flat)):
        raise ValueError("Expected one score vector and request ID per question and cell")
    valid, answered, refused, f1 = [values[:, :, FIELDS.index(field)]
                                   for field in ("valid", "answered", "refused", "answer_f1")]
    if (any(not np.isin(v, [0, 1]).all() for v in (valid, answered, refused))
            or np.any(answered + refused != valid) or not ((0 <= f1) & (f1 <= 1)).all()
            or np.any((valid == 0) & (f1 != 0))):
        raise ValueError("Invalid answer status or F1")
    # Each column is one of A, B, C, D in the published two-by-two table.
    effects = coefficient_effects(dict(zip(CELLS, f1.T)))
    paths = {"membership": ([0, 1], [2, 3]), "order": ([0, 2], [1, 3])}
    result = {}
    for name, (before, after) in paths.items():
        delta = f1[:, after] - f1[:, before]
        same = ids[:, after] == ids[:, before]
        if any(np.any((v[:, after] != v[:, before]) & same) for v in (valid, answered, f1)):
            raise ValueError("A reused request has different outcomes within one question")
        if not np.allclose(delta.mean(axis=1), effects[name], rtol=0, atol=1e-12):
            raise ValueError("Path changes do not recover the reported effect")
        ok = (valid[:, before] == 1) & (valid[:, after] == 1)
        a, b = answered[:, before] == 1, answered[:, after] == 1
        states = {"both_answered": ok & a & b, "started": ok & ~a & b,
                  "stopped": ok & a & ~b, "both_refused": ok & ~a & ~b, "invalid": ~ok}
        if not np.all(np.sum(list(states.values()), axis=0) == 1):
            raise ValueError("Nonexclusive or incomplete transitions")
        changed = np.abs(delta) > 1e-12
        result[name] = {
            "pairs": int(delta.size), "different_inputs": int((~same).sum()),
            "questions_with_score_change": int(changed.any(axis=1).sum()),
            "gains": int((delta > 1e-12).sum()), "losses": int((delta < -1e-12).sum()),
            "ties": int((~changed).sum()),
            "positive": round(float(np.maximum(delta, 0).mean()), 6),
            "negative": round(float(np.minimum(delta, 0).mean()), 6),
            "net": round(float(delta.mean()), 6),
            "mean_absolute_change": boot.intervals(np.abs(delta).mean(axis=1))[0],
            "transitions": {k: {"pairs": int(mask.sum()),
                                 "contribution": round(float(delta[mask].sum()/delta.size), 6)}
                            for k, mask in states.items()}}
    return result


def render(changes, questions):
    labels = {"validation": "原实验", "budget": "等字符数", "membership": "选段", "order": "顺序",
              "qwen": "Qwen", "mistral": "Mistral"}
    cases = [(" · ".join((labels[g], labels[reader], labels[factor])), row)
             for g, readers in changes.items() for reader, factors in readers.items()
             for factor, row in factors.items()]
    lines = ["# 得分上升与下降会抵消多少", "",
             f"每种因素有两条比较路径。每题分别在另一因素的两种固定取值下比较，从 BM25 的策略换成原混合模型的策略。"
             f"{questions} 题共 {questions*2} 次比较，包含输入完全相同的情况。输入是否不同按问题与可见上下文的哈希判断。"
             "一题中只要任一路径的 F1 变化，就计入变化题数。", "",
             "| 输入、阅读器与因素 | 输入不同次数 | F1 上升次数 | 下降次数 | 持平次数 | 变化题数 |",
             "|---|---:|---:|---:|---:|---:|"]
    for caption, r in cases:
        lines.append(f"| {caption} | {r['different_inputs']} | {r['gains']} | {r['losses']} | "
                     f"{r['ties']} | {r['questions_with_score_change']} |")
    lines += ["", "## 区分净变化与变化幅度", "",
              "每次比较先求 F1 差值。正向和负向分别将另一方向的差值置零，再对全部比较求均值。"
              "两者相加得到净变化，两者相减得到平均绝对变化。区间先在每题内平均两次绝对变化，再按论文配对重采样。", "",
              "| 输入、阅读器与因素 | 正向 | 负向 | 净变化 | 平均绝对变化与 95% 区间 |",
              "|---|---:|---:|---:|---:|"]
    for caption, r in cases:
        lines.append(f"| {caption} | {r['positive']:+.4f} | {r['negative']:+.4f} | {r['net']:+.4f} | "
                     f"{fmt(r['mean_absolute_change'], 4)} |")
    lines += ["", "## 按回答状态分解净变化", "",
              "每格给出对全部比较平均 F1 差值的贡献和括号内的比较次数。最后一列优先归入至少一侧无效的比较，"
              "其余四列均要求两侧输出有效。五列贡献相加等于净变化，可能存在舍入误差。", "",
              "| 输入、阅读器与因素 | 均作答 | 拒答转作答 | 作答转拒答 | 均拒答 | 至少一侧无效 |",
              "|---|---:|---:|---:|---:|---:|"]
    for caption, r in cases:
        lines.append(f"| {caption} | " + " | ".join(
            f"{s['contribution']:+.4f} ({s['pairs']})" for s in r["transitions"].values()) + " |")
    lines += ["", "这是一项事后描述。作答状态受输入影响，分组贡献不能确定因果路径。"
              "官方评分可能给有效的拒答文本少量分数。差值绝对值低于或等于 10⁻¹² 时计为持平。"
              "同一题的两次比较相互关联。变化幅度还包含模型重复运行的波动，"
              "不能直接当作纯粹的顺序效应。参见[重复生成对照](../sensitivity/metrics.md)。"]
    return "\n".join(lines) + "\n"
