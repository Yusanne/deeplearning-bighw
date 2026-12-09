#!/usr/bin/env python
"""S33: generate report figures (PNG, 300dpi, CJK font) from frozen result JSONs.

Figures:
  fig1_pipeline.png   method overview (three-layer diagram)
  fig2_mm_main.png    MM test Hit@1 with bootstrap CIs, strict1 gold, none-slot fair + gen rows
  fig3_qasper_expanded.png  QASPER expanded (n=1241) Hit@1/Hit@5/MRR, none slot
  fig4_length_strata.png    Hit@1 by document length strata (MM mixed + QASPER expanded)
  fig5_unanswerable.png     three-tier behavior on native unanswerable questions

Usage: python -I s33_make_figures.py <outdir>
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.rcParams["font.family"] = ["Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

INK = "#1a1a1a"
BLUE = "#4477AA"
LIGHT = "#A8C6E8"
ORANGE = "#CC6677"
GRAY = "#9a9a9a"

OUT_MM = {
    "BM25": (0.396, 0.667, 0.518),
    "Dense": (0.333, 0.688, 0.490),
    "RRF": (0.375, 0.688, 0.516),
    "零样本 CE（none）": (0.583, 0.750, 0.639),
    "QASPER-only 微调（none）": (0.479, 0.750, 0.590),
    "混合微调（none）": (0.458, 0.729, 0.573),
    "QASPER-only 微调（gen）": (0.479, 0.750, 0.601),
    "混合微调（gen）": (0.479, 0.729, 0.585),
}
EXPANDED = {
    "BM25": (0.206, 0.546, 0.365),
    "TF-IDF": (0.210, 0.544, 0.366),
    "RRF": (0.214, 0.558, 0.370),
    "零样本 CE": (0.331, 0.693, 0.487),
    "混合微调": (0.456, 0.745, 0.582),
}


def fig1(out):
    fig, ax = plt.subplots(figsize=(8.6, 3.4))
    ax.axis("off")
    boxes = [
        (0.02, 0.30, 0.20, 0.44, "证据层\nPDF 逐页解析\nBM25 + TF-IDF\nRRF 融合 Top-20", "#dbe6f4"),
        (0.28, 0.30, 0.22, 0.44, "排序层\nCross-Encoder\n(问题, 答案, 证据)\n重排 Top-k", "#c9dcf0"),
        (0.56, 0.30, 0.20, 0.44, "诊断层\n删除 / 替换 /\n良性增补三类\n证据干预", "#f2dede"),
        (0.82, 0.30, 0.16, 0.44, "输出\n证据定位指标\n引用依赖判定\n拒答决策", "#e8e8e8"),
    ]
    for x, y, w, h, t, c in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012",
                                    fc=c, ec=INK, lw=1.0))
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=9.5, color=INK)
    for x0, x1 in ((0.225, 0.275), (0.505, 0.555), (0.765, 0.815)):
        ax.add_patch(FancyArrowPatch((x0, 0.52), (x1, 0.52), arrowstyle="-|>",
                                     mutation_scale=14, color=INK, lw=1.2))
    ax.text(0.385, 0.16, "训练：QASPER evidence 段落 → 60,918 样本（金标/生成/无答案三槽）",
            ha="center", fontsize=9, color=INK)
    ax.add_patch(FancyArrowPatch((0.385, 0.20), (0.385, 0.29), arrowstyle="-|>",
                                 mutation_scale=12, color=GRAY, lw=1.0))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig1_pipeline.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def _bars(ax, data, ci=None, colors=None, ylabel=""):
    names = list(data)
    vals = [data[k][0] for k in names]
    ypos = range(len(names))[::-1]
    for y, k, v in zip(ypos, names, vals):
        c = (colors or {}).get(k, BLUE)
        ax.barh(y, v, height=0.62, color=c, ec="white", lw=0.6)
        ax.text(v + 0.012, y, f"{v:.3f}", va="center", fontsize=9, color=INK)
    if ci:
        for y, k in zip(ypos, names):
            lo, hi = ci[k]
            ax.plot([lo, hi], [y, y], color=INK, lw=1.1)
            ax.plot([lo, lo], [y - 0.14, y + 0.14], color=INK, lw=1.1)
            ax.plot([hi, hi], [y - 0.14, y + 0.14], color=INK, lw=1.1)
    ax.set_yticks(ypos); ax.set_yticklabels(names, fontsize=9.5)
    ax.set_xlim(0, 0.85); ax.set_xlabel(ylabel, fontsize=9.5)
    ax.spines[["top", "right"]].set_visible(False)


def fig2(out, ci):
    data = {k: (v[0],) for k, v in OUT_MM.items()}
    ci_mm = {k: ci[k] for k in data if k in ci}
    fig, ax = plt.subplots(figsize=(7.6, 3.9))
    names = list(data)
    ypos = range(len(names))[::-1]
    for y, k, v in zip(ypos, names, [data[k][0] for k in names]):
        c = ORANGE if "微调" in k else (GRAY if k in ("BM25", "Dense", "RRF") else BLUE)
        ax.barh(y, v, height=0.62, color=c, ec="white", lw=0.6)
        ax.text(v + 0.012, y, f"{v:.3f}", va="center", fontsize=9, color=INK)
    for y, k in zip(ypos, names):
        if k in ci_mm:
            lo, hi = ci_mm[k]
            ax.plot([lo, hi], [y, y], color=INK, lw=1.1)
            ax.plot([lo, lo], [y - 0.14, y + 0.14], color=INK, lw=1.1)
            ax.plot([hi, hi], [y - 0.14, y + 0.14], color=INK, lw=1.1)
    ax.set_yticks(ypos); ax.set_yticklabels(names, fontsize=9.5)
    ax.set_xlim(0, 0.85); ax.set_xlabel("Hit@1（strict1 gold；误差线为 95% bootstrap CI）", fontsize=9.5)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig2_mm_main.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig3(out):
    data = {k: v for k, v in EXPANDED.items()}
    names = list(data)
    x = range(len(names))
    w = 0.26
    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    for i, (metric, c) in enumerate((("Hit@1", BLUE), ("Hit@5", LIGHT), ("MRR", ORANGE))):
        vals = [data[k][i] for k in names]
        ax.bar([xi + (i - 1) * w for xi in x], vals, width=w, color=c,
               ec="white", lw=0.5, label=metric)
        for xi, v in zip(x, vals):
            ax.text(xi + (i - 1) * w, v + 0.012, f"{v:.2f}", ha="center", fontsize=7.5, color=INK)
    ax.set_xticks(x); ax.set_xticklabels(names, fontsize=9.5)
    ax.set_ylabel("指标值", fontsize=9.5); ax.set_ylim(0, 0.85)
    ax.legend(fontsize=9, frameon=False, ncol=3, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig3_qasper_expanded.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig4(out):
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    groups = ("≤20", "21–100", ">100")
    mm = (0.720, 0.467, 0.300)
    qp = (0.612, None, 0.225)
    x = range(len(groups)); w = 0.32
    b1 = ax.bar([xi - w / 2 for xi in x], mm, width=w, color=BLUE, ec="white", lw=0.5,
                label="MMLongBench（页，混合模型）")
    qp_x = [xi + w / 2 for xi in x]
    qp_v = [v if v is not None else 0 for v in qp]
    b2 = ax.bar(qp_x, qp_v, width=w, color=ORANGE, ec="white", lw=0.5,
                label="QASPER 扩展（段，混合模型）")
    for xi, v in zip([xi - w / 2 for xi in x], mm):
        ax.text(xi, v + 0.015, f"{v:.2f}", ha="center", fontsize=9, color=INK)
    for xi, v, have in zip(qp_x, qp_v, qp):
        if have is None:
            ax.text(xi, 0.015, "无对应分层", ha="center", fontsize=8, color=GRAY, rotation=90)
        else:
            ax.text(xi, v + 0.015, f"{v:.2f}", ha="center", fontsize=9, color=INK)
    ax.set_xticks(x); ax.set_xticklabels([f"{g}（n 见正文）" for g in groups], fontsize=9.5)
    ax.set_ylabel("Hit@1", fontsize=9.5); ax.set_ylim(0, 0.85)
    ax.legend(fontsize=9, frameon=False, loc="upper right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig4_length_strata.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig5(out):
    fig, ax = plt.subplots(figsize=(7.2, 1.5))
    segs = [("实质弃答", 50.0, "#4477AA"), ("无依据作答", 42.9, "#CC6677"),
            ("空/无效", 7.1, "#BBBBBB"), ("字面拒答", 0.0, "#DDDDDD")]
    left = 0.0
    for name, v, c in segs:
        if v <= 0:
            continue
        ax.barh(0, v, left=left, height=0.55, color=c, ec="white", lw=1.2,
                label=f"{name} {v:.1f}%")
        ax.text(left + v / 2, 0, f"{name}\n{v:.1f}%", ha="center", va="center",
                fontsize=9, color=INK if c != "#CC6677" else "white")
        left += v
    ax.set_xlim(0, 100); ax.set_ylim(-0.6, 0.6); ax.axis("off")
    ax.legend(fontsize=8.5, frameon=False, ncol=4, loc="upper center",
              bbox_to_anchor=(0.5, -0.02))
    ax.set_title("28 道可评测原生不可回答题的三层行为分布（qwen-plus）", fontsize=9.5, color=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig5_unanswerable.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def main(out):
    os.makedirs(out, exist_ok=True)
    fig1(out)
    ci = {}
    # bootstrap CIs for MM Hit@1 from final_main_results.md (strict1)
    ci_path = "results/final_main_results.md"
    if os.path.exists(ci_path):
        import re
        for line in open(ci_path, encoding="utf-8"):
            m = re.match(r"\| MMLongBench-Doc / test \| (.+?) \| 48 \| ([\d.]+) \[([\d.]+), ([\d.]+)\]", line)
            if m:
                ci[m.group(1).strip()] = (float(m.group(3)), float(m.group(4)))
    name_map = {
        "BM25": "BM25", "Dense MiniLM": "Dense", "RRF (BM25+TF-IDF)": "RRF",
        "Zero-shot Cross-Encoder (none)": "零样本 CE（none）",
        "QASPER-only reranker (none)": "QASPER-only 微调（none）",
        "Mixed reranker (none)": "混合微调（none）",
        "QASPER-only reranker (gen)": "QASPER-only 微调（gen）",
        "Mixed reranker (gen)": "混合微调（gen）",
    }
    ci2 = {name_map[k]: v for k, v in ci.items() if k in name_map}
    fig2(out, ci2)
    fig3(out)
    fig4(out)
    fig5(out)
    print("figures written to", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../figures")
