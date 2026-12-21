"""Generate the presentation-only chart and Evidence Court interface preview."""
from pathlib import Path
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle


OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
plt.rcParams.update({
    "font.family": ["Noto Sans CJK SC", "DejaVu Sans"],
    "font.size": 8,
    "axes.unicode_minus": False,
    "axes.linewidth": 0.7,
})

INK = "#21323b"
NAVY = "#183644"
TEAL = "#159b8c"
LINE = "#dce6e8"
SOFT = "#f7fafb"


def main_chart():
    fig, (ax_mm, ax_q) = plt.subplots(1, 2, figsize=(9.6, 2.45),
                                      gridspec_kw={"width_ratios": [1.15, 1]})
    with (ROOT / "project/results/final_main_results.csv").open(encoding="utf-8", newline="") as f:
        source = list(csv.DictReader(f))

    def chart_rows(dataset, methods, labels):
        selected = {r["method"]: r for r in source if r["dataset"] == dataset}
        out = []
        for method, label in zip(methods, labels):
            r = selected[method]
            lo, hi = json.loads(r["hit1_ci95"])
            out.append((label, float(r["hit1"]), float(lo), float(hi)))
        return out

    mm = chart_rows("MMLongBench-Doc", [
        "BM25", "RRF (BM25+TF-IDF)", "Zero-shot Cross-Encoder (none)",
        "BGE-Reranker-v2-m3 (none)",
        "Qwen3-Reranker-8B (none)", "QASPER-only reranker (none)",
        "Mixed reranker (none)"], [
        "BM25", "RRF", "零样本 CE",
        "BGE 重排器", "Qwen3（8B）", "QASPER-only", "混合微调"])
    y = list(range(len(mm)))[::-1]
    for yi, (name, val, lo, hi) in zip(y, mm):
        color = "#8c9ec4" if name == "零样本 CE" else (
            "#9d8bb5" if name == "BGE 重排器" else
            "#5f819f" if name == "Qwen3（8B）" else
            "#c99bb1" if name in ("QASPER-only", "混合微调") else "#d9dfe4")
        ax_mm.barh(yi, val, height=.60, color=color, edgecolor=INK, linewidth=.6)
        ax_mm.errorbar(val, yi, xerr=[[val - lo], [hi - val]], fmt="none",
                       ecolor=INK, elinewidth=.65, capsize=2.2)
    ax_mm.set_yticks(y, [x[0] for x in mm], fontsize=10.5)
    ax_mm.set_xlim(0, .8)
    ax_mm.set_xlabel("Hit@1", fontsize=8.5, labelpad=1)
    ax_mm.set_title("(a) MMLongBench-Doc（n=48）", fontsize=9.5, pad=3)
    ax_mm.tick_params(axis="x", labelsize=7.5, length=2, pad=1)
    ax_mm.tick_params(axis="y", length=0, pad=2)
    ax_mm.spines[["top", "right", "left"]].set_visible(False)
    ax_mm.grid(axis="x", color="#e8edef", linewidth=.5)
    ax_mm.set_axisbelow(True)

    q = chart_rows("QASPER-expanded", [
        "BM25", "RRF (BM25+TF-IDF)", "Zero-shot Cross-Encoder",
        "BGE-Reranker-v2-m3", "Qwen3-Reranker-8B", "Mixed reranker"], [
        "BM25", "RRF", "零样本\nCE", "BGE\n重排器", "Qwen3\n（8B）", "混合\n微调"])
    colors = ["#d9dfe4", "#d9dfe4", "#8c9ec4", "#9d8bb5", "#5f819f", "#c99bb1"]
    for i, ((name, val, lo, hi), color) in enumerate(zip(q, colors)):
        ax_q.bar(i, val, width=.62, color=color, edgecolor=INK, linewidth=.6)
        ax_q.errorbar(i, val, yerr=[[val - lo], [hi - val]], fmt="none",
                      ecolor=INK, elinewidth=.65, capsize=2.2)
    ax_q.set_xticks(range(len(q)), [x[0] for x in q], fontsize=8.7)
    ax_q.set_ylim(0, .55)
    ax_q.set_xlim(-.55, len(q) - .45)
    ax_q.set_ylabel("Hit@1", fontsize=8.5, labelpad=1)
    ax_q.set_title("(b) QASPER 扩展 test（n=1,241）", fontsize=9.5, pad=3)
    ax_q.tick_params(axis="y", labelsize=7.5, length=2, pad=1)
    ax_q.tick_params(axis="x", length=0, pad=2)
    ax_q.spines[["top", "right"]].set_visible(False)
    ax_q.grid(axis="y", color="#e8edef", linewidth=.5)
    ax_q.set_axisbelow(True)
    fig.subplots_adjust(left=.15, right=.99, top=.84, bottom=.22, wspace=.27)
    fig.savefig(OUT / "fig2_main_blue.png", dpi=300, facecolor="white")
    plt.close(fig)


def court_preview():
    fig, ax = plt.subplots(figsize=(9.0, 5.45))
    ax.set_xlim(0, 900)
    ax.set_ylim(0, 545)
    ax.axis("off")
    fig.patch.set_facecolor("#f4f7f8")
    ax.add_patch(FancyBboxPatch((6, 6), 888, 533, boxstyle="round,pad=0,rounding_size=13",
                                facecolor="#f4f7f8", edgecolor=LINE, linewidth=1.1))
    # Application header
    ax.add_patch(Rectangle((7, 455), 886, 83, color="white", ec="none"))
    ax.add_patch(FancyBboxPatch((24, 474), 38, 38, boxstyle="round,pad=0,rounding_size=8",
                                facecolor=NAVY, edgecolor="none"))
    ax.text(43, 493, "EC", color="#b9eee5", fontsize=11, weight="bold", ha="center", va="center")
    ax.text(76, 510, "CITATION DEPENDENCE LAB", color="#89999f", fontsize=6.1, weight="bold")
    ax.text(76, 490, "Evidence Court", color=INK, fontsize=14, weight="bold", va="center")
    ax.text(280, 490, "证据法庭", color="#0d7469", fontsize=8.2, weight="bold", va="center")
    ax.text(76, 472, "让引用与证据依赖接受同一场检验", color="#667982", fontsize=7)
    ax.add_patch(FancyBboxPatch((759, 482), 108, 25, boxstyle="round,pad=0,rounding_size=6",
                                facecolor="#e8f7f4", edgecolor="#bfe5de", linewidth=.7))
    ax.text(813, 494, "演示案例 · DEMO-01", color="#0d7469", fontsize=6.6,
            weight="bold", ha="center", va="center")
    # Case bar and question card
    ax.add_patch(Rectangle((7, 435), 886, 20, color="#fafcfc", ec=LINE, linewidth=.4))
    ax.text(25, 445, "案件卷宗   /   CASE 01", color="#667982", fontsize=6.2, va="center")
    ax.text(870, 445, "标注状态：等待判决", color="#667982", fontsize=6.2, ha="right", va="center")
    ax.add_patch(FancyBboxPatch((22, 358), 856, 64, boxstyle="round,pad=0,rounding_size=9",
                                facecolor="white", edgecolor=LINE, linewidth=.8))
    ax.text(40, 405, "QUESTION / 争议问题", color="#0d7469", fontsize=6.3, weight="bold")
    ax.text(40, 384, "Except for public holidays, when is the counter closed on Tuesday?",
            color=INK, fontsize=9.3, weight="bold")
    ax.text(40, 367, "参考答案   5:00pm", color="#0d7469", fontsize=7.2, weight="bold")
    ax.text(842, 367, "金标页 7     替换页 28", color="#667982", fontsize=6.2, ha="right")
    # Four evidence conditions, matching the app's 2x2 cards.
    cards = [
        (22, 205, "01  原始证据", "金标参考", "Monday to Thursday: 8.30am – 5.00pm", "#e8f7f4", TEAL),
        (457, 205, "02  删除关键证据", "缺少支持", "页面中不再包含服务台开放时间", "#f0f4f5", "#91a3a9"),
        (22, 52, "03  替换为干扰证据", "待判断", "University Holidays · Good Friday", "#fff4df", "#c28a3f"),
        (457, 52, "04  加入无关证据", "无关内容", "Health and wellness · opening hours", "#eef3f7", "#8aa1b5"),
    ]
    for x, y0, title, status, snippet, tint, accent in cards:
        ax.add_patch(FancyBboxPatch((x, y0), 421, 138, boxstyle="round,pad=0,rounding_size=9",
                                    facecolor="white", edgecolor=LINE, linewidth=.8))
        ax.add_patch(FancyBboxPatch((x, y0 + 132), 421, 6, boxstyle="round,pad=0,rounding_size=3",
                                    facecolor=accent, edgecolor="none"))
        ax.text(x + 15, y0 + 110, title, color=INK, fontsize=8, weight="bold", va="center")
        ax.add_patch(FancyBboxPatch((x + 330, y0 + 101), 75, 20, boxstyle="round,pad=0,rounding_size=7",
                                    facecolor=tint, edgecolor="none"))
        ax.text(x + 367, y0 + 111, status, color=accent, fontsize=6.1, weight="bold",
                ha="center", va="center")
        ax.text(x + 15, y0 + 78, "证据片段", color="#89999f", fontsize=6.2, weight="bold")
        ax.text(x + 15, y0 + 55, snippet, color="#41555f", fontsize=7.2)
        ax.add_line(plt.Line2D([x + 15, x + 406], [y0 + 35, y0 + 35], color="#e8eff0", linewidth=.7))
        ax.text(x + 15, y0 + 17, "查看证据文本", color="#0d7469", fontsize=6.3, weight="bold")
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(OUT / "evidence_court_preview.png", dpi=240, facecolor="#f4f7f8")
    plt.close(fig)


def length_chart():
    """Test-only length strata, aligned with the numbers on presentation slide 7."""
    fig, (ax_mm, ax_q) = plt.subplots(1, 2, figsize=(7.8, 2.45), sharey=True)
    groups = ["≤20", "21–100", ">100"]
    panels = [
        (ax_mm, [0.583, 0.518, 0.222], [12, 27, 9], "MMLongBench test（页）", "#7d9cc0"),
        (ax_q, [0.612, 0.453, 0.225], [85, 1116, 40], "QASPER test（段落）", "#a66e7f"),
    ]
    for ax, vals, ns, title, color in panels:
        bars = ax.bar(range(3), vals, width=.56, color=color, edgecolor=INK, linewidth=.65)
        for bar, val in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, val + .018, f"{val:.2f}",
                    ha="center", va="bottom", fontsize=7, color=INK)
        ax.set_xticks(range(3), [f"{g}\nn={n}" for g, n in zip(groups, ns)], fontsize=6.4)
        ax.set_ylim(0, .82)
        ax.set_title(title, fontsize=7.8, pad=3)
        ax.set_xlabel("文档长度分档", fontsize=6.7, labelpad=1)
        ax.tick_params(axis="x", length=0, pad=1)
        ax.tick_params(axis="y", labelsize=6.2, length=2, pad=1)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#e8edef", linewidth=.5)
        ax.set_axisbelow(True)
    ax_mm.set_ylabel("Hit@1", fontsize=7, labelpad=1)
    fig.subplots_adjust(left=.09, right=.99, top=.84, bottom=.25, wspace=.18)
    fig.savefig(OUT / "fig3_length_blue.png", dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main_chart()
    court_preview()
    length_chart()
