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

## 主结论口径

- MMLongBench：混合模型赢 Hit@1，但 Dense 赢 Hit@5 和 MRR；不能宣称一个方法全面胜出。
- QASPER：监督重排序优势在固定 20 题和扩展 1,241 题上都保持，扩展结果提供更稳定的外部证据。
- 仍未运行：A2 去掉冗余过滤、A3 去掉反事实检查、A6 Prompt-Refusal。没有对应实验产物前，不在报告中写成已完成消融。
