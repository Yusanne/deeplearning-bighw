# MMLongBench-Doc 页码口径核验

## 核验结论

`evidence_pages` 的设计意图是 1-based。数据集作者在官方仓库 Issue #6 中明确回复：“All annotated pages should have been started from 1”。因此本项目把官方页码 `p` 映射到本地 0-based 文本页 `p - 1`，并将该口径命名为 `strict1`。

这不等于发布数据的每条标注都已经被校正。官方仓库后续讨论已经公开记录了以下问题：

- 数据中仍出现 `evidence_pages: [0]`；
- 个别页码越过 PDF 页数；
- 一些文档使用 PDF 页索引，另一些题目使用文档印刷页码，存在混用；
- 后续复核工作发现了错误答案和错误页码。

因此，`strict1` 是“按官方设计意图统一对齐”的可复现主口径，不应表述为人工校正后的真实证据页。项目不自行修改官方标注，而是把异常题保留在分母中，并报告页码口径敏感性。

## 本项目使用的三种映射

| 名称 | 映射 | 作用 |
| --- | --- | --- |
| `strict1` | 官方页码 `p` → 本地页索引 `p-1` | 主表；对应官方“从 1 开始”的设计意图 |
| `strict0` | 官方字段 `p` → 本地页索引 `p` | 敏感性分析；不是本项目认定的官方主口径 |
| `dual` | 同时保留 `p-1` 与 `p` | 仅用于诊断相邻页误差；不能作为严格金标 |

在本地冻结 test 中，`edb88a99670417f64a6b719646aed326.pdf` 的官方字段为 `[0]`，按 `strict1` 无法映射到前一页；另有一题官方字段为空。两题均保留在分母中，不被人为删除。另有一题虽然有官方页码，但文本索引几乎为空，属于文本抽取不可复现边界。

## 敏感性结果（MMLongBench test，n=48）

| 口径 | 定义摘要 | 零样本 CE Hit@1 / Hit@5 / MRR | 混合微调（none）Hit@1 / Hit@5 / MRR |
| --- | --- | ---: | ---: |
| `strict1` | `p-1`，按官方 1-based 意图对齐 | 0.583 / 0.750 / 0.639 | 0.458 / 0.729 / 0.573 |
| `dual` | `p-1` 与 `p` 均计入 | 0.604 / 0.750 / 0.652 | 0.500 / 0.729 / 0.599 |
| `strict0` | 直接使用 `p` | 0.104 / 0.375 / 0.216 | 0.104 / 0.354 / 0.217 |

所以正文只作如下强度的结论：在按官方设计意图对齐的 `strict1` 主口径下，零样本 CE 的点估计高于混合微调；由于官方发布标注存在已知页码噪声，不能把这个排序推广为所有可能页码解释下的普遍结论。`strict0` 下两者 Hit@1 相同，说明页码标注质量和 PDF 页映射是结果解释的重要限制。

## 可追溯来源

1. [MMLongBench-Doc 官方仓库 README](https://github.com/mayubo2333/MMLongBench-Doc)：数据字段与原始发布说明。
2. [官方 Issue #6](https://github.com/mayubo2333/MMLongBench-Doc/issues/6)：作者说明标注页码设计意图从 1 开始。
3. [官方 Issue #8](https://github.com/mayubo2333/MMLongBench-Doc/issues/8)：发布数据仍出现 `[0]` 等异常页码。
4. [官方 Issue #12](https://github.com/mayubo2333/MMLongBench-Doc/issues/12)：记录印刷页码与 PDF 页索引混用的具体案例。
5. [官方 Issue #13](https://github.com/mayubo2333/MMLongBench-Doc/issues/13)：列出多种文档的页码约定混用和疑似错误标注。
6. [MMDocIR 论文](https://aclanthology.org/2025.emnlp-main.1576.pdf)：说明后续复核修正了部分 MMLongBench-Doc 页级标注，并总结了从 1 开始编号等常见错误。
