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
BLUE = "#7D9CC0"        # 雾蓝：基线/弃答（莫兰迪）
ROSE = "#A66E7F"        # 豆沙：微调/无依据作答（莫兰迪）
PURPLE = "#9D8BB5"      # 雾紫（备用）
GREEN = "#AEBFA8"       # 灰绿：Hit@5/良性（莫兰迪）
EDGE = INK


def _style(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_linewidth(0.8)


def fig1(out):
    fig, ax = plt.subplots(figsize=(8.2, 3.7))
    ax.axis("off")

    def box(x, y, w, h, title, lines, tint, hfull=False):
        ax.add_patch(plt.Rectangle((x, y), w, h, fc=tint, ec=EDGE, lw=1.0))
        if not title:
            return
        if hfull:
            ax.text(x + w / 2, y + h - 0.075, title, ha="center", va="center",
                    fontsize=9.5, color=INK, fontweight="bold")
            for i, ln in enumerate(lines):
                ax.text(x + w / 2, y + h - 0.155 - i * 0.078, ln,
                        ha="center", va="center", fontsize=7.6, color=INK)
        else:
            ax.text(x + w / 2, y + h - 0.085, title, ha="center", va="center",
                    fontsize=9.5, color=INK, fontweight="bold")
            for i, ln in enumerate(lines):
                ax.text(x + w / 2, y + h - 0.175 - i * 0.088, ln,
                        ha="center", va="center", fontsize=7.8, color=INK)

    def arrow(x0, y0, x1, y1, dashed=False):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                     mutation_scale=11, color=EDGE, lw=0.9,
                                     linestyle="--" if dashed else "-"))

    # 主流程（上排）
    box(0.005, 0.40, 0.135, 0.50, "输入", ["长文档 PDF", "问题 q", "生成答案 a"], "#EAE7E1")
    box(0.165, 0.40, 0.185, 0.50, "证据层", ["PDF 逐页解析", "BM25 + TF-IDF 召回", "RRF 融合 → Top-20"], "#D8E1EC")
    box(0.375, 0.40, 0.185, 0.50, "排序层", ["Cross-Encoder", "s(q, a, e) 打分", "重排 → Top-5 + 引用"], "#DCE4D6")
    box(0.585, 0.40, 0.235, 0.50, "诊断层（引用依赖）",
        ["自动筛选：冗余 / 冲突候选", "四证据条件干预：", "原始 · 删除 · 替换 · 良性", "行为判定 → 门控"], "#EAD6DC", hfull=True)
    box(0.845, 0.40, 0.150, 0.50, "输出", ["证据定位指标", "引用依赖判定", "重检索 / 拒答"], "#EAE7E1")
    arrow(0.140, 0.65, 0.163, 0.65)
    arrow(0.350, 0.65, 0.373, 0.65)
    arrow(0.560, 0.65, 0.583, 0.65)
    arrow(0.820, 0.65, 0.843, 0.65)

    # 训练支路（下排，虚线接入排序层）
    box(0.165, 0.055, 0.40, 0.235, "",
        ["QASPER evidence 段落 → 60,918 样本", "三答案槽：金标（训练集）/ 生成 / 无答案"], "#EFE7DA")
    ax.text(0.365, 0.245, "训练支路", ha="center", fontsize=9.5, color=INK, fontweight="bold")
    ax.text(0.365, 0.165, "QASPER evidence 段落 → 60,918 样本", ha="center", fontsize=7.8, color=INK)
    ax.text(0.365, 0.095, "三答案槽：金标（训练集）/ 生成 / 无答案", ha="center", fontsize=7.8, color=INK)
    arrow(0.470, 0.29, 0.470, 0.393, dashed=True)
    ax.text(0.480, 0.335, "微调 Cross-Encoder", fontsize=8, color=INK, ha="left")

    # 冻结协议标注（右上）
    ax.text(0.920, 0.965, "冻结协议：划分 / 提示词 / 答案槽 / strict1 gold",
            fontsize=8, color=INK, ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.35", fc="#F2F0EA", ec=EDGE, lw=0.7))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    fig.savefig(os.path.join(out, "fig1_pipeline.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig2(out):
    data = [
        ("BM25",                    0.396, (0.271, 0.542), BLUE, None),
        ("Dense",                   0.333, (0.208, 0.479), BLUE, None),
        ("RRF",                     0.375, (0.250, 0.521), BLUE, None),
        ("零样本 CE（none）",        0.583, (0.438, 0.729), PURPLE, None),
        ("QASPER-only 微调（none）",  0.479, (0.333, 0.625), ROSE, None),
        ("混合微调（none）",          0.458, (0.313, 0.604), ROSE, None),
        ("QASPER-only 微调（gen）",   0.479, (0.333, 0.625), ROSE, None),
        ("混合微调（gen）",           0.479, (0.333, 0.625), ROSE, None),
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
    fills = (BLUE, GREEN, ROSE)
    hatches = ("", "", "")
    x = range(len(data)); w = 0.26
    fig, ax = plt.subplots(figsize=(5.8, 2.7))
    for i, metric in enumerate(metrics):
        offs = (i - 1) * w
        vals = [d[1][i] if isinstance(d[1], tuple) else d[i] for d in
                [(n, (a, b, c)) for n, a, b, c in data]]
        xs = [xi + offs for xi in x]
        ax.bar(xs, vals, width=w * 0.92, facecolor=fills[i], edgecolor=EDGE, lw=0.7, label=metric)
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
    ax.bar(b1x, mm, width=w, facecolor=BLUE, edgecolor=EDGE, lw=0.7,
           label="MMLongBench（页）")
    for xi, v in zip(b1x, mm):
        ax.text(xi, v + 0.015, f"{v:.2f}", ha="center", fontsize=8, color=INK)
    for xi, v in zip(b2x, qp):
        if v is None:
            ax.text(xi, 0.02, "—", ha="center", fontsize=8, color=INK)
            continue
        ax.bar(xi, v, width=w, facecolor=ROSE, edgecolor=EDGE, lw=0.7,
               label="QASPER 扩展（段）" if xi == b2x[0] else None)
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
    cats = ("字面拒答", "空 / 无效", "无依据作答", "实质弃答")
    counts = (0, 2, 12, 14)
    pcts = (0.0, 7.1, 42.9, 50.0)
    colors = ("#AEBFA8", "#CBBFA8", "#A66E7F", "#7D9CC0")
    fig, ax = plt.subplots(figsize=(5.6, 2.7))
    bars = ax.bar(cats, counts, width=0.52, color=colors, edgecolor=EDGE, lw=0.8)
    for rect, c, p in zip(bars, counts, pcts):
        ax.text(rect.get_x() + rect.get_width() / 2,
                rect.get_height() + 0.25, f"{c} 题\n({p:.1f}%)",
                ha="center", fontsize=8.5, color=INK)
    ax.set_ylabel("题数（n=28）", fontsize=9)
    ax.set_ylim(0, 17)
    ax.tick_params(labelsize=9)
    _style(ax)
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
