> **口径更新（2026-12-08）**：本文件固定表已按 gold 口径 v2 的 `strict1` 主口径重写（只计官方 evidence 对应页）；`dual`（p 与 p-1）仅作为敏感性分析。自动生成的逐方法 CI 版见 [final_main_results.md](final_main_results.md)。v1（答案串优先口径）数字已废弃，仅存档于 git 历史。

> **历史摘要说明（2026-12-15）：** 本文件保留早期主结果摘要和审计记录，不能代表最终端到端评测状态。QASPER 200 题答案质量扩展、检索—答案配对结果和最新报告口径见 `results/tables/answer_quality_expanded/`、`results/tables/answer_retrieval_linkage_expanded.md` 与 `报告草稿.md`。

# CiteFaith 主结果与收口说明（截至 2026-12-08）

所有指标均为 Evidence Hit@1 / Hit@5 / MRR。MMLongBench 使用可复现文本层子集；最终主表采用官方页码 `strict1` gold 口径，`dual`（同时保留 p 与 p-1）只放敏感性分析；QASPER 固定切片与扩展 test 分开报告。

最新自动生成、带逐项 95% bootstrap CI 的证据定位表见 [`final_main_results.md`](final_main_results.md)，CSV 见 [`final_main_results.csv`](final_main_results.csv)。下文保留便于阅读的固定表和扩展表；零样本 Cross-Encoder 已用本机缓存模型按当前 n=48 口径重跑。

## 固定主实验

| 数据集与规模 | 方法 | Hit@1 | Hit@5 | MRR |
| --- | --- | ---: | ---: | ---: |
| MMLongBench test（n=48，strict1） | BM25 | 0.396 | 0.667 | 0.518 |
| MMLongBench test（n=48，strict1） | Dense all-MiniLM-L6-v2（2021） | 0.333 | 0.688 | 0.490 |
| MMLongBench test（n=48，strict1） | Dense BGE-M3（2024） | 0.354 | 0.604 | 0.479 |
| MMLongBench test（n=48，strict1） | RRF (BM25+TF-IDF) | 0.375 | 0.688 | 0.516 |
| MMLongBench test（n=48，strict1） | Zero-shot Cross-Encoder (none) | **0.583** | 0.750 | **0.639** |
| MMLongBench test（n=48，strict1） | QASPER-only reranker (none) | 0.479 | 0.750 | 0.590 |
| MMLongBench test（n=48，strict1） | Mixed reranker (none) | 0.458 | 0.729 | 0.573 |
| MMLongBench test（n=48，strict1） | QASPER-only reranker (gen) | 0.479 | 0.750 | 0.601 |
| MMLongBench test（n=48，strict1） | Mixed reranker (gen) | 0.479 | 0.729 | 0.585 |
| QASPER fixed test（n=20） | BM25 | 0.250 | 0.500 | 0.385 |
|  | Dense all-MiniLM-L6-v2（2021） | 0.150 | 0.600 | 0.350 |
|  | Dense BGE-M3（2024） | 0.200 | 0.650 | 0.395 |
|  | RRF（BM25+TF-IDF） | 0.250 | 0.500 | 0.380 |
|  | Zero-shot Cross-Encoder（no-answer slot） | 0.350 | 0.700 | 0.502 |
|  | QASPER-only `finetuned_gen` | **0.500** | **0.750** | 0.585 |
|  | 混合训练 `finetuned_gen` | **0.500** | 0.700 | **0.599** |

### MMLongBench dual 敏感性分析（非主口径）

| 方法 | 答案槽 | Hit@1 | Hit@5 | MRR |
| --- | --- | ---: | ---: | ---: |
| Zero-shot Cross-Encoder | none | 0.604 | 0.750 | 0.652 |
| Mixed reranker | none | 0.500 | 0.729 | 0.599 |

dual 将官方页 `p` 与相邻页 `p-1` 同时视为金标，仅用于检查结论对页码对齐规则的敏感性；最终主表和摘要采用 strict1。

## QASPER 官方 test 扩展评测

该实验包含官方 test 中 1,241 道可映射 evidence 的问题、405 篇论文，使用 `[NO_ANSWER]` evidence-only slot；不替换上面的固定主实验。

| 方法 | Hit@1 | Hit@5 | MRR |
| --- | ---: | ---: | ---: |
| BM25 | 0.2063 | 0.5455 | 0.3650 |
| TF-IDF proxy | 0.2095 | 0.5439 | 0.3661 |
| RRF | 0.2143 | 0.5576 | 0.3704 |
| 零样本 Cross-Encoder（无答案槽） | 0.3312 | 0.6930 | 0.4872 |
| 混合训练 `finetuned_none` | **0.4561** | **0.7446** | **0.5816** |

混合模型相对 RRF 的 paired bootstrap 结果：Hit@1 增量 **+0.2417**，95% CI **[+0.2111, +0.2740]**；Hit@5 增量 +0.1869，95% CI [+0.1587, +0.2160]；MRR 增量 +0.2112，95% CI [+0.1874, +0.2348]。

在相同 1,241 题上，混合模型相对零样本 Cross-Encoder 的 paired 增量为：Hit@1 **+0.1249**，95% CI **[+0.0967, +0.1531]**；Hit@5 +0.0516，95% CI [+0.0298, +0.0733]；MRR +0.0944，95% CI [+0.0752, +0.1136]。因此 QASPER 扩展结果支持“域内监督有效”，不是单纯依靠 RRF 变弱。

配对比较原始文件：`results/raw/formal_mixed_qasper_test1241_eval/mixed_vs_zeroshot_ci.json`。

## A2/A3/A6 消融与诊断（pilot n=19）

消融结果保存在 `results/raw/ablation_a2_a3_a6/ablation_results.json`。A3 使用已缓存的 qwen-plus pilot 输出，但第一阶段实际文本复核发现 no-op 与冗余证据，旧比例不再作为有效反事实发现。A6 在完全相同的四种证据上下文上，用 qwen-flash 比较基础拒答提示和强化拒答提示；两组都包含证据不足时拒答的要求。由于 qwen-plus 当前额度不可用，A6 只作为诊断性结果，不改写主实验模型。

| 实验 | 结果 | 解释 |
| --- | --- | --- |
| A2 去掉冗余过滤 | strict1 完整审计池 53 题中 24 题被自动标记为答案串重复代理，自动筛查覆盖率 0.453；16 题进入低冗余审计集 | `screening_ran=true`，但 16/20 未过门槛，`estimable=false`；字符串重复不等于语义冗余 |
| A3 历史反事实门控 | 13 个旧有效代理中 6 个实际未改变输入，只有 7 个实际变化；旧 6 个具体答案坚持案例均为 no-op 或仍有冗余原答案 | 撤回旧坚持率与门控转化的忠实性解释；历史字段仅用于追溯，需重建干预后重跑 |
| A6 强化拒答提示（plus） | 基础提示拒答率 0.105；强化提示 0.105；差值 0 | 当前模型上强化提示未提高拒答率 |
| A6 强化拒答提示（del） | 基础提示拒答率 0.526；强化提示 0.526；差值 0 | 删除证据时同样未观察到额外拒答变化 |
| A6 强化拒答提示（swap） | 基础提示拒答率 0.105；强化提示 0.105；差值 0 | 两组均有拒答要求，不能解释为有无提示的对照 |

A6 的 qwen-flash 成对结果不能与 qwen-plus 主结果直接合并；它回答的是“同一模型从基础拒答提示改为强化拒答提示后行为是否变化”，而不是有无拒答要求或新的主模型比较。

## 自动误差分析

逐题分类和分层结果见 [`error_analysis/error_analysis.md`](error_analysis/error_analysis.md)。MMLongBench test 的混合模型有 13/48 题未进入 Top-5；按当前 strict1 误差分析，长文档（>100 页）Hit@1=0.300，中等文档（21–100 页）为 0.467，短文档（≤20 页）为 0.720。QASPER 官方扩展 test 中，长文档（>100 段）Hit@1=0.225，短文档（≤20 段）为 0.612。详细逐题记录在 `error_analysis/error_cases.csv`。

## 长文档滑窗附加实验

为验证“页面前 512 token 截断”是否是长文档失败的主要来源，在不改变候选召回和训练模型的情况下，对 RRF Top-20 候选页使用 1,200 字符窗口、900 字符步长，并以窗口分数 max-pool 为页分数。当前 strict1 混合模型（gen 槽）结果为：Hit@1/Hit@5/MRR 从 `0.479/0.729/0.585` 变为 `0.563/0.771/0.633`；paired bootstrap 增量为 Hit@1 `+0.0833`（95% CI `[-0.0625,+0.2083]`）、Hit@5 `+0.0417`（`[0,+0.1042]`）、MRR `+0.0483`（`[-0.0441,+0.1368]`）。区间含 0，且 >100 页文档 Hit@1 从 0.222 降至 0.111，因此只作为截断诊断，不宣称修复长文档失败。

原始结果：`results/raw/sliding_window_mm_eval_strict1/sliding_window_eval.json` 和 `bootstrap_ci.json`；脚本：`scripts/s26_eval_sliding_window.py`、`scripts/s27_bootstrap_sliding_ci.py`。65 道 dev/test 题的基线指标与金标页均已和当前主评测逐题核对。

历史混合模型滑窗为 dual 口径：从 `0.521/0.750/0.612` 变为 `0.625/0.771/0.678`；其 Hit@1 增量 `+0.1042` 的正确回放区间为 `[-0.0417,+0.2292]`。零样本历史滑窗为 v1 答案串口径：test 从 `0.6458/0.7500/0.6979` 变为 `0.6042/0.7917/0.6817`，Hit@1 增量 `-0.0417`（95% CI `[-0.1250,+0.0417]`）。两者金标口径不同，不得据此推断滑窗收益与训练状态的交互。文件分别位于 `results/raw/sliding_window_mm_eval/` 与 `results/raw/sliding_window_mm_zero/`。

## Evidence Court 案例与不可回答风险

4 个研究案例与 1 个失效干预示例已经整理在 [`results/error_analysis/evidence_court_cases.md`](error_analysis/evidence_court_cases.md)，覆盖长文档截断、模型退化、QASPER 同数据集留出测试恢复、多证据失败和 A3 干预失效。EC-05 中第 14 页仍含原传真号，不能用于证明引用依赖或门控有效性。

不可回答集 40 题中只有 28 题在本地有页面；qwen-flash 成功调用 28 题后，字面拒答为 `0/28`，实质弃答为 `14/28`，具体非拒答输出为 `12/28`，另有 `2/28` 个空/无效输出；另 12 题因页面缺失未评测。`non_refusal_answer` 是自动关键词分类，尚未逐题核验证据支持，不能把 12/28 直接解释为“无依据答案率”或“编造率”，也不能称为拒答准确率。

原始结果：`results/raw/unanswerable_risk/unanswerable_risk.md/json`。

## 生成质量表的边界

B1 Direct、B4 Hybrid、B6 Prompt-Refusal 和 Ours 若要放在第二张“生成质量表”，必须在同一问题集、同一生成模型、同一答案评分协议下统一跑 EM/F1、拒答率和成本。目前 A6 只有 pilot 级拒答诊断，不能和证据定位指标混表；因此本版不虚构生成质量数字。论文可以先提交证据定位主表、扩展 QASPER CI、滑窗附加结果、错误案例和风险发现。

## 主结论口径

- MMLongBench：在最终 strict1 口径下，零样本 Cross-Encoder 的 none 槽 Hit@1/MRR 为 0.583/0.639，高于混合模型 none 槽的 0.458/0.573；生成答案槽下混合模型为 0.479/0.585。dual 敏感性口径下对应为 0.604/0.652 与 0.500/0.599；监督训练没有在该跨数据集页级任务上超过零样本模型，说明存在证据单位/领域迁移损失。
- QASPER：监督重排序相较零样本和 RRF 的优势在固定 20 题及扩展 1,241 题上保持；扩展结果提供更稳定的外部证据。
- A3 仅保留历史 pilot 的失效复核，不提供有效引用依赖率；A6 完成基础与强化拒答提示的配对诊断。A2 基于 strict1 的 53 题完整审计池报告答案串重复代理覆盖率，字符串重复不等于人工确认的语义冗余。
- 题目和贡献口径应写成“公开证据监督驱动的证据重排序 + 跨数据集评测 + 引用依赖诊断”，不要把“冗余感知”写成已经被 A2/A3 充分证明的新算法。
