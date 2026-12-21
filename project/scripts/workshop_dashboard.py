#!/usr/bin/env python3
"""Render the released contrasts as a self-contained, network-free HTML viewer."""
import argparse
from html import escape
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workshop_common import RESULTS, load, write_text

STYLE = """
*{box-sizing:border-box}
:root{--ink:#102f40;--teal:#006a68;--line:#d8e1e4;--quiet:#4b6570;--wash:#f1f5f5}
body{margin:0;background:var(--wash);color:var(--ink);font:16px/1.62 system-ui,"PingFang SC","Microsoft YaHei",sans-serif}
main{width:min(1100px,94%);margin:0 auto 48px}
header{background:#102e3c;color:white;padding:36px 0 33px;border-top:5px solid #56d2bd}
header>div{width:min(1100px,94%);margin:auto}
.kicker{font-size:14px;letter-spacing:.1em;color:#94e4d4;font-weight:700}
h1{font-size:clamp(26px,3.6vw,43px);letter-spacing:-.02em;line-height:1.3;margin:13px 0}
h2{font-size:21px;margin:0 0 7px;line-height:1.44}
header p{margin:0;color:#d7e6eb;max-width:850px}
p{margin:0;color:var(--quiet)}
a{color:var(--teal);text-underline-offset:4px}
nav{display:flex;gap:5px;margin:24px 0 20px;padding:5px;background:#e0e9eb;border-radius:12px}
label{padding:10px 8px;border-radius:8px;cursor:pointer;text-align:center;flex:1;font-weight:600;color:var(--quiet)}
input{position:absolute;width:1px;height:1px;opacity:0}
label:hover{background:#f6f9fa}
#read:checked~nav [for=read],#fit:checked~nav [for=fit],#pool:checked~nav [for=pool]{
background:white;box-shadow:0 1px 3px #19364824;color:var(--ink)}
#read:focus-visible~nav [for=read],#fit:focus-visible~nav [for=fit],#pool:focus-visible~nav [for=pool]{
outline:3px solid #078594}
section{display:none}
#read:checked~#reading,#fit:checked~#training,#pool:checked~#retrieval{display:block}
article{padding:25px 29px;background:white;border:1px solid var(--line);border-radius:14px;margin:15px 0}
.cap{color:var(--teal);font-size:13px;font-weight:700;letter-spacing:.03em;margin-bottom:7px}
.compare,.axis{display:grid;align-items:center;grid-template-columns:31% 1fr 220px;column-gap:18px}
.axis{margin-top:19px;color:var(--quiet);font-size:13px}
.compare{min-height:46px;border-top:1px solid #e7eff0;font-size:15px}
.compare:last-of-type{border-bottom:1px solid #e7eff0}
.chart{display:block;position:relative;align-self:stretch;background:linear-gradient(90deg,transparent calc(50% - 1px),#afbdc0 calc(50% - 1px),#afbdc0 calc(50% + 1px),transparent calc(50% + 1px))}
.line{position:absolute;top:calc(50% - 1.5px);height:3px;background:currentColor}
.line:before,.line:after{content:"";position:absolute;height:10px;top:-3.5px;width:2px;background:currentColor}
.line:before{left:0}.line:after{right:0}
.dot{background:currentColor;position:absolute;top:calc(50% - 5.5px);height:11px;width:11px;margin-left:-5.5px;border-radius:50%;box-shadow:0 0 0 1.5px white}
.axis span:nth-child(2){display:flex;justify-content:space-between}
.num,.axis span:last-child{text-align:right;font-variant-numeric:tabular-nums}
.num{white-space:nowrap;font-size:14px}
.num strong{font-size:16px;display:inline-block;margin-right:6px}
.coverage{height:14px;border-radius:4px;align-self:center;background:linear-gradient(90deg,var(--teal) var(--full),#9accce var(--full),#9accce var(--any),#e1e8ed var(--any))}
.key{display:inline-flex;gap:5px;align-items:center;white-space:nowrap}
.key:before{content:"";width:10px;height:10px;border-radius:2px;background:var(--swatch)}
details{padding:14px 0 0}summary{cursor:pointer;width:fit-content;color:var(--teal);font-size:14px;font-weight:600}
details p{margin-top:8px;font-size:14px}footer{padding:14px 0 0;font-size:14px;color:var(--quiet)}
footer a{display:inline-block;margin:5px 14px 5px 0}
@media(max-width:790px){
article{padding:19px 15px}.compare,.axis{grid-template-columns:1fr 1fr;column-gap:6px}
.compare{padding:8px 0}.chart{grid-column:1/3;grid-row:2;height:26px}.num{font-size:12px}.num strong{font-size:14px}
.axis span:nth-child(2){grid-row:2;grid-column:1/3}.compare>span:first-child,label{font-size:14px}}
@media(max-width:485px){.compare{grid-template-columns:1fr}.compare>.num{grid-column:1;text-align:left}
.chart{grid-column:1;grid-row:3}.axis{font-size:11px}label{font-size:13px}h2{font-size:19px}}
@media print{nav,input{display:none}section{display:block}article{break-inside:avoid}*{print-color-adjust:exact}}
"""


def chart(title, caption, intro, rows, notes):
    if not rows:
        raise ValueError("Cannot plot an empty contrast")
    if any(len(v) != 3 or not all(math.isfinite(t) and -2 <= t <= 2 for t in v)
           or v[1] > v[2] for _, v in rows):
        raise ValueError("Invalid confidence interval")
    scale = max(5, 5 * math.ceil(max(abs(t) for _, values in rows for t in values) * 105 / 5))
    lines = [f'<article><div class="cap">{escape(caption)}</div><h2>{escape(title)}</h2><p>{escape(intro)}</p>',
             '<div class="axis"><span>配对差值</span>'
             f'<span><b>−{scale}</b><b>0</b><b>+{scale}</b></span><span>估计值和 95% 区间</span></div>']
    for name, (point, low, high) in rows:
        pos, left, right = [50 + 5000*v/scale for v in (point, low, high)]
        color = "#006a68" if low > 0 else ("#ac5021" if high < 0 else "#455e79")
        lines.append(f'<div class="compare"><span>{escape(name)}</span>'
                     f'<span class="chart" aria-hidden="true" style="color:{color}">'
                     f'<i class="line" style="left:{left:.4f}%;width:{right-left:.4f}%"></i>'
                     f'<i class="dot" style="left:{pos:.4f}%"></i></span>'
                     f'<span class="num"><strong style="color:{color}">{100*point:+.2f}</strong>'
                     f' [{100*low:+.2f}, {100*high:+.2f}]</span></div>')
    lines.append(f"<details><summary>设计与局限</summary><p>{escape(notes)}</p></details></article>")
    return "\n".join(lines)


def evidence_card(data):
    methods = [("bm25", "BM25"), ("zero", "零样本 MiniLM"), ("mixed", "原混合模型"),
               ("qwen3", "Qwen3 重排器"), ("qasper_matched", "等量段落对照"), ("mixed_strict", "严格混合")]
    pool, hybrid = [data["ceilings"][k] for k in ("rrf", "qwen_hybrid")]
    if any(sum(row.values()) != data["n"] for row in (pool, hybrid)):
        raise ValueError("Inconsistent coverage denominators")
    lines = [f'<article><div class="cap">多段证据　/　{data["n"]} 题 · {data["documents"]} 篇论文</div>',
             '<h2>前五段能否找全证据？</h2><p>每题至少有两个标注段落。横条表示题目占比，整条为 100%。'
             '任一命中包含找全和部分命中。</p><div class="axis"><span>检索方法</span><span>'
             '<b class="key" style="--swatch:#006a68">找全</b><b class="key" style="--swatch:#9accce">部分</b>'
             '<b class="key" style="--swatch:#e1e8ed">未命中</b></span><span>找全　/　任一命中</span></div>']
    for key, label in methods:
        hit, recall, full = data["means"][key]
        if not 0 <= full <= recall <= hit <= 1:
            raise ValueError("Invalid multi-evidence coverage")
        lines.append(f'<div class="compare"><span>{label}</span>'
                     f'<span class="coverage chart" aria-hidden="true" style="--full:{full*100:.4f}%;--any:{hit*100:.4f}%"></span>'
                     f'<span class="num"><strong>{full:.1%}</strong> /　{hit:.1%}</span></div>')
    lines.append('<details><summary>哪些问题在候选阶段就无法找全？</summary>'
                 f'<p>按首个可答标注统计。{pool["over_five"]} 题超过五段上限，另有 {pool["unindexed"]} 题缺少可索引的段落。'
                 f'再有 {pool["outside_pool"]} 题在稀疏前 20 名中遗漏标注，剩余 {pool["feasible"]} 题有机会找全。'
                 f'将 TF-IDF 换为 Qwen3 嵌入后，有机会找全的题数变为 {hybrid["feasible"]}。'
                 '图中各重排器仍使用稀疏候选，仅衡量段落编号的覆盖情况。</p></details></article>')
    return "\n".join(lines)


def render():
    readers = load(RESULTS / "replication/summary.json")
    val, exp = readers["validation"], readers["intervention"]
    matched = load(RESULTS / "budget/summary.json")
    metrics = load(RESULTS / "sensitivity/metric_choices.json")["readers"]
    pairs = [("qwen", "Qwen2.5"), ("mistral", "Mistral")]

    def effects(group, names):
        return [(f"{label} · {pretty}", group["effects"][key][model])
                for key, pretty in names for model, label in pairs]

    reading = [
        chart("原混合重排器相对不同基线的变化", f"Answer F1　/　{val['n']} 题 · {val['papers']} 篇论文",
              "每次只替换检索配置，保持阅读器和问题不变。正值表示原混合模型得分更高。",
              effects(val, [("mixed - bm25", "相对 BM25"), ("mixed - zero", "相对零样本"),
                            ("mixed - qwen3", "相对 Qwen3 重排器")]),
              "原混合模型是课程阶段的历史权重。新增论文与原 200 题生成样本隔离，检索阶段曾用过这些题。词元重叠不能直接判定事实正确。"),
        chart("同一批回答，评分规则会改变分差吗？", "原混合模型减 BM25　/　固定输出",
              "原规则按一个参考答案给出二值分数。官方 F1 衡量词元重叠，对每题取所有参考中的最高分。",
              [(f"{label} · {title}", metrics[reader]["contrasts"]["bm25"]["deltas"][key])
               for reader, label in [("historical", "旧 200 题"), *pairs]
               for key, title in (("lenient", "单参考宽松"), ("answer_f1", "官方 F1"))],
              "旧样本与两个阅读器的新增 657 题按论文隔离。评分量表的含义不同，不能将分差变化当成新增答对的题数。"
              "评分分歧表单列参考数量、评分规则和拒答处理的影响。"),
        chart("选段与顺序各贡献多少", f"Answer F1　/　{val['n']} 题 · 四种交叉配置",
              "分别交叉改变前五段的集合和展示顺序。两条变更路径取平均，选段与顺序的贡献相加等于总变化。",
              effects(val, [("membership", "选段"), ("order", "顺序"), ("interaction", "交互")]),
              "选段变化也会改变上下文总长度。交互项单独报告，不再加入两个贡献项之和。净变化接近零时，得分上升与下降可能抵消。"),
        chart("四种输入的段落长度相同时", f"Answer F1　/　{matched['n']} 题 · 平均 {matched['mean_matched_chars']:,.0f} 个字符",
              "相同段落保留相同的原文。把两侧独有的段落按可见长度配对并截到较短长度，再按展示位置重新编号。",
              [(f"{label} · {pretty}", matched["effects"][model][key])
               for key, pretty in (("membership", "选段"), ("order", "顺序"), ("membership - order", "选段减顺序"))
               for model, label in pairs],
              "字符数相同仍可能有不同的词元数量。裁剪可能删去证据。下方的等长对照表另列经过多重比较校正的直接差值。"),
        chart("只替换同一位置的一段文字", f"Answer F1　/　{exp['n']} 题 · {exp['papers']} 篇论文",
              "其余三段保持相同，对照段来自同一篇论文，与标注段的可见字符数之比不超过 1.25。",
              effects(exp, [("annotated - control", "标注段减对照段"), ("control - background", "对照段减背景")]),
              "样本要满足标注可映射、前五中仅一段命中、该段未截断且能找到匹配对照。未标注段也可能含答案。")]
    keys = [("qasper", "论文段落"), ("mm", "原生文本页")]
    retrieval = {k: load(RESULTS / f"retrieval/{k}_summary.json") for k, _ in keys}
    primary = {k: v["primary"] for k, v in retrieval.items()}
    slot = load(RESULTS / "slots/summary.json")
    trained = load(RESULTS / "answers/trained/summary.json")
    training = [
        chart("加入页级样本是否改善定位", "Hit@1　/　3 对随机种子",
              "每组每轮 20,537 个训练样本。混合组加入 231 个严格页标注样本，对照组增加等量的段落样本。",
              [(f"{label} · {alt}", primary[k]["paired"][f"mixed_strict - {m}"]["delta"][0])
               for m, alt in (("qasper_matched", "混合减等量对照"), ("zero", "混合减零样本")) for k, label in keys],
              "论文段落包含 1,241 题，原生文本页包含 48 题。两种证据单位、文档和问题不同，不合并样本。"),
        chart("训练时可见参考答案的影响", "Hit@1　/　配对训练",
              "比较一轮提供训练答案与两轮都隐藏答案的模型。评测时两组都不接收答案。",
              [(name, slot[k]["paired"]["privileged - control"]["intervals"][0]) for k, name in
               (("qasper", "论文段落"), ("mm_native", "原生文本页"), ("mm_all", "含 OCR 全部页级题"))],
              "训练标签、批次顺序、更新次数和填充宽度相同。额外答案内容可能挤占模型输入中的原文。"),
        chart("重新训练后，最终回答的变化", "Answer F1　/　657 题 · Qwen2.5",
              "每次训练分别生成答案。对同一道题的三个种子取平均后再计算区间。",
              [(name, trained["qasper"]["paired"][key]["intervals"][-1]) for key, name in
               (("mixed_strict - qasper_matched", "严格混合减等量对照"), ("mixed_strict - zero", "严格混合减零样本"),
                ("mixed_strict - bm25", "严格混合减 BM25"))],
              "使用官方多参考 Answer F1。区间以实际的训练运行为条件，不能涵盖全部训练随机性。")]
    controls = load(RESULTS / "controls/qasper_summary.json")
    pool = controls["pool"]["paired"]
    candidates = [
        evidence_card(retrieval["qasper"]["multi_evidence"]),
        chart("将 TF-IDF 替换为 Qwen3 嵌入", "命中率　/　1,241 题 · 最多 20 个候选",
              "两组都保留 BM25，通过倒数排名融合另一条检索结果。重排模型固定为原混合模型。",
              [("候选命中率 Hit@20", controls["candidate_hit20"]["delta"]),
               ("重排后 Hit@5", pool["mixed hybrid - sparse"][1]),
               ("重排后 Hit@1", pool["mixed hybrid - sparse"][0])],
              "嵌入接口未提供部署的不可变版本。仓库保存了逐题排序，缓存向量独立存放。"),
        chart("连续三段如何计分", "组级 Hit@1　/　1,241 题",
              "同一篇论文使用相同的候选组。正值表示分别打分再取最大值更高，负值表示拼接后打分更高。",
              [(name, controls["blocks"]["paired"][f"{k} max - concat"][0])
               for k, name in (("mixed", "原混合模型"), ("zero", "零样本模型"))],
              "组内任一段被标注即算命中。两种方法的总计算量和截断程度不同，组级命中不能换算成段落精确定位。")]
    body = "".join(f'<section id="{key}">{"".join(cards)}</section>' for key, cards in
                   (("reading", reading), ("training", training), ("retrieval", candidates)))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CiteFaith · 实验复核</title><style>{STYLE}</style></head>
<body><header><div><div class="kicker">CITEFAITH　 /　 实验复核</div>
<h1>检索如何影响最终回答？</h1>
<p>圆点是同题配对差值，横线是按文档重采样 10,000 次的 95% 区间。差值均乘以 100，区间跨零时以蓝灰色显示。每张图独立定标。</p></div></header>
<main><input type="radio" name="view" id="read" checked><input type="radio" name="view" id="fit"><input type="radio" name="view" id="pool">
<nav aria-label="选择实验"><label for="read">回答与证据</label><label for="fit">训练对照</label><label for="pool">候选与粒度</label></nav>
{body}<footer>各区间未经多重比较校正。相同问题不会因更换阅读器或训练种子而变成独立观测。<br>
<a href="sensitivity/metric_choices.md">评分分歧</a>
<a href="replication/metrics.md">阅读器比较</a><a href="budget/metrics.md">等长对照</a><a href="budget/changes.md">得分上升与下降</a><a href="sensitivity/metrics.md">多重比较与重复生成</a><a href="retrieval/qasper_summary.md">段落检索</a><a href="retrieval/mm_summary.md">页级检索</a><a href="answers/trained/metrics.md">新模型问答</a><a href="slots/metrics.md">训练答案对照</a><a href="controls/qasper_summary.md">候选对照</a><a href="../../WORKSHOP.md">实验说明</a></footer></main></body></html>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=RESULTS / "index.html")
    write_text(parser.parse_args().out, render())
