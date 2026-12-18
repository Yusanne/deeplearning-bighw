# 固定切片主表独立复核（MMLongBench-Doc 当前主表口径 strict1）

> **审计范围说明（2026-12-18）：** 本复核对应 Qwen3-Reranker-8B 冻结后补充之前的 21 行主表快照，不包含新增的 Qwen3 两数据集结果。当前 27 行表由 `scripts/s25_build_final_results.py` 从原始 JSON 生成；Qwen3 的原始结果与 CI 见 `results/raw/qwen3_reranker_mm/`、`results/raw/qwen3_reranker_qasper_test1241/` 及 `results/raw/qwen3_vs_mixed_q1241_ci.json`。

由 `scripts/zhang_audit_main_results.py` 从逐题结果重新计算，再与仓库已发布的汇总逐格比对；脚本只读实验输出，不改写任何结果。完整检查项见 `main_results_crosscheck.json`，bootstrap 次数 2000，随机种子 2024201433。

**总体状态：`differences_found`**

## 1. 覆盖与分母

| 数据集 | split | 计划 | 共同题目 | 文档数 | 各管线实际评测 | 跨管线金标不一致 | 空金标题 |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: |
| MMLongBench-Doc | dev | 20 | 17 | 10 | dense=17，zeroshot=17，qasper_only=17，mixed=17 | 0 | 0 |
| MMLongBench-Doc | test | 60 | 48 | 34 | dense=48，zeroshot=48，qasper_only=48，mixed=48 | 0 | 2 |
| QASPER-fixed | dev | 20 | 20 | 20 | dense=20，zeroshot=20，qasper_only=20，mixed=20 | 0 | 0 |
| QASPER-fixed | test | 20 | 20 | 20 | dense=20，zeroshot=20，qasper_only=20，mixed=20 | 0 | 0 |
| QASPER-expanded | test | 1241 | 1241 | 405 | mixed=1241，zeroshot=1241 | 0 | 0 |

同一个检索方法（BM25 / TF-IDF / RRF）被写进了多个结果文件。它们的逐题指标应当完全相同，否则并排比较时取自不同文件的行就不可比。

| 数据集 | split | 方法 | 所在文件 | 比较题数 | 逐题不一致 |
| --- | --- | --- | --- | ---: | ---: |
| MMLongBench-Doc | dev | BM25 | dense、zeroshot、qasper_only、mixed | 17 | 0 |
| MMLongBench-Doc | dev | TF-IDF proxy | dense、zeroshot、qasper_only、mixed | 17 | 0 |
| MMLongBench-Doc | dev | RRF (BM25+TF-IDF) | dense、zeroshot、qasper_only、mixed | 17 | 0 |
| MMLongBench-Doc | test | BM25 | dense、zeroshot、qasper_only、mixed | 48 | 0 |
| MMLongBench-Doc | test | TF-IDF proxy | dense、zeroshot、qasper_only、mixed | 48 | 0 |
| MMLongBench-Doc | test | RRF (BM25+TF-IDF) | dense、zeroshot、qasper_only、mixed | 48 | 0 |
| QASPER-fixed | dev | BM25 | dense、zeroshot、qasper_only、mixed | 20 | 2 |
| QASPER-fixed | dev | TF-IDF proxy | dense、zeroshot、qasper_only、mixed | 20 | 2 |
| QASPER-fixed | dev | RRF (BM25+TF-IDF) | dense、zeroshot、qasper_only、mixed | 20 | 2 |
| QASPER-fixed | test | BM25 | dense、zeroshot、qasper_only、mixed | 20 | 5 |
| QASPER-fixed | test | TF-IDF proxy | dense、zeroshot、qasper_only、mixed | 20 | 4 |
| QASPER-fixed | test | RRF (BM25+TF-IDF) | dense、zeroshot、qasper_only、mixed | 20 | 5 |
| QASPER-expanded | test | BM25 | mixed、zeroshot | 1241 | 0 |
| QASPER-expanded | test | TF-IDF proxy | mixed、zeroshot | 1241 | 0 |
| QASPER-expanded | test | RRF (BM25+TF-IDF) | mixed、zeroshot | 1241 | 0 |

## 2. 共同题目主表（test）

所有方法在同一组题目上计算；MMLongBench 与 QASPER 的证据单位不同，不合并。

### MMLongBench-Doc（n=48）

| 方法 | 答案槽 | Hit@1 | Hit@5 | MRR |
| --- | --- | ---: | ---: | ---: |
| BM25 | none | 0.3958 | 0.6667 | 0.5178 |
| TF-IDF proxy | none | 0.3750 | 0.6667 | 0.5130 |
| RRF (BM25+TF-IDF) | none | 0.3750 | 0.6875 | 0.5163 |
| Dense MiniLM | none | 0.3333 | 0.6875 | 0.4897 |
| RRF (BM25+Dense) | none | 0.3333 | 0.7500 | 0.5295 |
| Zero-shot Cross-Encoder (none) | none | 0.5833 | 0.7500 | 0.6387 |
| QASPER-only 微调 (gen) | gen | 0.4792 | 0.7500 | 0.6007 |
| 混合微调 (gen) | gen | 0.4792 | 0.7292 | 0.5851 |

### QASPER-fixed（n=20）

| 方法 | 答案槽 | Hit@1 | Hit@5 | MRR |
| --- | --- | ---: | ---: | ---: |
| BM25 | none | 0.2500 | 0.5000 | 0.3803 |
| TF-IDF proxy | none | 0.2500 | 0.4500 | 0.3723 |
| RRF (BM25+TF-IDF) | none | 0.2500 | 0.5000 | 0.3755 |
| Dense MiniLM | none | 0.1500 | 0.6000 | 0.3498 |
| RRF (BM25+Dense) | none | 0.2500 | 0.6000 | 0.3885 |
| Zero-shot Cross-Encoder (none) | none | 0.3500 | 0.7000 | 0.5017 |
| QASPER-only 微调 (gen) | gen | 0.5000 | 0.7500 | 0.5850 |
| 混合微调 (gen) | gen | 0.5000 | 0.7000 | 0.5988 |

### QASPER-expanded（n=1241）

| 方法 | 答案槽 | Hit@1 | Hit@5 | MRR |
| --- | --- | ---: | ---: | ---: |
| BM25 | none | 0.2063 | 0.5455 | 0.3650 |
| TF-IDF proxy | none | 0.2095 | 0.5439 | 0.3661 |
| RRF (BM25+TF-IDF) | none | 0.2143 | 0.5576 | 0.3704 |
| Zero-shot Cross-Encoder (none) | none | 0.3312 | 0.6930 | 0.4872 |

## 3. 与 `results/final_main_results.csv` 的逐格比对

- 点估计：21 行 × 3 个指标中，与逐题重算不一致 **0** 处（按发布时的三位小数比较）。
- 样本数 n：不一致 **0** 行。
- 置信区间：与“用当前逐题结果重跑 s19 得到的区间”不一致 **0** 处。

## 4. bootstrap 文件回放

用项目自己的 `s19_bootstrap_ci.py` / `s30_compare_methods_ci.py` 算法、相同种子和调用顺序，对各 CI 文件对应的当前逐题结果重新运行。`ok`：与存档完全相同；`STALE`：点估计都对不上，说明评测重跑后这个 CI 文件没有重新生成，以它为来源的区间全部失效；`CI_DIFFERS`：点估计一致、只有区间端点有微小差别（随机流位置不同），不影响结论。

| bootstrap 文件 | 对应的逐题结果 | 状态 | 不一致的单元格数 |
| --- | --- | --- | ---: |
| `results/raw/dense_mm_eval/bootstrap_ci.json` | `results/raw/dense_mm_eval/dense_rerank.json` | ok | 0 |
| `results/raw/zeroshot_current_mm/bootstrap_ci.json` | `results/raw/zeroshot_current_mm/zeroshot_rerank.json` | ok | 0 |
| `results/raw/formal_qasper_mm_eval/bootstrap_ci.json` | `results/raw/formal_qasper_mm_eval/reranker_eval.json` | ok | 0 |
| `results/raw/formal_mixed_mm_eval/bootstrap_ci.json` | `results/raw/formal_mixed_mm_eval/reranker_eval.json` | ok | 0 |
| `results/raw/dense_qasper_eval/bootstrap_ci.json` | `results/raw/dense_qasper_eval/dense_rerank.json` | ok | 0 |
| `results/raw/zeroshot_current_qasper/bootstrap_ci.json` | `results/raw/zeroshot_current_qasper/zeroshot_rerank.json` | ok | 0 |
| `results/raw/formal_qasper_qasper_eval/bootstrap_ci.json` | `results/raw/formal_qasper_qasper_eval/reranker_eval.json` | ok | 0 |
| `results/raw/formal_mixed_qasper_eval/bootstrap_ci.json` | `results/raw/formal_mixed_qasper_eval/reranker_eval.json` | ok | 0 |
| `results/raw/formal_mixed_qasper_test1241_eval/bootstrap_ci.json` | `results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json` | ok | 0 |
| `results/raw/zeroshot_current_qasper_test1241/bootstrap_ci.json` | `results/raw/zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json` | ok | 0 |
| `results/raw/formal_mixed_mm_eval/mixed_vs_zeroshot_ci.json` | `results/raw/zeroshot_current_mm/zeroshot_rerank.json + results/raw/formal_mixed_mm_eval/reranker_eval.json` | STALE | 6 |
| `results/raw/formal_mixed_qasper_test1241_eval/mixed_vs_zeroshot_ci.json` | `results/raw/zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json + results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json` | ok | 0 |

## 5. 关键配对比较（test）

差值 = 前者 − 后者；方括号内为 95% bootstrap 区间，题目级按题重采样，文档聚类按 doc_id 整篇重采样。

### MMLongBench-Doc（n=48）

| 比较 | ΔHit@1 [题目级] | ΔHit@1 [文档聚类] | ΔMRR [题目级] | ΔHit@5 [题目级] |
| --- | --- | --- | --- | --- |
| 混合微调(none 槽) − 零样本(none 槽)：表 1 的同答案槽主比较 | -0.1250 [-0.2500, +0.0000] | -0.1250 [-0.2500, -0.0196] | -0.0656 [-0.1424, +0.0139] | -0.0208 [-0.0625, +0.0000] |
| 混合微调(gen 槽) − 零样本(none 槽)：跨答案槽比较，报告注明不混入 | -0.1042 [-0.2292, +0.0417] | -0.1042 [-0.2222, +0.0000] | -0.0537 [-0.1426, +0.0394] | -0.0208 [-0.0625, +0.0000] |
| QASPER-only(none 槽) − 零样本(none 槽)：同答案槽 | -0.1042 [-0.2292, +0.0000] | -0.1042 [-0.2292, +0.0192] | -0.0486 [-0.1188, +0.0183] | +0.0000 [+0.0000, +0.0000] |
| 混合微调 − QASPER-only（同为 none 槽） | -0.0208 [-0.1250, +0.0833] | -0.0208 [-0.1304, +0.0862] | -0.0170 [-0.0726, +0.0427] | -0.0208 [-0.0625, +0.0000] |
| 混合微调(none 槽) − Dense | +0.1250 [-0.0208, +0.2917] | +0.1250 [-0.0189, +0.2600] | +0.0835 [-0.0426, +0.2111] | +0.0417 [-0.0833, +0.1667] |
| 混合微调(none 槽) − RRF(BM25+TF-IDF) | +0.0833 [-0.0833, +0.2500] | +0.0833 [-0.0909, +0.2308] | +0.0569 [-0.0439, +0.1577] | +0.0417 [-0.0625, +0.1458] |
| 零样本(none 槽) − Dense | +0.2500 [+0.1042, +0.3958] | +0.2500 [+0.1224, +0.4048] | +0.1491 [+0.0327, +0.2625] | +0.0625 [-0.0625, +0.1667] |
| 答案槽效应：混合微调 gen 槽 − none 槽 | +0.0208 [-0.0625, +0.1042] | +0.0208 [-0.0656, +0.1250] | +0.0120 [-0.0410, +0.0710] | +0.0000 [-0.0625, +0.0625] |

### QASPER-fixed（n=20）

| 比较 | ΔHit@1 [题目级] | ΔHit@1 [文档聚类] | ΔMRR [题目级] | ΔHit@5 [题目级] |
| --- | --- | --- | --- | --- |
| 混合微调(none 槽) − 零样本(none 槽)：表 1 的同答案槽主比较 | +0.0500 [-0.1000, +0.2000] | +0.0500 [-0.1000, +0.2000] | +0.0442 [-0.0533, +0.1442] | +0.0000 [-0.1500, +0.1500] |
| 混合微调(gen 槽) − 零样本(none 槽)：跨答案槽比较，报告注明不混入 | +0.1500 [-0.0500, +0.3500] | +0.1500 [-0.0500, +0.3500] | +0.0971 [-0.0524, +0.2450] | +0.0000 [-0.1500, +0.1500] |
| QASPER-only(none 槽) − 零样本(none 槽)：同答案槽 | +0.0500 [-0.1500, +0.2500] | +0.0500 [-0.1500, +0.3000] | +0.0442 [-0.0750, +0.1658] | +0.0500 [+0.0000, +0.1500] |
| 混合微调 − QASPER-only（同为 none 槽） | +0.0000 [-0.1500, +0.1500] | +0.0000 [-0.1500, +0.1500] | +0.0000 [-0.0750, +0.0750] | -0.0500 [-0.1500, +0.0000] |
| 混合微调(none 槽) − Dense | +0.2500 [+0.0000, +0.5000] | +0.2500 [+0.0000, +0.4500] | +0.1960 [+0.0013, +0.3844] | +0.1000 [-0.1000, +0.3000] |
| 混合微调(none 槽) − RRF(BM25+TF-IDF) | +0.1500 [-0.0500, +0.3500] | +0.1500 [-0.0500, +0.3500] | +0.1703 [+0.0193, +0.3256] | +0.2000 [+0.0000, +0.4500] |
| 零样本(none 槽) − Dense | +0.2000 [+0.0000, +0.4500] | +0.2000 [-0.0500, +0.4000] | +0.1519 [-0.0377, +0.3383] | +0.1000 [-0.1000, +0.3500] |
| 答案槽效应：混合微调 gen 槽 − none 槽 | +0.1000 [+0.0000, +0.2500] | +0.1000 [+0.0000, +0.2500] | +0.0530 [-0.0357, +0.1625] | +0.0000 [-0.1500, +0.1500] |

Hit@5 的区分度（test）：

- MMLongBench-Doc：Zero-shot Cross-Encoder (none) 与 混合微调 (gen) 的 Hit@5 在 47/48 题上相同（98%）。
- MMLongBench-Doc：Zero-shot Cross-Encoder (none) 与 QASPER-only 微调 (gen) 的 Hit@5 在 48/48 题上相同（100%）。
- MMLongBench-Doc：混合微调 (gen) 与 Dense MiniLM 的 Hit@5 在 38/48 题上相同（79%）。
- QASPER-fixed：Zero-shot Cross-Encoder (none) 与 混合微调 (gen) 的 Hit@5 在 18/20 题上相同（90%）。
- QASPER-fixed：Zero-shot Cross-Encoder (none) 与 QASPER-only 微调 (gen) 的 Hit@5 在 19/20 题上相同（95%）。
- QASPER-fixed：混合微调 (gen) 与 Dense MiniLM 的 Hit@5 在 14/20 题上相同（70%）。


## 6. 答案槽与 oracle（test，仅供参考）

gen 槽是运行时设置（模型看到自己生成的答案）；none 槽不看答案；gold oracle 槽把金标答案喂给模型，只在 dev/test 上作为上限参考，不是运行时方法，不能进入主表。

| 数据集 | 方法 | Hit@1 | Hit@5 | MRR |
| --- | --- | ---: | ---: | ---: |
| MMLongBench-Doc | Zero-shot Cross-Encoder (none) | 0.5833 | 0.7500 | 0.6387 |
| MMLongBench-Doc | Zero-shot Cross-Encoder (gold oracle, 非运行时) | 0.5625 | 0.7708 | 0.6316 |
| MMLongBench-Doc | QASPER-only 微调 (none) | 0.4792 | 0.7500 | 0.5901 |
| MMLongBench-Doc | QASPER-only 微调 (gen) | 0.4792 | 0.7500 | 0.6007 |
| MMLongBench-Doc | 混合微调 (none) | 0.4583 | 0.7292 | 0.5731 |
| MMLongBench-Doc | 混合微调 (gen) | 0.4792 | 0.7292 | 0.5851 |
| QASPER-fixed | Zero-shot Cross-Encoder (none) | 0.3500 | 0.7000 | 0.5017 |
| QASPER-fixed | Zero-shot Cross-Encoder (gold oracle, 非运行时) | 0.6000 | 0.7000 | 0.6375 |
| QASPER-fixed | QASPER-only 微调 (none) | 0.4000 | 0.7500 | 0.5458 |
| QASPER-fixed | QASPER-only 微调 (gen) | 0.5000 | 0.7500 | 0.5850 |
| QASPER-fixed | 混合微调 (none) | 0.4000 | 0.7000 | 0.5458 |
| QASPER-fixed | 混合微调 (gen) | 0.5000 | 0.7000 | 0.5988 |
| QASPER-expanded | Zero-shot Cross-Encoder (none) | 0.3312 | 0.6930 | 0.4872 |
| QASPER-expanded | 混合微调 (none) | 0.4561 | 0.7446 | 0.5816 |

## 7. gold 口径 v1 → 当前口径（MMLongBench-Doc 为 strict1）的影响

v1 文件取自 git 历史 `81115e9`，当前口径为工作区结果（冻结协议 `mmlongbench_gold_base: strict1`）；QASPER 的金标口径没有变过。“金标变化”指该题金标页集合不同，“完全无交集”指两种口径的金标没有任何共同页；“与官方证据页原值无交集”指 v1 金标与数据集 `evidence_pages` 的数字直接当作页号比较。

### MMLongBench-Doc dev（比较 17 题）

- 金标变化 **12** 题；与当前金标完全无交集 **2** 题；与官方证据页原值无交集 **7** 题。
- 每题金标页数：基线口径平均 **7.35** 页（最多 43 页），当前口径平均 **2.53** 页（最多 15 页）。

| 方法 | n | 基线 Hit@1 → 当前 | 基线 Hit@5 → 当前 | 基线 MRR → 当前 | Hit@1 翻转题数 |
| --- | ---: | --- | --- | --- | --- |
| BM25 | 17 | 0.4706 → 0.4118 | 0.8235 → 0.7647 | 0.6162 → 0.5780 | 5 |
| TF-IDF proxy | 17 | 0.5294 → 0.4706 | 0.7059 → 0.6471 | 0.6285 → 0.5712 | 5 |
| RRF (BM25+TF-IDF) | 17 | 0.4706 → 0.4118 | 0.7059 → 0.6471 | 0.6070 → 0.5642 | 5 |
| Dense MiniLM | 17 | 0.2941 → 0.2353 | 0.7647 → 0.6471 | 0.5113 → 0.4397 | 5 |
| RRF (BM25+Dense) | 17 | 0.4706 → 0.4118 | 0.8235 → 0.7059 | 0.6152 → 0.5625 | 7 |
| Zero-shot Cross-Encoder (none) | 17 | 0.3529 → 0.4706 | 0.8824 → 0.8235 | 0.5906 → 0.6275 | 4 |
| QASPER-only 微调 (gen) | 17 | 0.8824 → 0.7647 | 0.9412 → 0.8824 | 0.9078 → 0.8221 | 4 |
| 混合微调 (gen) | 17 | 0.8235 → 0.7059 | 0.9412 → 0.8824 | 0.8824 → 0.8000 | 4 |
| QASPER-only 微调 (none) | 17 | 0.7647 → 0.6471 | 0.8824 → 0.8235 | 0.8261 → 0.7389 | 4 |
| 混合微调 (none) | 17 | 0.7647 → 0.7059 | 0.9412 → 0.8824 | 0.8529 → 0.7951 | 3 |
| Zero-shot Cross-Encoder (gold oracle, 非运行时) | 17 | 0.7059 → 0.5882 | 0.9412 → 0.8824 | 0.8289 → 0.7461 | 4 |

### MMLongBench-Doc test（比较 48 题）

- 金标变化 **44** 题；与当前金标完全无交集 **6** 题；与官方证据页原值无交集 **10** 题。
- 每题金标页数：基线口径平均 **11.92** 页（最多 177 页），当前口径平均 **1.56** 页（最多 6 页）。

| 方法 | n | 基线 Hit@1 → 当前 | 基线 Hit@5 → 当前 | 基线 MRR → 当前 | Hit@1 翻转题数 |
| --- | ---: | --- | --- | --- | --- |
| BM25 | 48 | 0.5000 → 0.3958 | 0.7500 → 0.6667 | 0.6049 → 0.5178 | 11 |
| TF-IDF proxy | 48 | 0.5208 → 0.3750 | 0.7500 → 0.6667 | 0.6381 → 0.5130 | 11 |
| RRF (BM25+TF-IDF) | 48 | 0.5417 → 0.3750 | 0.7500 → 0.6875 | 0.6326 → 0.5163 | 12 |
| Dense MiniLM | 48 | 0.5417 → 0.3333 | 0.8333 → 0.6875 | 0.6613 → 0.4897 | 14 |
| RRF (BM25+Dense) | 48 | 0.4375 → 0.3333 | 0.7708 → 0.7500 | 0.6073 → 0.5295 | 11 |
| Zero-shot Cross-Encoder (none) | 48 | 0.6458 → 0.5833 | 0.7500 → 0.7500 | 0.6979 → 0.6387 | 9 |
| QASPER-only 微调 (gen) | 48 | 0.5625 → 0.4792 | 0.7292 → 0.7500 | 0.6487 → 0.6007 | 10 |
| 混合微调 (gen) | 48 | 0.5833 → 0.4792 | 0.7500 → 0.7292 | 0.6552 → 0.5851 | 9 |
| QASPER-only 微调 (none) | 48 | 0.5417 → 0.4792 | 0.7292 → 0.7500 | 0.6311 → 0.5901 | 11 |
| 混合微调 (none) | 48 | 0.5208 → 0.4583 | 0.7292 → 0.7292 | 0.6261 → 0.5731 | 11 |
| Zero-shot Cross-Encoder (gold oracle, 非运行时) | 48 | 0.6250 → 0.5625 | 0.7708 → 0.7708 | 0.6935 → 0.6316 | 9 |

### QASPER-fixed dev（比较 20 题）

- 金标变化 **0** 题；与当前金标完全无交集 **0** 题；与官方证据页原值无交集 **0** 题。
- 每题金标页数：基线口径平均 **1.5** 页（最多 4 页），当前口径平均 **1.5** 页（最多 4 页）。

| 方法 | n | 基线 Hit@1 → 当前 | 基线 Hit@5 → 当前 | 基线 MRR → 当前 | Hit@1 翻转题数 |
| --- | ---: | --- | --- | --- | --- |
| BM25 | 20 | 0.4500 → 0.4500 | 0.4500 → 0.4500 | 0.4922 → 0.4919 | 0 |
| TF-IDF proxy | 20 | 0.4000 → 0.4000 | 0.4500 → 0.4500 | 0.4667 → 0.4665 | 0 |
| RRF (BM25+TF-IDF) | 20 | 0.4500 → 0.4500 | 0.4500 → 0.4500 | 0.4885 → 0.4882 | 0 |
| Dense MiniLM | 20 | 0.2000 → 0.2000 | 0.5000 → 0.5000 | 0.3255 → 0.3255 | 0 |
| RRF (BM25+Dense) | 20 | 0.3000 → 0.3000 | 0.5500 → 0.5500 | 0.3979 → 0.3979 | 0 |
| Zero-shot Cross-Encoder (none) | 20 | 0.4000 → 0.4000 | 0.6000 → 0.6000 | 0.4971 → 0.4971 | 0 |
| QASPER-only 微调 (gen) | 20 | 0.5000 → 0.5000 | 0.7000 → 0.7000 | 0.6018 → 0.6018 | 0 |
| 混合微调 (gen) | 20 | 0.4500 → 0.4500 | 0.6500 → 0.6500 | 0.5650 → 0.5650 | 0 |
| QASPER-only 微调 (none) | 20 | 0.5000 → 0.5000 | 0.8000 → 0.8000 | 0.6199 → 0.6199 | 0 |
| 混合微调 (none) | 20 | 0.3500 → 0.3500 | 0.8000 → 0.8000 | 0.5409 → 0.5409 | 0 |
| Zero-shot Cross-Encoder (gold oracle, 非运行时) | 20 | 0.5000 → 0.5000 | 0.7000 → 0.7000 | 0.5888 → 0.5888 | 0 |

### QASPER-fixed test（比较 20 题）

- 金标变化 **0** 题；与当前金标完全无交集 **0** 题；与官方证据页原值无交集 **0** 题。
- 每题金标页数：基线口径平均 **1.05** 页（最多 2 页），当前口径平均 **1.05** 页（最多 2 页）。

| 方法 | n | 基线 Hit@1 → 当前 | 基线 Hit@5 → 当前 | 基线 MRR → 当前 | Hit@1 翻转题数 |
| --- | ---: | --- | --- | --- | --- |
| BM25 | 20 | 0.2500 → 0.2500 | 0.5000 → 0.5000 | 0.3845 → 0.3803 | 0 |
| TF-IDF proxy | 20 | 0.2500 → 0.2500 | 0.4500 → 0.4500 | 0.3773 → 0.3723 | 0 |
| RRF (BM25+TF-IDF) | 20 | 0.2500 → 0.2500 | 0.5000 → 0.5000 | 0.3799 → 0.3755 | 0 |
| Dense MiniLM | 20 | 0.1500 → 0.1500 | 0.6000 → 0.6000 | 0.3498 → 0.3498 | 0 |
| RRF (BM25+Dense) | 20 | 0.2500 → 0.2500 | 0.6000 → 0.6000 | 0.3885 → 0.3885 | 0 |
| Zero-shot Cross-Encoder (none) | 20 | 0.3500 → 0.3500 | 0.7000 → 0.7000 | 0.5017 → 0.5017 | 0 |
| QASPER-only 微调 (gen) | 20 | 0.5000 → 0.5000 | 0.7500 → 0.7500 | 0.5850 → 0.5850 | 0 |
| 混合微调 (gen) | 20 | 0.5000 → 0.5000 | 0.7000 → 0.7000 | 0.5988 → 0.5988 | 0 |
| QASPER-only 微调 (none) | 20 | 0.4000 → 0.4000 | 0.7500 → 0.7500 | 0.5458 → 0.5458 | 0 |
| 混合微调 (none) | 20 | 0.4000 → 0.4000 | 0.7000 → 0.7000 | 0.5458 → 0.5458 | 0 |
| Zero-shot Cross-Encoder (gold oracle, 非运行时) | 20 | 0.6000 → 0.6000 | 0.7000 → 0.7000 | 0.6375 → 0.6375 | 0 |

- **QASPER-expanded**：未验证（该数据集没有 v1 口径的基线文件。）

## 7b. dual → 当前口径（strict1）的影响（MMLongBench-Doc）

dual 文件取自 git 历史 `cbfc2b7`，当时主表采用 dual（官方证据页及其前一页都算金标）；当前主表只保留官方页的前一页（strict1）。这是主表数字在 2026-12-08 前后不同的原因。

### MMLongBench-Doc dev（比较 17 题）

- 金标变化 **16** 题；与当前金标完全无交集 **0** 题；与官方证据页原值无交集 **0** 题。
- 每题金标页数：基线口径平均 **3.82** 页（最多 15 页），当前口径平均 **2.53** 页（最多 15 页）。

| 方法 | n | 基线 Hit@1 → 当前 | 基线 Hit@5 → 当前 | 基线 MRR → 当前 | Hit@1 翻转题数 |
| --- | ---: | --- | --- | --- | --- |
| BM25 | 17 | 0.5294 → 0.4118 | 0.8235 → 0.7647 | 0.6741 → 0.5780 | 2 |
| TF-IDF proxy | 17 | 0.5294 → 0.4706 | 0.7059 → 0.6471 | 0.6265 → 0.5712 | 1 |
| RRF (BM25+TF-IDF) | 17 | 0.5294 → 0.4118 | 0.7647 → 0.6471 | 0.6540 → 0.5642 | 2 |
| Dense MiniLM | 17 | 0.3529 → 0.2353 | 0.7059 → 0.6471 | 0.5347 → 0.4397 | 2 |
| RRF (BM25+Dense) | 17 | 0.4118 → 0.4118 | 0.7647 → 0.7059 | 0.5843 → 0.5625 | 0 |
| Zero-shot Cross-Encoder (none) | 17 | 0.5294 → 0.4706 | 0.8824 → 0.8235 | 0.6863 → 0.6275 | 1 |
| QASPER-only 微调 (gen) | 17 | 0.7647 → 0.7647 | 0.8824 → 0.8824 | 0.8270 → 0.8221 | 0 |
| 混合微调 (gen) | 17 | 0.7059 → 0.7059 | 0.8824 → 0.8824 | 0.8000 → 0.8000 | 0 |
| QASPER-only 微调 (none) | 17 | 0.6471 → 0.6471 | 0.8235 → 0.8235 | 0.7389 → 0.7389 | 0 |
| 混合微调 (none) | 17 | 0.7059 → 0.7059 | 0.8824 → 0.8824 | 0.7951 → 0.7951 | 0 |
| Zero-shot Cross-Encoder (gold oracle, 非运行时) | 17 | 0.6471 → 0.5882 | 0.9412 → 0.8824 | 0.7990 → 0.7461 | 1 |

### MMLongBench-Doc test（比较 48 题）

- 金标变化 **47** 题；与当前金标完全无交集 **2** 题；与官方证据页原值无交集 **1** 题。
- 每题金标页数：基线口径平均 **2.77** 页（最多 7 页），当前口径平均 **1.56** 页（最多 6 页）。

| 方法 | n | 基线 Hit@1 → 当前 | 基线 Hit@5 → 当前 | 基线 MRR → 当前 | Hit@1 翻转题数 |
| --- | ---: | --- | --- | --- | --- |
| BM25 | 48 | 0.4375 → 0.3958 | 0.7083 → 0.6667 | 0.5526 → 0.5178 | 2 |
| TF-IDF proxy | 48 | 0.4167 → 0.3750 | 0.7292 → 0.6667 | 0.5646 → 0.5130 | 2 |
| RRF (BM25+TF-IDF) | 48 | 0.4167 → 0.3750 | 0.7292 → 0.6875 | 0.5562 → 0.5163 | 2 |
| Dense MiniLM | 48 | 0.4583 → 0.3333 | 0.8125 → 0.6875 | 0.6084 → 0.4897 | 6 |
| RRF (BM25+Dense) | 48 | 0.3750 → 0.3333 | 0.7917 → 0.7500 | 0.5687 → 0.5295 | 2 |
| Zero-shot Cross-Encoder (none) | 48 | 0.6042 → 0.5833 | 0.7500 → 0.7500 | 0.6518 → 0.6387 | 1 |
| QASPER-only 微调 (gen) | 48 | 0.5208 → 0.4792 | 0.7500 → 0.7500 | 0.6233 → 0.6007 | 2 |
| 混合微调 (gen) | 48 | 0.5208 → 0.4792 | 0.7500 → 0.7292 | 0.6118 → 0.5851 | 2 |
| QASPER-only 微调 (none) | 48 | 0.5208 → 0.4792 | 0.7500 → 0.7500 | 0.6200 → 0.5901 | 2 |
| 混合微调 (none) | 48 | 0.5000 → 0.4583 | 0.7292 → 0.7292 | 0.5988 → 0.5731 | 2 |
| Zero-shot Cross-Encoder (gold oracle, 非运行时) | 48 | 0.5833 → 0.5625 | 0.7708 → 0.7708 | 0.6446 → 0.6316 | 1 |

逐题变化清单见本地 `results/tables/gold_v1_v2_impact.csv` 与 `gold_dual_current_impact.csv`。

## 8. 需要处理

- bootstrap 文件 `results/raw/formal_mixed_mm_eval/mixed_vs_zeroshot_ci.json` 与当前逐题结果不一致（6 个单元格）：评测重跑后没有重新生成，以它为来源的 CI 都不能继续使用。
- mmlongbench_doc/test 有一题金标为空（`52b3137455e7ca4df65021a200aef724.pdf`：“What is the sum of the files size of the 2 files with the smallest file size in the table on page 98?”，官方证据页 []）：任何方法都无法命中，却计入分母；应作为数据异常单独说明。
- mmlongbench_doc/test 有一题金标为空（`edb88a99670417f64a6b719646aed326.pdf`：“Where is the complainant from? Your answer should be formatted as "[City], [State]"”，官方证据页 [0]）：任何方法都无法命中，却计入分母；应作为数据异常单独说明。
- QASPER-fixed dev：同一检索方法在不同结果文件中的逐题指标不同（dense、zeroshot / qasper_only、mixed 两批文件；BM25 2、TF-IDF proxy 2、RRF (BM25+TF-IDF) 2 题不同），并排比较时应统一取同一批文件。
- QASPER-fixed test：同一检索方法在不同结果文件中的逐题指标不同（dense、zeroshot / qasper_only、mixed 两批文件；BM25 5、TF-IDF proxy 4、RRF (BM25+TF-IDF) 5 题不同），并排比较时应统一取同一批文件。
