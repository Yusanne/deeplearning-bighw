"""Rebuild Figures 2 and 3 from released results. Figure 1 is the archived study schematic."""
import json
import os
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
PROJECT = OUT.parent / "project"
W = PROJECT / "results" / "workshop"
FONTS = Path(os.environ.get("NOTO_CJK_DIR", Path.home() / ".local/share/fonts"))
INK, MUTED, RULE = "#132C42", "#475B6E", "#C6D1DB"
BLUE, RED, TEAL = "#104E9B", "#A63B0B", "#066559"
S = 3


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(None)
def font(size, bold):
    name = "NotoSansCJK-" + ("Bold" if bold else "Regular") + ".ttc"
    return ImageFont.truetype(str(FONTS / name), size * S, index=2)


class Chart:
    def __init__(self, h):
        self.canvas = Image.new("RGB", (1000 * S, h * S), "white")
        self.pen = ImageDraw.Draw(self.canvas)

    def label(self, x, y, s, size=19, color=INK, bold=False, align="center"):
        f = font(size, bold)
        x0, y0, x1, y1 = self.pen.textbbox((0, 0), s, font=f)
        dx = {"left": x0, "center": (x0 + x1) / 2, "right": x1}[align]
        self.pen.text((x*S-dx, y*S-(y0+y1)/2), s, fill=color, font=f)

    def line(self, x0, y0, x1, y1, color=RULE, width=1):
        self.pen.line((x0*S, y0*S, x1*S, y1*S), fill=color, width=round(width*S))

    def box(self, x0, y0, x1, y1, color):
        self.pen.rectangle((x0*S, y0*S, x1*S, y1*S), fill=color)

    def save(self, stem):
        self.canvas.save(OUT / (stem + ".png"), dpi=(450, 450))


def design():
    qid = "00c443f8d32d6baf7c7cea8f4ca9fa749532ccfd"
    rows = load(PROJECT / "data_splits/eval_qasper_test1241.json")["test"]
    example = next(r for r in rows if r["question_id"] == qid)
    assert example["paper_id"] == "1612.00866" and example["answer"] == "English"
    gold, = example["evidence_pages"]
    runs = ["answers/validation", "replication/validation", "answers/budget", "replication/budget"]
    cells = ["bm25", "bm25_by_mixed", "mixed_by_bm25", "mixed"]
    with (W / "answers/validation/assignments.jsonl").open(encoding="utf-8") as f:
        orders = {r["config"]: r["retrieval_top5"] for r in map(json.loads, f) if r["question_id"] == qid}
    for run in runs:
        data = load(W / run / "scores.json")
        scores = next(r["scores"] for r in data["rows"] if r["qid"] == qid)
        for metric, expected in [("answer_f1", [0, 0, 1, 1]), ("refused", [1, 1, 0, 0])]:
            assert [scores[c][data["fields"].index(metric)] for c in cells] == expected

    fig = Chart(348)
    fig.line(8, 5, 992, 5, INK, 2)
    fig.label(19, 38, "示例　Phoenix 事件数据集的语种", 24, bold=True, align="left")
    fig.label(980, 38, f"论文 {example['paper_id']}　·　标注段号 {gold}", 19, MUTED, align="right")
    fig.line(8, 71, 992, 71)
    fig.label(98, 100, "段落选择", 19, MUTED, True)
    fig.label(382, 100, "BM25 排序", 21, bold=True)
    fig.label(792, 100, "混合系统排序", 21, bold=True)
    fig.line(8, 128, 992, 128)
    fig.line(8, 234, 992, 234)
    fig.line(180, 74, 180, 341)
    fig.line(585, 74, 585, 341)
    for idx, cell in enumerate(cells):
        row, col = divmod(idx, 2)
        x, y = 216 + col*406, 181 + row*106
        if col == 0:
            fig.label(97, y, ("BM25", "混合系统")[row], 23, bold=True)
        assert len(orders[cell]) == 5 and (gold in orders[cell]) == bool(row)
        for i, number in enumerate(orders[cell]):
            cx = x + i*47
            fig.box(cx-20, y-22, cx+20, y+22, TEAL if number == gold else "#EAF0F5")
            fig.label(cx, y, str(number), 21, "white" if number == gold else INK, True)
        fig.label(x+233, y, "→", 22, MUTED)
        fig.label(x+302, y, ("拒答", "English")[row], 23, (MUTED, TEAL)[row], True)
    fig.line(8, 342, 992, 342, INK, 2)
    fig.save("report_design")


def effects():
    original = load(W / "replication/summary.json")["validation"]
    budget = load(W / "budget/summary.json")
    assert original["n"] == budget["n"] == 657
    assert original["papers"] == budget["papers"] == 244
    fig = Chart(492)
    fig.line(8, 5, 992, 5, INK, 2)
    fig.label(20, 33, "输入与阅读器", 20, bold=True, align="left")
    fig.label(355, 33, "平均贡献与 95% 置信区间", 20, bold=True)
    fig.label(790, 33, "配对比较中的得分变化次数", 20, bold=True)
    fig.line(8, 61, 992, 61)
    fig.line(569, 66, 569, 440)

    def x(v):
        return 264 + 2280*v

    for value in [-.04, 0, .04, .08, .12]:
        fig.line(x(value), 76, x(value), 410, MUTED if not value else "#DDE4EB", 1.5 if not value else 1)
        tick = f"{value:+.2f}".replace("-", "−") if value else "0"
        fig.label(x(value), 429, tick, 16, MUTED)
    fills = [BLUE, "#E1E7EC", RED]
    for i, (group, reader) in enumerate([("validation", "qwen"), ("validation", "mistral"),
                                         ("budget", "qwen"), ("budget", "mistral")]):
        y = 115 + 84*i
        if i:
            fig.line(8, y-42, 992, y-42, RULE if i==2 else "#DFE5EB", 1.5 if i==2 else 1)
        fig.label(16, y-15, "原始输入" if i < 2 else "长度匹配", 18, MUTED, align="left")
        fig.label(16, y+14, "Mistral" if i % 2 else "Qwen2.5", 19, bold=True, align="left")
        for j, factor in enumerate(["membership", "order"]):
            mid = y - 17 + 34*j
            fig.label(133, mid, ("选段", "顺序")[j], 18, INK, True)
            estimate = (original["effects"][factor][reader] if i < 2 else budget["effects"][reader][factor])
            v, lo, hi = estimate
            hue = (TEAL, INK)[j]
            fig.line(x(lo), mid, x(hi), mid, hue, 2.7)
            for end in [lo, hi]:
                fig.line(x(end), mid-6, x(end), mid+6, hue, 2)
            if j:
                fig.box(x(v)-5.5, mid-5.5, x(v)+5.5, mid+5.5, hue)
            else:
                fig.pen.ellipse(((x(v)-6)*S, (mid-6)*S, (x(v)+6)*S, (mid+6)*S), fill=hue)
            records = budget["path_changes"][group][reader][factor]
            counts = [records[k] for k in ("gains", "ties", "losses")]
            assert sum(counts) == 2*budget["n"] and abs(records["net"] - v) < 1e-5
            left = 591
            for k, n in enumerate(counts):
                right = left+396*n/sum(counts)
                fig.box(left, mid-14, right-1, mid+14, fills[k])
                fig.label((left+right)/2, mid, f"{n}", 17, INK if k==1 else "white", True)
                left = right
    fig.label(355, 462, "Answer F1 差值", 18, bold=True)
    for x0, color, name in zip([658, 765, 872], fills, ["上升", "持平", "下降"]):
        fig.box(x0-16, 455, x0, 471, color)
        fig.label(x0+11, 463, name, 18, align="left")
    fig.line(8, 486, 992, 486, INK, 2)
    fig.save("report_effects")


if __name__ == "__main__":
    design()
    effects()
