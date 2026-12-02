# CiteFaith 主结果表（截至 2026-12-02）

所有指标均为 Evidence Hit@1 / Hit@5 / MRR。MMLongBench 使用可复现文本层子集；QASPER 固定切片与扩展 test 分开报告。

## 固定主实验

| 数据集与规模 | 方法 | Hit@1 | Hit@5 | MRR |
| --- | --- | ---: | ---: | ---: |
| MMLongBench test（n=48） | BM25 | 0.500 | 0.750 | 0.605 |
|  | Dense `all-MiniLM-L6-v2` | 0.542 | **0.833** | **0.661** |
|  | RRF（BM25+TF-IDF） | 0.542 | 0.750 | 0.633 |
|  | QASPER-only `finetuned_gen` | 0.562 | 0.729 | 0.649 |
|  | 混合训练 `finetuned_gen` | **0.583** | 0.750 | 0.655 |
| QASPER fixed test（n=20） | BM25 | 0.250 | 0.500 | 0.385 |
|  | Dense `all-MiniLM-L6-v2` | 0.150 | 0.600 | 0.350 |
|  | RRF（BM25+TF-IDF） | 0.250 | 0.500 | 0.380 |
|  | QASPER-only `finetuned_gen` | **0.500** | **0.750** | 0.585 |
|  | 混合训练 `finetuned_gen` | **0.500** | 0.700 | **0.599** |

## QASPER 官方 test 扩展评测

该实验包含官方 test 中 1,241 道可映射 evidence 的问题、405 篇论文，使用 `[NO_ANSWER]` evidence-only slot；不替换上面的固定主实验。

| 方法 | Hit@1 | Hit@5 | MRR |
| --- | ---: | ---: | ---: |
| BM25 | 0.2063 | 0.5455 | 0.3650 |
| TF-IDF proxy | 0.2095 | 0.5439 | 0.3661 |
| RRF | 0.2143 | 0.5576 | 0.3704 |
| 混合训练 `finetuned_none` | **0.4561** | **0.7446** | **0.5816** |

混合模型相对 RRF 的 paired bootstrap 结果：Hit@1 增量 **+0.2417**，95% CI **[+0.2111, +0.2740]**；Hit@5 增量 +0.1869，95% CI [+0.1587, +0.2160]；MRR 增量 +0.2112，95% CI [+0.1874, +0.2348]。

## A2/A3/A6 消融与诊断（pilot n=19）

消融结果保存在 `results/raw/ablation_a2_a3_a6/ablation_results.json`。A3 使用已缓存的 qwen-plus pilot 输出；A6 在完全相同的四种证据上下文上，用 qwen-flash 分别运行普通提示和 Prompt-Refusal。由于 qwen-plus 当前额度不可用，A6 只作为诊断性结果，不改写主实验模型。

| 实验 | 结果 | 解释 |
| --- | --- | --- |
| A2 去掉冗余过滤 | 审计池 29 题中冗余标记 0 题，覆盖率 0.000 | 当前冻结样本无法估计 A2；不人为制造冗余样本 |
| A3 不使用反事实门控 | swap gate coverage 0.684；门控前 swap 持续原答案 0.684（19 题） | 其中 8 个“有效替换且答案不变”案例会被门控转为拒答；这是策略诊断，不是准确率 |
| A6 Prompt-Refusal（plus） | 普通拒答率 0.105；Prompt-Refusal 0.105；差值 0 | 有证据时提示词没有额外收益 |
| A6 Prompt-Refusal（del） | 普通拒答率 0.526；Prompt-Refusal 0.526；差值 0 | 删除证据时也没有观察到额外拒答收益 |
| A6 Prompt-Refusal（swap） | 普通拒答率 0.105；Prompt-Refusal 0.105；差值 0 | 仅靠一句拒答提示不能替代反事实诊断 |

A6 的 qwen-flash 成对结果不能与 qwen-plus 主结果直接合并；它回答的是“同一模型换一条提示是否改变行为”，而不是新的主模型比较。

## 自动误差分析

逐题分类和分层结果见 [`results/error_analysis/error_analysis.md`](error_analysis/error_analysis.md)。MMLongBench test 的混合模型有 12/48 题未进入 Top-5；长文档（>100 页）Hit@1=0.400，短文档（≤20 页）为 0.760。QASPER 官方扩展 test 中，长文档（>100 段）Hit@1=0.225，短文档（≤20 段）为 0.612。详细逐题记录在 `results/error_analysis/error_cases.csv`。

## 主结论口径

- MMLongBench：混合模型赢 Hit@1，但 Dense 赢 Hit@5 和 MRR；不能宣称一个方法全面胜出。
- QASPER：监督重排序优势在固定 20 题和扩展 1,241 题上都保持，扩展结果提供更稳定的外部证据。
- A3 与 A6 已完成 pilot 级诊断；A2 因当前自动审计池没有冗余标记样本而不可估计。报告中应把 A2 写成覆盖率/可估计性限制，不把它伪装成零差异实验。
