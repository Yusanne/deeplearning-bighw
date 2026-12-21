"""Reproduce the order subgroups and retrieval cutoffs in the paper offline."""
import argparse
import hashlib
import json
import os
from pathlib import Path

for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS",
            "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[var] = "1"
if hasattr(os, "sched_getaffinity"):
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})

import numpy as np

BASE = Path(__file__).resolve().parent
W = BASE.parent / "project" / "results" / "workshop"
SEED = 20261218
DRAWS = 10_000
EPS = 1e-12
CELLS = ("bm25", "bm25_by_mixed", "mixed_by_bm25", "mixed")
FILES = {}


def load(filename):
    payload = (W / filename).read_bytes()
    FILES[filename] = hashlib.sha256(payload).hexdigest()
    return json.loads(payload)


def index(values):
    by_question = {r["qid"]: r for r in values}
    assert len(by_question) == len(values)
    return by_question


def bootstrap(x, paper, g, family=False):
    """Question-weighted mean and, for groups 0/1, group 1 minus group 0.
    For every draw both strata retain the same resampled paper multiplicities.
    A negative group label indicates an excluded question.
    """
    keep = g >= 0
    x, g, paper = x[keep], g[keep], paper[keep]
    names, ids = np.unique(paper, return_inverse=True)
    ids = ids.reshape(-1)
    n = len(names)
    groups = np.unique(g)
    assert groups.tolist() in ([0], [0, 1])
    totals = np.zeros((n, len(groups), x.shape[1] + 1))
    np.add.at(totals, (ids, g), np.column_stack((np.ones(len(x)), x)))
    rng = np.random.default_rng(SEED)
    draws = []
    for _ in range(DRAWS // 100):
        indices = rng.integers(n, size=(100, n))
        weights = np.zeros_like(indices)
        np.add.at(weights, (np.arange(100)[:, None], indices), 1)
        batch = (weights @ totals.reshape(n, -1)).reshape(100, len(groups), -1)
        assert (batch[..., 0] > 0).all()
        averages = batch[..., 1:] / batch[..., :1]
        draws.append(averages[:, -1] - averages[:, 0] if len(groups) == 2 else averages[:, 0])
    tail = .05 / (2 * 12)  # three descriptive measures, two readers, two input policies
    ci = np.quantile(np.concatenate(draws), [.025, .975, tail, 1 - tail], axis=0)
    values = [x[g == group].mean(axis=0) for group in groups]
    estimate = values[-1] - values[0] if len(groups) == 2 else values[0]
    result = dict(n=int(len(paper)), papers=n,
                  group_sizes=[int((g == a).sum()) for a in groups],
                  group_papers=[int(len(set(paper[g == a]))) for a in groups],
                  group_means=[v.tolist() for v in values], estimate=estimate.tolist(),
                  ci95=ci[:2].T.tolist())
    if family:
        result["ci_family12"] = ci[2:, :3].T.tolist()
    return result



def cutoff_comparison(keys, labels, papers):
    """Compare evidence coverage on fixed questions. No generation is involved."""
    pools = index(load("retrieval/qasper_pool.json")["rows"])
    rankings = load("retrieval/qasper_mixed.json")["rankings"]
    values = {}
    for k in (1, 5, 10, 20):
        rows = []
        for q in keys:
            pool = pools[q]
            assert labels[q]["doc"] == pool["doc"] and set(labels[q]["first"]) == set(pool["gold"])
            b, m = pool["bm25"], rankings[q]
            assert len(set(b)) == len(b) == len(m) == len(set(m)) and len(m) <= 20
            assert set(m) == set(pool["rrf"]) and len(m) > 0
            left, right = set(b[:k]), set(m[:k])
            gold = set(pool["gold"])
            rows.append([int(bool(left & gold)), int(bool(right & gold)),
                         len(left & right) / len(left), int(len(left) == k)])
        bm, mix, overlap, enough = np.asarray(rows, dtype=float).T
        paired = bootstrap(np.column_stack((mix - bm, overlap)), papers, np.zeros(len(keys), dtype=int))
        values[str(k)] = {
            "n": len(keys), "max_available_at_least_k": int(enough.sum()),
            "bm25_hits": int(bm.sum()), "mixed_hits": int(mix.sum()),
            "mixed_only": int((mix > bm).sum()), "bm25_only": int((bm > mix).sum()),
            "difference": paired["estimate"][0], "difference_ci95": paired["ci95"][0],
            "overlap": paired["estimate"][1], "overlap_ci95": paired["ci95"][1],
        }
    return values

def render_report(out):
    """Print selected estimates; no reference text or full model outputs are needed."""
    def pct(x):
        return f"{100*x:.1f}%"

    def delta(z, k, factor=1, digits=4, bracket="ci95"):
        val = z["estimate"][k] * factor
        low, high = np.array(z[bracket][k]) * factor
        return f"{val:+.{digits}f} [{low:+.{digits}f}, {high:+.{digits}f}]".replace("-", "−")

    def variants():
        for c, label in [("validation", "原始输入"), ("budget", "长度匹配")]:
            for r, reader in [("qwen", "Qwen2.5"), ("mistral", "Mistral")]:
                yield label, reader, out["methods"][c][r]

    text = [
        "# 段落标注数量、呈现顺序与检索覆盖的补充分析",
        "",
        "**[论文](../报告草稿.md)第 4.5 节及附录的复算材料。** 原始输入下，多段标注组的 F1 更常发生变化，但没有充分证据表明其平均变化幅度更大。长度匹配后，变化频率的组间差异减小。各项分析均为事后探索，未参与模型训练或选择。",
        "",
        "## 1　分析对象与比较方式",
        "",
        "主问答样本共 657 题。按首个可答参考的证据段落数分组，排除 48 题标注映射不完整的样本，保留 238 篇论文的 609 题。单段组 410 题，涉及 195 篇论文。多段组 199 题，涉及 138 篇论文。两组共享 95 篇论文。标注段数并不直接反映解题所需的推理步数。",
        "",
        "对同一问题分别固定 BM25 和混合系统选出的五段，将排序规则由 BM25 改为混合重排器，得到两个有方向的 F1 差值 $u=Y_{BM}-Y_{BB}$ 和 $v=Y_{MM}-Y_{MB}$。沿用论文的计分规则，解析失败计零。",
        "",
        "- **变化频率**为至少一次得分变化的题目比例。每题只计一次，绝对差大于 $10^{-12}$ 即视为变化。",
        "- **平均绝对变化**先对同一题计算 $(|u|+|v|)/2$，再对各题取平均。该指标保留反向变化的幅度。",
        "- **平均有向变化**先对同一题计算 $(u+v)/2$，即正文的呈现顺序贡献，再对各题取平均。",
        "",
        "以下差异均为多段组减单段组。按论文整组有放回重采样 10,000 次，种子 20261218，每次保留题内两次比较及同一文档在两组中的全部题目，以题为单位计算均值。区间直接针对组间差值。",
        "",
        "## 2　频率和幅度",
        "",
        "表 1 的变化频率以题为分母，差值及其逐项 95% 区间以百分点表示。",
        "",
        "| 输入 | 阅读器 | 单段标注 | 多段标注 | 频率差及 95% 区间（百分点） |",
        "|:---|:---|---:|---:|---:|",
    ]
    for label, reader, row in variants():
        z = row["first_complete"]
        counts = row["changed_in_groups"]
        cols = [f"{a}/{n}（{pct(a/n)}）" for a, n in zip(counts, z["group_sizes"])]
        text.append(f"| {label} | {reader} | {cols[0]} | {cols[1]} | {delta(z, 2, 100, 2)} |")
    text += [
        "",
        "表 2 的前两项数值为平均绝对变化。后两列分别反映绝对变化的组间差和有向变化的组间差，单位均为 F1，括号内为逐项 95% 区间。",
        "",
        "| 输入 | 阅读器 | 单段 | 多段 | 绝对变化的组间差 | 有向变化的组间差 |",
        "|:---|:---|---:|---:|---:|---:|",
    ]
    for label, reader, row in variants():
        z = row["first_complete"]
        a, b = z["group_means"]
        text.append(f"| {label} | {reader} | {a[0]:.4f} | {b[0]:.4f} | {delta(z, 0)} | {delta(z, 1)} |")
    text += [
        "",
        "对于两种输入、两种阅读器和三个指标所构成的 12 项组间比较，另作事后 Bonferroni 校正。表 3 给出变化频率差的校正区间，每项置信水平约为 99.583%。各条件下两类平均变化的组间差值区间均包含零。事后校正无法消除探索性选题带来的不确定性。",
        "",
        "| 输入 | 阅读器 | 频率差与校正区间（百分点） |",
        "|:---|:---|---:|",
    ]
    for label, reader, row in variants():
        text.append(f"| {label} | {reader} | {delta(row['first_complete'], 2, 100, 2, 'ci_family12')} |")
    text += [
        "",
        "## 3　频率差对阈值与指标的敏感性",
        "",
        "将变化定义为两次换序中至少一次 F1 绝对差达到指定阈值，另比较多参考精确匹配（EM）得分是否改变。下表各项均为多段组相对单段组的频率差，单位为百分点。阈值为事后设置，用于说明小幅变化对统计量的影响，未规定语义改进的最低标准。",
        "",
        "| 输入 | 阅读器 | F1 有变化 | ≥ 0.10 | ≥ 0.25 | ≥ 0.50 | EM 有变化 |",
        "|:---|:---|---:|---:|---:|---:|---:|",
    ]
    for label, reader, row in variants():
        vals = " | ".join(f"{v*100:+.2f}".replace("-", "−") for v in row["first_complete"]["estimate"][2:])
        text.append(f"| {label} | {reader} | {vals} |")
    text += [
        "",
        "在原始输入下，若只统计至少一次 F1 变化达到 0.25 的问题，两个阅读器的组间频率差均不足 3 个百分点。仅按是否出现任意得分变化界定敏感性，容易掩盖变化大小的差别。这些分数不能直接说明回答的语义变化或证据忠实性。",
        "",
        "## 4　样本定义的敏感性",
        "",
        "以下为平均绝对变化的组间差及逐项 95% 区间。第一列敏感性分析将映射不完整的样本按已映射段数纳入，第二列将全部可答参考的证据取并集后重新分组，第三列在主分析的完整样本中排除该阅读器四种配置未全部成功解析的问题。",
        "",
        "| 输入 | 阅读器 | 首个标注，全部 657 题 | 证据并集，全部 657 题 | 完整标注且解析成功 |",
        "|:---|:---|---:|---:|---:|",
    ]
    for label, reader, row in variants():
        vals = " | ".join(delta(row[k], 0) for k in ("first_all", "union_all", "complete_and_valid"))
        text.append(f"| {label} | {reader} | {vals} |")
    text += [
        "",
        "## 5　检索截断位置与候选覆盖",
        "",
        "在相同的 657 题上比较 BM25 与既有混合权重重新推理的检索排名。采用首个可答标注，若指定范围内至少命中一段即计为命中。每题按两系统共同入选的段落数除以实际返回段数计算重合率，再按题取均值。候选不足时纳入全部返回结果，两个系统对同题的返回段数相同。以下为探索性比较，差异为混合系统与 BM25 的命中率之差。",
        "",
        "| 截断位置 | 两系统均返回足量段落的题数 | BM25 命中 | 混合系统命中 | 仅 BM25 命中 | 仅混合系统命中 | Hit@k 差及逐项 95% 区间 | 平均重合率 |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k, row in out["cutoffs"].items():
        lo, hi = row["difference_ci95"]
        diff = f"{row['difference']:+.4f} [{lo:+.4f}, {hi:+.4f}]".replace("-", "−")
        text.append(f"| {k} | {row['max_available_at_least_k']} | {row['bm25_hits']} | "
                    f"{row['mixed_hits']} | {row['bm25_only']} | {row['mixed_only']} | "
                    f"{diff} | {pct(row['overlap'])} |")
    text += [
        "",
        "混合系统最多重排 20 个 RRF 候选，取前 20 段时，重排器只能改变顺序。因此该位置的命中率差反映候选生成方式的差异。未在这些新截断位置调用阅读器，不能据此估计不同输入段数下的答案 F1 或顺序贡献。参见[候选池](../project/results/workshop/retrieval/qasper_pool.json)和[既有权重重新推理结果](../project/results/workshop/retrieval/qasper_mixed.json)。",
    ]
    text += [
        "",
        "## 6　解释范围与复算",
        "",
        "每题实际改变的顺序可能涉及多个位置，也有少数输入完全相同。模型重复生成本身可能造成分数差异。组间比较属于关联分析，无法排除答案长度、检索难度和评分粒度等差异，也不能把区间包含零解释为两组等效。",
        "",
        "材料包括[证据映射记录](../project/results/workshop/data/qasper_evidence.json)、原始输入的 [Qwen2.5 得分](../project/results/workshop/answers/validation/scores.json)和 [Mistral 得分](../project/results/workshop/replication/validation/scores.json)、长度匹配的 [Qwen2.5 得分](../project/results/workshop/answers/budget/scores.json)和 [Mistral 得分](../project/results/workshop/replication/budget/scores.json)。[全样本结果](../project/results/workshop/budget/changes.md)用于核对总变化次数、平均有向变化及平均绝对变化和区间。",
        "",
        "在仓库根目录检查资源后运行[离线脚本](report_supplement.py)。脚本使用 Python 3 和 NumPy，默认仅复算和核对结果，不修改文件。使用 `--write` 可重建本文件与统计结果。无需模型或在线服务。逐项估计、分组样本量、输入文件校验值及 NumPy 版本见[结构化结果](summary.json)。",
        "",
        "~~~bash",
        "cat /proc/loadavg",
        "grep Cpus_allowed_list /proc/self/status",
        "python3 -I -B analysis/report_supplement.py",
        "~~~",
    ]
    return "\n".join(text) + "\n"


def compute():
    summary = load("budget/summary.json")
    labels = index(load("data/qasper_evidence.json")["rows"])
    keys = sorted(index(load("answers/validation/scores.json")["rows"]))
    papers = np.array([labels[q]["doc"] for q in keys])
    assert len(keys) == 657 and len(set(papers)) == 244
    assert all(labels[q]["status"] == "retained" and labels[q]["first"] for q in keys)
    complete = np.array([labels[q]["first_complete"] for q in keys])
    first = np.array([len(labels[q]["first"]) for q in keys])
    union = np.array([len(labels[q]["union"]) for q in keys])
    assert np.all(first <= union)
    main_groups = np.where(complete, (first >= 2).astype(int), -1)
    assert len(set(papers[main_groups >= 0])) == 238
    assert [len(set(papers[main_groups == k])) for k in (0, 1)] == [195, 138]
    assert len(set(papers[main_groups == 0]).intersection(papers[main_groups == 1])) == 95
    all_g = np.zeros(len(keys), dtype=int)
    assert int(complete.sum()) == 609 and int((main_groups == 1).sum()) == 199
    out = {"seed": SEED, "draws": DRAWS, "numpy": np.__version__,
           "metrics": ["mean_absolute_order_change", "mean_signed_order_change",
                       "fraction_with_any_change", "fraction_f1_ge_0.10", "fraction_f1_ge_0.25",
                       "fraction_f1_ge_0.50", "fraction_any_em_change"],
           "n_partial": int((~complete).sum()), "methods": {}}
    for cohort in ("validation", "budget"):
        analyses = {}
        all_readers = []
        for name, folder in (("qwen", "answers"), ("mistral", "replication")):
            data = load(f"{folder}/{cohort}/scores.json")
            rows = index(data["rows"])
            assert sorted(rows) == keys
            if cohort == "validation":
                assert all(rows[q]["doc"] == labels[q]["doc"] for q in keys)
            def get(field):
                c = data["fields"].index(field)
                return np.array([[rows[q]["scores"][arm][c] for arm in CELLS] for q in keys])
            score = get("answer_f1")
            valid = get("valid")
            assert np.all((score >= 0) & (score <= 1)) and np.all(score[~valid.astype(bool)] == 0)
            delta = score[:, [1, 3]] - score[:, [0, 2]]
            absolute = np.abs(delta)
            change = np.any(absolute > EPS, axis=1)
            em = get("em_multi")
            em_change = np.any(em[:, [1, 3]] != em[:, [0, 2]], axis=1)
            mh = absolute.max(axis=1)
            x = np.column_stack((absolute.mean(axis=1), delta.mean(axis=1), change,
                                 mh >= .1 - EPS, mh >= .25 - EPS, mh >= .5 - EPS, em_change))
            cached = summary["path_changes"][cohort][name]["order"]
            assert change.sum() == cached["questions_with_score_change"]
            assert np.sum(delta > EPS) == cached["gains"] and np.sum(delta < -EPS) == cached["losses"]
            total = bootstrap(x, papers, all_g)
            assert np.max(np.abs(np.r_[total["estimate"][0], total["ci95"][0]]
                                 - cached["mean_absolute_change"])) < 2e-6
            assert abs(total["estimate"][1] - cached["net"]) < 2e-6
            ans = {
                "total": total,
                "change_bins": [[int(((main_groups == k) & (x[:, j] == 1)).sum()) for j in range(2, 7)] for k in (0, 1)],
                "first_complete": bootstrap(x, papers, main_groups, family=True),
                "first_all": bootstrap(x, papers, (first >= 2).astype(int)),
                "union_all": bootstrap(x, papers, (union >= 2).astype(int)),
                "complete_and_valid": bootstrap(x, papers, np.where(valid.all(axis=1), main_groups, -1)),
                "changed_in_groups": [int(change[main_groups == k].sum()) for k in [0, 1]],
                "large_change_all": {str(h): int(np.sum(mh >= h - EPS)) for h in (.1, .25, .5)},
            }
            analyses[name] = ans
            all_readers.append(x)
        analyses["mistral_minus_qwen"] = bootstrap(all_readers[1] - all_readers[0], papers, all_g)
        out["methods"][cohort] = analyses
    out["cutoffs"] = cutoff_comparison(keys, labels, papers)
    out["inputs"] = dict(sorted(FILES.items()))
    return out


def canonical(x):
    """Round below reporting precision for library-independent comparison."""
    if isinstance(x, dict):
        return {k: canonical(v) for k, v in x.items() if k != "numpy"}
    if isinstance(x, list):
        return [canonical(v) for v in x]
    return round(x, 10) if isinstance(x, float) else x


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rebuild the supplement files instead of checking them")
    args = parser.parse_args()
    out = compute()
    table = render_report(out)
    summary = BASE / "summary.json"
    report = BASE / "README.md"
    if args.write:
        summary.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        report.write_text(table, encoding="utf-8")
        print("Wrote analysis/summary.json and analysis/README.md.")
        return
    if canonical(out) != canonical(json.loads(summary.read_text(encoding="utf-8"))):
        raise SystemExit("Statistics or input file checksums differ from the archived supplement.")
    if report.read_text(encoding="utf-8") != table:
        raise SystemExit("Subgroup and cutoff tables differ from analysis/README.md.")
    print("Verified 609-question subgroups, 4 cutoff comparisons on 657 questions, and input checksums.")


if __name__ == "__main__":
    main()
