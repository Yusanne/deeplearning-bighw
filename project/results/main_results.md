> **口径更新（2026-12-15）**：本文件固定表按 `strict1` 主口径保留；官方作者说明 `evidence_pages` 的设计意图为 1-based，但公开数据仍存在 `[0]`、越界和页码约定混用。`strict0` 与 `dual` 仅作敏感性分析，完整核验见 [`results/review/mmlongbench_page_convention_audit.md`](review/mmlongbench_page_convention_audit.md)。自动生成的逐方法 CI 版见 [final_main_results.md](final_main_results.md)。

> **摘要说明（更新至 2026-12-18）：** 证据定位结果见下文；固定端到端表已按修正后的字符串边界与数值判分规则重新评分，精确输入与输出见 `results/reproducibility/aq_fixed_kimi/`。QASPER 200 题答案质量与配对区间见 `results/raw/aq_expanded_200/answer_retrieval_linkage_rescored.md`；最终表述以根目录 `报告草稿.md` 为准。

# 证据定位主结果与收口说明（截至 2026-12-18）

所有指标均为 Evidence Hit@1 / Hit@5 / MRR。MMLongBench 使用可复现文本层子集；最终主表采用官方页码 `strict1` gold 口径，`dual`（同时保留 p 与 p-1）只放敏感性分析；QASPER 固定切片与扩展 test 分开报告。

最新自动生成、带逐项 95% bootstrap CI 的证据定位表见 [`final_main_results.md`](final_main_results.md)，CSV 见 [`final_main_results.csv`](final_main_results.csv)。Qwen3-Reranker-8B 是冻结后追加的成对零样本基线，未用于训练或模型选择；端到端答案质量和成本指标的当前结果见根目录 [`报告草稿.md`](../../报告草稿.md) §4.2、§4.5。Qwen3 同环境端到端比较是稳健性补充，单独报告且不替换五配置主结果。

## 固定主实验

| 数据集与规模 | 方法 | Hit@1 | Hit@5 | MRR |
| --- | --- | ---: | ---: | ---: |
| MMLongBench test（n=48，strict1） | BM25 | 0.396 | 0.667 | 0.518 |
| MMLongBench test（n=48，strict1） | Dense all-MiniLM-L6-v2（2021） | 0.333 | 0.688 | 0.490 |
| MMLongBench test（n=48，strict1） | Dense BGE-M3（2024） | 0.354 | 0.604 | 0.479 |
| MMLongBench test（n=48，strict1） | RRF (BM25+TF-IDF) | 0.375 | 0.688 | 0.516 |
| MMLongBench test（n=48，strict1） | Zero-shot Cross-Encoder (none) | **0.583** | 0.750 | **0.639** |
| MMLongBench test（n=48，strict1） | Qwen3-Reranker-8B (none，成对零样本) | 0.458 | 0.750 | 0.577 |
| MMLongBench test（n=48，strict1） | QASPER-only reranker (none) | 0.479 | 0.750 | 0.590 |
| MMLongBench test（n=48，strict1） | Mixed reranker (none) | 0.458 | 0.729 | 0.573 |
| MMLongBench test（n=48，strict1） | QASPER-only reranker (gen) | 0.479 | 0.750 | 0.601 |
| MMLongBench test（n=48，strict1） | Mixed reranker (gen) | 0.479 | 0.729 | 0.585 |
| QASPER development-slice test（n=20） | BM25 | 0.250 | 0.500 | 0.385 |
|  | Dense all-MiniLM-L6-v2（2021） | 0.150 | 0.600 | 0.350 |
|  | Dense BGE-M3（2024） | 0.200 | 0.650 | 0.395 |
|  | RRF（BM25+TF-IDF） | 0.250 | 0.500 | 0.380 |
|  | Zero-shot Cross-Encoder（no-answer slot） | 0.350 | 0.700 | 0.502 |
|  | QASPER-only `finetuned_gen` | **0.500** | **0.750** | 0.585 |
|  | 混合训练 `finetuned_gen` | **0.500** | 0.700 | **0.599** |

### MMLongBench 页码敏感性分析（非主口径）

| 方法 | 答案槽 | Hit@1 | Hit@5 | MRR |
| --- | --- | ---: | ---: | ---: |
| Zero-shot Cross-Encoder | none | 0.604 | 0.750 | 0.652 |
| Mixed reranker | none | 0.500 | 0.729 | 0.599 |

| Zero-shot Cross-Encoder | none | 0.104 | 0.375 | 0.216 |
| Mixed reranker | none | 0.104 | 0.354 | 0.217 |

dual 将官方页 `p` 与相邻页 `p-1` 同时视为金标；strict0 直接使用 `p`。二者均仅用于检查结论对页码对齐规则的敏感性，最终主表和摘要采用 strict1。strict0 下两种模型 Hit@1 相同，因此不能声称所有页码解释下都保持同一排序。

## QASPER 官方 test 扩展评测

该实验包含官方 test 中 1,241 道可映射 evidence 的问题、405 篇论文，使用 `[NO_ANSWER]` evidence-only slot；不替换上面的固定主实验。上方 20 题结果属于开发切片描述，不作为独立测试证据。

| 方法 | Hit@1 | Hit@5 | MRR |
| --- | ---: | ---: | ---: |
| BM25 | 0.2063 | 0.5455 | 0.3650 |
| TF-IDF proxy | 0.2095 | 0.5439 | 0.3661 |
| RRF | 0.2143 | 0.5576 | 0.3704 |
| 零样本 Cross-Encoder（无答案槽） | 0.3312 | 0.6930 | 0.4872 |
| BGE-Reranker-v2-m3（零样本） | 0.3658 | 0.7228 | 0.5168 |
| Qwen3-Reranker-8B（成对零样本） | 0.4198 | **0.7760** | 0.5648 |
| 混合训练 `finetuned_none` | **0.4561** | 0.7446 | **0.5816** |

混合模型相对 RRF 的 paired bootstrap 结果：Hit@1 增量 **+0.2417**，95% CI **[+0.2111, +0.2740]**；Hit@5 增量 +0.1869，95% CI [+0.1587, +0.2160]；MRR 增量 +0.2112，95% CI [+0.1874, +0.2348]。

在相同 1,241 题上，混合模型相对零样本 Cross-Encoder 的 paired 增量为：Hit@1 **+0.1249**，95% CI **[+0.0967, +0.1531]**；Hit@5 +0.0516，95% CI [+0.0298, +0.0733]；MRR +0.0944，95% CI [+0.0752, +0.1136]。相对 Qwen3，Mixed−Qwen3 的 Hit@1 为 **+0.0363**（95% CI [+0.0081, +0.0669]），Hit@5 为 **−0.0314**（[−0.0532, −0.0097]），MRR 为 +0.0168（[−0.0029, +0.0381]，区间含 0）。因此 Mixed 在 Hit@1 领先、Qwen3 在 Hit@5 领先；监督训练对首位判别有增益，但没有在所有指标上全面领先。

配对比较原始文件：`results/raw/formal_mixed_qasper_test1241_eval/mixed_vs_zeroshot_ci.json`。

## A2/A3/A6 消融与诊断（pilot n=19）

消融结果保存在 `results/raw/ablation_a2_a3_a6/ablation_results.json`。A3 使用已缓存的 qwen-plus pilot 输出；A6 在完全相同的四种证据上下文上，用 qwen-flash 比较基础提示与加严拒答提示。A3/A6 均为诊断性结果，不改写主实验模型。A3 的输入有效性复核已在 `results/review/a3_input_validity_audit.md` 完成，以下按复核后的计数更新。

| 实验 | 结果 | 解释 |
| --- | --- | --- |
| A2 自动筛查 | strict1 候选池 53 题中 24 题被标记为答案串重复代理；另筛出 16 个低冗余候选，低于预设 20 题门槛 | 16 题未完成逐题人工语义核验；不估计 CCF-lite 主指标，24/53 不称语义冗余率 |
| A3 反事实替换 pilot | 19 题中旧规则标记 13 题；其中 6 题输入实际未变、7 题输入变化。8 题答案不变，含 2 题双方拒答；具体答案不变的 6 题中，4 题输入未变、2 题仍由其他页面支持 | 无干净冲突坚持案例；离线规则路由不是模型重跑或效果证据 |
| A6 Prompt-Refusal（plus） | 普通拒答率 0.105；Prompt-Refusal 0.105；差值 0 | 有证据时提示词没有额外收益 |
| A6 Prompt-Refusal（del） | 普通拒答率 0.526；Prompt-Refusal 0.526；差值 0 | 删除证据时也没有观察到额外拒答收益 |
| A6 Prompt-Refusal（swap） | 普通拒答率 0.105；Prompt-Refusal 0.105；差值 0 | 仅靠一句拒答提示不能替代反事实诊断 |

A6 的 qwen-flash 成对结果不能与 qwen-plus 主结果直接合并；它回答的是“同一模型换一条提示是否改变行为”，而不是新的主模型比较。

## 自动误差分析

逐题分类和分层结果见 [`error_analysis/error_analysis.md`](error_analysis/error_analysis.md)。MMLongBench test 的混合模型有 13/48 题未进入 Top-5；按当前 strict1 误差分析，长文档（>100 页）Hit@1=0.300，中等文档（21–100 页）为 0.467，短文档（≤20 页）为 0.720。QASPER 官方扩展 test 中，长文档（>100 段）Hit@1=0.225，短文档（≤20 段）为 0.612。详细逐题记录在 `error_analysis/error_cases.csv`。

## 长文档滑窗附加实验（最终 strict1）

在最终 strict1 口径下，混合模型 test 的 Hit@1 从 `0.4792` 变为 `0.5625`，Hit@5 从 `0.7292` 变为 `0.7708`，MRR 从 `0.5851` 变为 `0.6333`；Hit@1 paired 增量为 `+0.0833`，95% CI `[-0.0625,+0.2083]`。按 test 文档长度分层，≤20 页为 `0.583→0.667`（n=12），21–100 页为 `0.519→0.667`（n=27），>100 页为 `0.222→0.111`（n=9）。因此该结果只作为截断诊断，不写成对超长文档的修复。

原始结果：`results/raw/sliding_window_mm_eval_strict1/sliding_window_eval.json` 和 `bootstrap_ci.json`。

### 旧 dual 滑窗结果（历史敏感性，不进入当前主结论）

为验证“页面前 512 token 截断”是否是长文档失败的主要来源，在不改变候选召回和训练模型的情况下，对 RRF Top-20 候选页使用 1,200 字符窗口、900 字符步长，并以窗口分数 max-pool 为页分数。该附加实验沿用 dual 敏感性口径：混合模型从 `0.521/0.750/0.612` 提升到 `0.625/0.771/0.678`；paired bootstrap 增量为 Hit@1 `+0.1042`（95% CI `[-0.0208,+0.2292]`）、Hit@5 `+0.0208`（`[0,+0.0625]`）、MRR `+0.0660`（`[-0.0271,+0.1580]`）。这些数字与当前 strict1 主结果不在同一金标口径下，不能用于支持主结论；仅保留为历史敏感性对照。

原始结果：`results/raw/sliding_window_mm_eval/sliding_window_eval.json` 和 `bootstrap_ci.json`；脚本：`scripts/s26_eval_sliding_window.py`、`scripts/s27_bootstrap_sliding_ci.py`。

为判断这是不是普适的截断收益，同样对零样本 Cross-Encoder 做了滑窗对照（dual 敏感性口径）：test 从 `0.6458/0.7500/0.6979` 变为 `0.6042/0.7917/0.6817`，Hit@1 paired 增量 `-0.0417`（95% CI `[-0.1250,+0.0417]`）。该零样本对照与上段混合模型结果不采用同一主口径，因此不据此宣称“滑窗收益与训练状态存在交互”；它只说明历史 v1/dual 对照下滑窗并非通用的必然增益。

## Evidence Court 案例与不可回答风险

4 个可展示检索案例已经整理在 [`results/error_analysis/evidence_court_cases.md`](error_analysis/evidence_court_cases.md)，覆盖候选召回失败、模型退化和 QASPER 同数据集留出测试中的证据排序正反例。A3 已移出案例包，因为输入复核不能支持证据依赖结论。

不可回答集 40 题中只有 28 题在本地有页面；qwen-flash 成功调用 28 题后，字面拒答率为 `0/28`，实质弃答为 `14/28`，具体非拒答输出为 `12/28`，另有 `2/28` 个空/无效输出；另 12 题因页面缺失未评测。具体非拒答输出未经事实支持核验，不直接称为无依据答案或幻觉；报告按形式分类呈现。

原始结果：`results/raw/unanswerable_risk/unanswerable_risk.md/json`。

## 端到端答案质量

端到端扩展评测已完成：QASPER 200 题 × 5 种配置，共 1,000 次生成、998 条有效，使用统一的本地 Qwen2.5-7B-Instruct 生成器。混合模型相对 BM25 的 Hit@5 高 +0.210，但全请求宽松命中为 0.120 对 0.115，配对差 +0.005（按论文聚类 bootstrap 95% CI [−0.036, +0.053]）；答案层差异未获确认。完整结果、拒答分层和逐题配对分析见根目录报告 §4.2 与 `results/raw/aq_expanded_200/`。端到端绝对值为描述性点估计，配对差异另附区间。

### 冻结后补充：Qwen3-Reranker-8B 端到端对照

为保证比较使用同一推理栈，Qwen3、BM25 与混合微调各在相同 200 题上重新生成（共 600 条，全部有效），均使用 `Qwen/Qwen2.5-7B-Instruct@a09a35458c702b33eeacc393d103063234e8bc28`、910B3、bf16、贪心解码。Qwen3 的 Hit@5 为 0.785，与混合微调持平，高于 BM25 的 0.575；其全请求宽松命中为 0.130，BM25 为 0.125、混合微调为 0.110。按论文聚类 bootstrap，Qwen3−BM25 的答案宽松命中差为 +0.005（95% CI [−0.036, +0.048]），Qwen3−混合微调为 +0.020（[−0.005, +0.049]）；区间均含 0。该结果为冻结后的同环境补充，不替换原五配置主表。原主表缓存的模型 revision 与运行栈记录不完整，因此新控制结果独立存档。逐题评分与区间见 `results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/qwen3_paired/`，运行版本见 `results/raw/aq_expanded_200_qwen3_e2e/run_meta.json`。

## 主结论口径

- MMLongBench：strict1 none 槽下零样本 Cross-Encoder 的 Hit@1/MRR 为 0.583/0.639；Qwen3 与 Mixed 的 Hit@1 点估计均约 0.458。页级样本 n=48，结论限定为未观察到稳定正迁移。
- QASPER：官方 test 1,241 题上 Mixed 的 Hit@1 高于零样本 CE、BGE 与 Qwen3；Qwen3 的 Hit@5 最高。该结果是同一数据集的留出测试，不称作跨数据集外部验证。
- A3 与 A6 已完成 pilot 级诊断；A3 输入复核将原先 13 个有效替换代理标记拆为 6 个无实际上下文变化和 7 个上下文变化的案例，未得到干净冲突坚持案例。A2 的 24/53 是字符串代理筛查覆盖率，16 个候选低于预设门槛且未完成人工复核。
- 题目和贡献口径应写成“公开证据监督驱动的证据重排序 + 跨证据单位评测 + 答案传递分析”，不要把“冗余感知”写成已经被 A2/A3 充分证明的新算法。
