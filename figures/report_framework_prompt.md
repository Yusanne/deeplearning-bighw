# 图 1　研究框架图制作记录

[论文](../报告草稿.md)中的[研究框架图](report_framework.png)由内置 OpenAI 图像生成工具 `image_gen` 依据下方提示词生成。图像规格为 1,838 × 856 像素，RGB PNG，保留原始输出。图像生成具有随机性，复用论文插图时以存档 PNG 为准。

## 核验依据

- [交叉实验配置](../project/configs/answer_controls_v1.json)规定矩阵的行表示段落选择，列表示呈现顺序。BB、BM、MB、MM 分别对应 `bm25`、`bm25_by_mixed`、`mixed_by_bm25`、`mixed`。两种阅读器分别处理同一批 657 题，见[主实验方案](../project/configs/workshop_v1.json)和[第二阅读器设置](../project/configs/reader_replication_v1.json)。
- [训练方案与分组](../project/configs/workshop_v1.json)以及[训练日志](../project/results/workshop/retrieval/training/)记录了等量训练对照。两组各有 20,306 对共同样本，分别追加 231 对重复段落样本或页级样本，每轮均为 20,537 对。三组随机种子在两种训练条件间配对。
- [重训模型评测](../project/configs/trained_reader_v1.json)涵盖 QASPER 和 MMLongBench-Doc。图 1（a）使用既有权重，图 1（b）使用重新训练的权重。
- 本图仅说明研究设计。图 2 和图 3 来自[读取实验记录的绘图脚本](make_report_figures.py)。

文件 SHA-256 为 `ac6f23bd016d1f59f0f7f3b59ced9feebf486d939e62d2eb17a23addb6b7ec62`。

## 生成提示词原文

```text
Use case: infographic-diagram
Asset type: a camera-ready overview figure for a Chinese academic paper on long-document question answering. Draw the complete artwork as a sharp, uncluttered landscape scientific schematic, wide 2.15:1 canvas, true pure WHITE background, vector-like edges, high resolution. The diagram itself fills the canvas, without a surrounding page or an overall title. It must be legible at 17 cm print width. Chinese labels must be accurate, crisp typeset Simplified Chinese (Noto Sans CJK SC), upright Latin sans-serif for English and acronyms, ample space and large labels. Clean flat editorial style like a rigorously drawn ACL methods figure, dark navy #17344B text, teal #006B60 and muted blue #24578D details, very pale blue-grey fills. No gradients, no shadows, no pseudo-text, no decorative illustration, no 3D, no brain, no robots, no unnecessary embellishment.

Composition: exactly TWO independent horizontal panels stacked vertically. Each has a compact left-aligned bold heading followed by a thin horizontal hairline. Each panel contains a single left-to-right flow through FIVE clearly aligned stages, each connected by one simple horizontal right-pointing arrow in the gap between adjacent stages. Stage labels are the only text. No lines between panels, no links up or down, no global legend, no footer. Use purposeful small line icons for source documents and training, not repeated enclosing cards. Center the matrix in the upper panel as the visual focus. The two panels should occupy similar width, the top panel has slightly more height.

UPPER PANEL exact heading “(a) 段落选择与呈现顺序的贡献分解”. Five stages from left to right:
1. A small detailed line-art stack of two paper pages, minimal navy horizontal lines with a teal highlighted sentence, over the two exact lines “QASPER” and “657 题”.
2. A stage labeled “段落选择” with TWO short stacked rows. Top row a small blue square “B” followed by “BM25”. Lower row a small teal square “M” followed by “RRF + MiniLM”. These are parallel alternatives within this stage.
3. A stage labeled “2 × 2 交叉设计”. Draw a precise square matrix with just FOUR equal cells in two rows and two columns. Upper-left cell “BB”, upper-right cell “BM”, lower-left cell “MB”, lower-right cell “MM”. Just two letters in each cell, no other cells, headers, axes or symbols inside. Blue B letters and teal M letters. Below the matrix is the short axis key “行：段落选择　列：呈现顺序”.
4. A stage labeled “阅读器” with the two aligned parallel model names “Qwen2.5-7B” and “Mistral-7B” in separate slim blue-grey outlined rectangles. No arrow between the two names.
5. A final stage. Bold “答案 F1” above a tiny elegant teal branching-line icon splitting a single source into two endpoints, with “Shapley 分解” below. No numerical results or chart.

LOWER PANEL exact heading “(b) 页级监督的等量训练对照”. Five stages from left to right:
1. A stack of paired training documents with a few short rules. Two exact lines “QASPER” and “20,306 对”.
2. Stage labeled “追加训练样本”. Two distinct stacked alternatives in parallel, both at the same level of emphasis, with text “重复段落样本 × 231” on the first line and “页级样本 × 231” on the second. Separate by a subtle line or by two light rectangular fills. No plus sign or arrow between alternatives.
3. One clean small line-art chip with a simple internal network of connected dots. Below, “MiniLM 微调” then “3 对随机种子”.
4. Two parallel equal test dataset labels “QASPER” and “MMLongBench-Doc” vertically aligned, with a small paragraph outline and page outline respectively. Do not break the Latin model or dataset names.
5. The two exact lines “证据定位” and “端到端问答” as final outputs with a small evaluation checklist icon. No fabricated scores.

Preserve the given exact text, spelling and numbers including comma in 20,306 and both 231 labels. The 2×2 grid is BB, BM on the top row and MB, MM on bottom. Each stage flows only to the next within its own panel. No additional text, no watermark, no caption or figure number.
```
