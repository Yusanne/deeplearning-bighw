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

消融结果保存在 `results/raw/ablation_a2_a3_a6/ablation_results.json`。A3 使用已缓存的 qwen-plus pilot 输出；A6 在完全相同的四种证据上下文上，用 qwen-flash 分别运行普通提示和 Prompt-Refusal。由于 qwen-plus 当前额度不可用，A6 只作为诊断性结果，不改写主实验模型。

| 实验 | 结果 | 解释 |
| --- | --- | --- |
| A2 去掉冗余过滤 | strict1 完整审计池 53 题中 24 题被自动标记为答案串重复代理，自动筛查覆盖率 0.453；16 题进入低冗余审计集 | A2 作为筛查覆盖与边界诊断，不把字符串重复直接等同于语义冗余 |
| A3 不使用反事实门控 | swap gate coverage 0.684；门控前 swap 持续原答案 0.684（19 题） | 其中 8 个“有效替换且答案不变”案例会被门控转为拒答；这是策略诊断，不是准确率 |
| A6 Prompt-Refusal（plus） | 普通拒答率 0.105；Prompt-Refusal 0.105；差值 0 | 有证据时提示词没有额外收益 |
| A6 Prompt-Refusal（del） | 普通拒答率 0.526；Prompt-Refusal 0.526；差值 0 | 删除证据时也没有观察到额外拒答收益 |
| A6 Prompt-Refusal（swap） | 普通拒答率 0.105；Prompt-Refusal 0.105；差值 0 | 仅靠一句拒答提示不能替代反事实诊断 |

A6 的 qwen-flash 成对结果不能与 qwen-plus 主结果直接合并；它回答的是“同一模型换一条提示是否改变行为”，而不是新的主模型比较。

## 自动误差分析

逐题分类和分层结果见 [`error_analysis/error_analysis.md`](error_analysis/error_analysis.md)。MMLongBench test 的混合模型有 13/48 题未进入 Top-5；按当前 strict1 误差分析，长文档（>100 页）Hit@1=0.300，中等文档（21–100 页）为 0.467，短文档（≤20 页）为 0.720。QASPER 官方扩展 test 中，长文档（>100 段）Hit@1=0.225，短文档（≤20 段）为 0.612。详细逐题记录在 `error_analysis/error_cases.csv`。

## 长文档滑窗附加实验

为验证“页面前 512 token 截断”是否是长文档失败的主要来源，在不改变候选召回和训练模型的情况下，对 RRF Top-20 候选页使用 1,200 字符窗口、900 字符步长，并以窗口分数 max-pool 为页分数。该附加实验沿用 dual 敏感性口径：混合模型从 `0.521/0.750/0.612` 提升到 `0.625/0.771/0.678`；paired bootstrap 增量为 Hit@1 `+0.1042`（95% CI `[-0.0208,+0.2292]`）、Hit@5 `+0.0208`（`[0,+0.0625]`）、MRR `+0.0660`（`[-0.0271,+0.1580]`）。该结果支持把截断作为误差来源，但区间较宽，只放附录/误差分析，不替换 strict1 冻结主表。

原始结果：`results/raw/sliding_window_mm_eval/sliding_window_eval.json` 和 `bootstrap_ci.json`；脚本：`scripts/s26_eval_sliding_window.py`、`scripts/s27_bootstrap_sliding_ci.py`。

为判断这是不是普适的截断收益，同样对零样本 Cross-Encoder 做了滑窗对照（dual 敏感性口径）：test 从 `0.6458/0.7500/0.6979` 变为 `0.6042/0.7917/0.6817`，Hit@1 paired 增量 `-0.0417`（95% CI `[-0.1250,+0.0417]`）。滑窗收益与训练状态存在交互。因此滑窗不是通用的“必然增益”，更适合作为“训练模型与输入分块策略存在交互”的附录发现。

## Evidence Court 案例与不可回答风险

5 个可展示案例已经整理在 [`results/error_analysis/evidence_court_cases.md`](error_analysis/evidence_court_cases.md)，覆盖长文档截断、模型退化、QASPER 外部恢复、多证据失败和 A3 证据依赖诊断。

不可回答集 40 题中只有 28 题在本地有页面；qwen-flash 成功调用 28 题后，字面拒答率为 `0/28`，实质弃答为 `14/28`，给出具体无依据答案为 `12/28`，另有 `2/28` 个空/无效输出；另 12 题因页面缺失未评测。这个结果不是成功，而是一个重要风险发现：当前生成侧在“无证据”条件下约一半解释性弃答，约四成给出具体答案，另有少量格式异常，报告中应分别报告这些行为，不应称为拒答准确率。

原始结果：`results/raw/unanswerable_risk/unanswerable_risk.md/json`。

## 生成质量表的边界

B1 Direct、B4 Hybrid、B6 Prompt-Refusal 和 Ours 若要放在第二张“生成质量表”，必须在同一问题集、同一生成模型、同一答案评分协议下统一跑 EM/F1、拒答率和成本。目前 A6 只有 pilot 级拒答诊断，不能和证据定位指标混表；因此本版不虚构生成质量数字。论文可以先提交证据定位主表、扩展 QASPER CI、滑窗附加结果、错误案例和风险发现。

## 主结论口径

- MMLongBench：在最终 strict1 口径下，零样本 Cross-Encoder 的 none 槽 Hit@1/MRR 为 0.583/0.639，高于混合模型 none 槽的 0.458/0.573；生成答案槽下混合模型为 0.479/0.585。dual 敏感性口径下对应为 0.604/0.652 与 0.500/0.599；监督训练没有在该跨数据集页级任务上超过零样本模型，说明存在证据单位/领域迁移损失。
- QASPER：监督重排序相较零样本和 RRF 的优势在固定 20 题及扩展 1,241 题上保持；扩展结果提供更稳定的外部证据。
- A3 与 A6 已完成 pilot 级诊断；A2 基于 strict1 的 53 题完整审计池报告答案串重复代理覆盖率，语义冗余仍需谨慎解释。报告中不把字符串重复伪装成已完成人工确认的冗余标签。
- 题目和贡献口径应写成“公开证据监督驱动的证据重排序 + 跨数据集评测 + 引用依赖诊断”，不要把“冗余感知”写成已经被 A2/A3 充分证明的新算法。
