#!/usr/bin/env python
"""S33: journal-style figures (serif CJK, grayscale/hatch, thin frames), 300 dpi.

  fig1_pipeline.png        method overview
  fig2_mm_main.png         MM test Hit@1 with bootstrap CIs (strict1, none/gen slots)
  fig3_qasper_expanded.png QASPER expanded (n=1241) grouped bars
  fig4_length_strata.png   Hit@1 by document length strata
  fig5_unanswerable.png    three-tier behavior on native unanswerable questions

Usage: python -I s33_make_figures.py <outdir>
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

plt.rcParams.update({
    "font.family": ["Noto Serif CJK SC", "DejaVu Serif"],
    "font.size": 9,
    "axes.unicode_minus": False,
    "axes.linewidth": 0.8,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.major.size": 3,
    "ytick.major.size": 3,
})

INK = "black"
C_BASE = "#d9d9d9"      # 传统检索基线：浅灰
C_ZS = "#8c8c8c"        # 零样本：中灰
C_FT = "white"          # 微调：白底黑边 + 斜线填充
HATCH_FT = "///"
EDGE = "black"


def _style(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_linewidth(0.8)


def fig1(out):
    fig, ax = plt.subplots(figsize=(6.4, 2.3))
    ax.axis("off")
    boxes = [
        (0.015, 0.22, 0.205, 0.60, "证据层\nPDF 逐页解析\nBM25 + TF-IDF\nRRF 融合 Top-20", "white"),
        (0.275, 0.22, 0.215, 0.60, "排序层\nCross-Encoder\n(问题, 答案, 证据)\n重排 Top-k", "#efefef"),
        (0.545, 0.22, 0.205, 0.60, "诊断层\n删除 / 替换 /\n良性增补\n三类证据干预", "white"),
        (0.810, 0.22, 0.175, 0.60, "输出\n证据定位指标\n引用依赖判定\n拒答决策", "#efefef"),
    ]
    for x, y, w, h, t, fc in boxes:
        ax.add_patch(plt.Rectangle((x, y), w, h, fc=fc, ec=EDGE, lw=0.9))
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8.5, color=INK)
    for x0, x1 in ((0.222, 0.273), (0.492, 0.543), (0.752, 0.808)):
        ax.add_patch(FancyArrowPatch((x0, 0.52), (x1, 0.52), arrowstyle="-|>",
                                     mutation_scale=10, color=EDGE, lw=0.9))
    ax.text(0.385, 0.10, "训练：QASPER evidence 段落 → 60,918 样本（金标 / 生成 / 无答案三槽）",
            ha="center", fontsize=8, color=INK)
    ax.add_patch(FancyArrowPatch((0.385, 0.15), (0.385, 0.21), arrowstyle="-|>",
                                 mutation_scale=9, color=EDGE, lw=0.8))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    fig.savefig(os.path.join(out, "fig1_pipeline.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig2(out):
    data = [
        ("BM25",                    0.396, (0.271, 0.542), C_BASE, None),
        ("Dense",                   0.333, (0.208, 0.479), C_BASE, None),
        ("RRF",                     0.375, (0.250, 0.521), C_BASE, None),
        ("零样本 CE（none）",        0.583, (0.438, 0.729), C_ZS,   None),
        ("QASPER-only 微调（none）",  0.479, (0.333, 0.625), C_FT,   HATCH_FT),
        ("混合微调（none）",          0.458, (0.313, 0.604), C_FT,   HATCH_FT),
        ("QASPER-only 微调（gen）",   0.479, (0.333, 0.625), C_FT,   HATCH_FT),
        ("混合微调（gen）",           0.479, (0.333, 0.625), C_FT,   HATCH_FT),
    ]
    fig, ax = plt.subplots(figsize=(5.8, 3.0))
    ypos = range(len(data))[::-1]
    for y, (name, v, (lo, hi), fc, hz) in zip(ypos, data):
        ax.barh(y, v, height=0.62, facecolor=fc, edgecolor=EDGE, lw=0.8, hatch=hz)
        ax.errorbar(v, y, xoff=None)
        ax.plot([lo, hi], [y, y], color=EDGE, lw=0.9)
        ax.plot([lo, lo], [y - 0.13, y + 0.13], color=EDGE, lw=0.9)
        ax.plot([hi, hi], [y - 0.13, y + 0.13], color=EDGE, lw=0.9)
        ax.text(v + 0.015, y, f"{v:.3f}", va="center", fontsize=8, color=INK)
    ax.set_yticks(list(ypos)); ax.set_yticklabels([d[0] for d in data], fontsize=8.5)
    ax.set_xlim(0, 0.80)
    ax.set_xlabel("Hit@1（strict1 gold；误差线为 95% bootstrap CI）", fontsize=9)
    _style(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig2_mm_main.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig3(out):
    data = [
        ("BM25",   0.206, 0.546, 0.365),
        ("TF-IDF", 0.210, 0.544, 0.366),
        ("RRF",    0.214, 0.558, 0.370),
        ("零样本 CE", 0.331, 0.693, 0.487),
        ("混合微调", 0.456, 0.745, 0.582),
    ]
    metrics = ("Hit@1", "Hit@5", "MRR")
    fills = ("white", "#c8c8c8", "#5a5a5a")
    hatches = ("", "///", "")
    x = range(len(data)); w = 0.26
    fig, ax = plt.subplots(figsize=(5.8, 2.7))
    for i, metric in enumerate(metrics):
        offs = (i - 1) * w
        vals = [d[1][i] if isinstance(d[1], tuple) else d[i] for d in
                [(n, (a, b, c)) for n, a, b, c in data]]
        xs = [xi + offs for xi in x]
        ax.bar(xs, vals, width=w * 0.92, facecolor=fills[i], edgecolor=EDGE,
               lw=0.7, hatch=hatches[i], label=metric)
    ax.set_xticks(list(x)); ax.set_xticklabels([d[0] for d in data], fontsize=8.5)
    ax.set_ylabel("指标值", fontsize=9); ax.set_ylim(0, 0.82)
    ax.legend(fontsize=8, frameon=True, edgecolor=EDGE, ncol=3, loc="upper left",
              handlelength=1.4, columnspacing=1.0)
    _style(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig3_qasper_expanded.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig4(out):
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    groups = ("≤20", "21–100", ">100")
    mm = (0.720, 0.467, 0.300)
    qp = (0.612, None, 0.225)
    x = range(len(groups)); w = 0.30
    b1x = [xi - w / 2 - 0.01 for xi in x]
    b2x = [xi + w / 2 + 0.01 for xi in x]
    ax.bar(b1x, mm, width=w, facecolor="#5a5a5a", edgecolor=EDGE, lw=0.7,
           label="MMLongBench（页）")
    for xi, v in zip(b1x, mm):
        ax.text(xi, v + 0.015, f"{v:.2f}", ha="center", fontsize=8, color=INK)
    for xi, v in zip(b2x, qp):
        if v is None:
            ax.text(xi, 0.02, "—", ha="center", fontsize=8, color=INK)
            continue
        ax.bar(xi, v, width=w, facecolor="white", edgecolor=EDGE, lw=0.7,
               hatch="///", label="QASPER 扩展（段）" if xi == b2x[0] else None)
        ax.text(xi, v + 0.015, f"{v:.2f}", ha="center", fontsize=8, color=INK)
    ax.set_xticks(list(x)); ax.set_xticklabels(groups, fontsize=9)
    ax.set_xlabel("文档（段落）长度分档", fontsize=9)
    ax.set_ylabel("Hit@1", fontsize=9); ax.set_ylim(0, 0.85)
    ax.legend(fontsize=8, frameon=True, edgecolor=EDGE, loc="upper right",
              handlelength=1.6)
    _style(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig4_length_strata.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig5(out):
    fig, ax = plt.subplots(figsize=(5.8, 1.35))
    segs = [("实质弃答", 50.0, "#8c8c8c", ""),
            ("无依据作答", 42.9, "white", "///"),
            ("空/无效", 7.1, "#d9d9d9", "")]
    left = 0.0
    for name, v, fc, hz in segs:
        ax.barh(0, v, left=left, height=0.6, facecolor=fc, edgecolor=EDGE, lw=0.8, hatch=hz)
        txt_color = "white" if fc == "#8c8c8c" else INK
        ax.text(left + v / 2, 0, f"{name}\n{v:.1f}%", ha="center", va="center",
                fontsize=8.5, color=txt_color)
        left += v
    ax.set_xlim(0, 100); ax.set_ylim(-0.55, 0.55); ax.axis("off")
    ax.text(50, -0.75, "字面拒答 0%（28 道可评测原生不可回答题，qwen-plus，温度 0）",
            ha="center", fontsize=8, color=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig5_unanswerable.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def main(out):
    os.makedirs(out, exist_ok=True)
    fig1(out)
    fig2(out)
    fig3(out)
    fig4(out)
    fig5(out)
    print("figures written to", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../figures")
