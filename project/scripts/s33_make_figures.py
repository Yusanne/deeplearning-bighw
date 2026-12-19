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
import csv
from pathlib import Path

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
ROSE = "#A66E7F"        # 豆沙：微调/具体非拒答输出（莫兰迪）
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
    box(0.375, 0.40, 0.185, 0.50, "排序层", ["Cross-Encoder", "s(q, a, e) 打分", "重排 → Top-5 证据"], "#DCE4D6")
    box(0.585, 0.40, 0.235, 0.50, "诊断层（证据依赖）",
        ["自动筛选：冗余 / 冲突候选", "四证据条件干预：", "原始 · 删除 · 替换 · 良性", "行为判定 → 门控"], "#EAD6DC", hfull=True)
    box(0.845, 0.40, 0.150, 0.50, "输出", ["证据定位指标", "证据依赖观察", "重检索 / 拒答"], "#EAE7E1")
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
    """双面板主结果；点估计和 CI 直接读取自动生成的最终结果 CSV。"""
    root = Path(__file__).resolve().parents[1]
    with (root / "results/final_main_results.csv").open(encoding="utf-8", newline="") as f:
        source = list(csv.DictReader(f))

    def rows(dataset, methods, labels):
        selected = {r["method"]: r for r in source if r["dataset"] == dataset}
        out = []
        for method, label in zip(methods, labels):
            r = selected[method]
            ci = json.loads(r["hit1_ci95"])
            out.append((label, float(r["hit1"]), (float(ci[0]), float(ci[1]))))
        return out

    mm = rows("MMLongBench-Doc", [
        "BM25", "Dense MiniLM", "Dense BGE-M3 (2024)", "RRF (BM25+TF-IDF)",
        "Zero-shot Cross-Encoder (none)", "BGE-Reranker-v2-m3 (none)",
        "Qwen3-Reranker-8B (none)", "QASPER-only reranker (none)",
        "Mixed reranker (none)"], [
        "BM25", "Dense MiniLM", "Dense BGE-M3", "RRF", "零样本 CE",
        "BGE 重排器", "Qwen3（8B）", "QASPER-only", "混合微调"])
    qp = rows("QASPER-expanded", [
        "BM25", "RRF (BM25+TF-IDF)", "Zero-shot Cross-Encoder",
        "BGE-Reranker-v2-m3", "Qwen3-Reranker-8B", "Mixed reranker"], [
        "BM25", "RRF", "CE", "BGE", "Qwen3", "Mixed"])

    fig, (axa, axb) = plt.subplots(1, 2, figsize=(7.6, 3.35),
                                   gridspec_kw={"width_ratios": [1.15, 1]})
    ypos = range(len(mm))[::-1]
    for y, (name, v, (lo, hi)) in zip(ypos, mm):
        fc = ("#8c9ec4" if name == "零样本 CE" else
              ("#c99bb1" if name in ("QASPER-only", "混合微调") else
               ("#9d8bb5" if name == "BGE 重排器" else
                ("#5f819f" if name == "Qwen3（8B）" else "#d9d9d9"))))
        axa.barh(y, v, height=0.62, facecolor=fc, edgecolor=EDGE, lw=0.8)
        axa.plot([lo, hi], [y, y], color=EDGE, lw=0.9)
        axa.plot([lo, lo], [y - 0.12, y + 0.12], color=EDGE, lw=0.9)
        axa.plot([hi, hi], [y - 0.12, y + 0.12], color=EDGE, lw=0.9)
    axa.set_yticks(list(ypos)); axa.set_yticklabels([d[0] for d in mm], fontsize=8.5)
    axa.set_xlim(0, 0.80); axa.set_xlabel("Hit@1", fontsize=9)
    axa.set_title("(a) MMLongBench-Doc（n=48）", fontsize=9.5)
    _style(axa)

    xpos = range(len(qp))
    for xi, (name, v, (lo, hi)) in zip(xpos, qp):
        fc = ("#8c9ec4" if name == "零样本 CE" else
              ("#c99bb1" if name == "Mixed" else
               ("#9d8bb5" if name == "BGE" else
                ("#5f819f" if name == "Qwen3" else "#d9d9d9"))))
        axb.bar(xi, v, width=0.6, facecolor=fc, edgecolor=EDGE, lw=0.8)
        axb.errorbar(xi, v, yerr=[[v - lo], [hi - v]], color=EDGE, lw=0.9, capsize=3)
    axb.set_xticks(list(xpos)); axb.set_xticklabels([d[0] for d in qp], fontsize=8.5)
    axb.set_xlim(-0.6, len(qp) - 0.4); axb.set_ylim(0, 0.55)
    axb.set_ylabel("Hit@1", fontsize=9)
    axb.set_title("(b) QASPER 扩展 test（n=1,241）", fontsize=9.5)
    _style(axb)

    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig2_main_two_panel.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig4(out):
    """双面板长度分层：(a) MM 页 (b) QASPER 扩展段。"""
    fig, (axa, axb) = plt.subplots(1, 2, figsize=(6.6, 2.6), sharey=True)
    groups_mm = ("≤20\nn=25", "21–100\nn=30", ">100\nn=10")
    groups_q = ("≤20\nn=85", "21–100\nn=1,116", ">100\nn=40")
    mm = (0.720, 0.467, 0.300)
    axa.bar(groups_mm, mm, width=0.55, facecolor=BLUE, edgecolor=EDGE, lw=0.8)
    for xi, v in enumerate(mm):
        axa.text(xi, v + 0.015, f"{v:.2f}", ha="center", fontsize=8.5, color=INK)
    axa.set_title("(a) MMLongBench（页，dev+test 合并）", fontsize=9.5)
    axa.set_ylabel("Hit@1", fontsize=9)
    axa.set_ylim(0, 0.85)

    qp = (0.612, 0.453, 0.225)
    axb.bar(groups_q, qp, width=0.55, facecolor=ROSE, edgecolor=EDGE, lw=0.8)
    for xi, v in enumerate(qp):
        axb.text(xi, v + 0.015, f"{v:.2f}", ha="center", fontsize=8.5, color=INK)
    axb.set_title("(b) QASPER 官方 test 扩展（段，n=1,241）", fontsize=9.5)
    axb.set_ylim(0, 0.85)

    for a in (axa, axb):
        a.set_xlabel("文档（段落）长度分档", fontsize=8.5)
        _style(a)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig3_length_two_panel.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def main(out):
    os.makedirs(out, exist_ok=True)
    fig1(out)
    fig2(out)
    fig4(out)
    print("figures written to", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../figures")
