# 自动生成的最终主表

点估计与 95% bootstrap CI 均由 `project/scripts/s25_build_final_results.py` 从原始 JSON 自动生成；不要手工修改数字。
零样本 Cross-Encoder 已使用本机缓存模型按当前冻结口径重跑；MMLongBench 缺失页题目自动跳过，最终 test n=48。

| 数据集 / split | 方法 | n | Hit@1 [95% CI] | Hit@5 [95% CI] | MRR [95% CI] |
| --- | --- | ---: | --- | --- | --- |
| MMLongBench-Doc / test | BM25 | 48 | 0.3960 [0.2708, 0.5417] | 0.6670 [0.5208, 0.7917] | 0.5180 [0.3968, 0.6370] |
| MMLongBench-Doc / test | Dense MiniLM | 48 | 0.3330 [0.2083, 0.4792] | 0.6880 [0.5625, 0.8125] | 0.4900 [0.3851, 0.5951] |
| MMLongBench-Doc / test | Dense BGE-M3 (2024) | 48 | 0.3540 [0.2292, 0.5000] | 0.6040 [0.4792, 0.7500] | 0.4790 [0.3688, 0.5957] |
| MMLongBench-Doc / test | RRF (BM25+TF-IDF) | 48 | 0.3750 [0.2500, 0.5208] | 0.6880 [0.5625, 0.8125] | 0.5160 [0.3973, 0.6284] |
| MMLongBench-Doc / test | Zero-shot Cross-Encoder (none) | 48 | 0.5830 [0.4375, 0.7292] | 0.7500 [0.6250, 0.8542] | 0.6390 [0.5174, 0.7687] |
| MMLongBench-Doc / test | BGE-Reranker-v2-m3 (none) | 48 | 0.4790 [0.3333, 0.6250] | 0.7500 [0.6250, 0.8750] | 0.5920 [0.4708, 0.7125] |
| MMLongBench-Doc / test | Qwen3-Reranker-8B (none) | 48 | 0.4583 [0.3125, 0.6042] | 0.7500 [0.6250, 0.8750] | 0.5769 [0.4627, 0.6934] |
| MMLongBench-Doc / test | QASPER-only reranker (none) | 48 | 0.4790 [0.3333, 0.6250] | 0.7500 [0.6250, 0.8750] | 0.5900 [0.4688, 0.7021] |
| MMLongBench-Doc / test | Mixed reranker (none) | 48 | 0.4580 [0.3125, 0.6042] | 0.7290 [0.6042, 0.8542] | 0.5730 [0.4564, 0.6899] |
| MMLongBench-Doc / test | QASPER-only reranker (gen) | 48 | 0.4790 [0.3333, 0.6250] | 0.7500 [0.6250, 0.8542] | 0.6010 [0.4861, 0.7222] |
| MMLongBench-Doc / test | Mixed reranker (gen) | 48 | 0.4790 [0.3333, 0.6250] | 0.7290 [0.6042, 0.8542] | 0.5850 [0.4653, 0.7083] |
| QASPER-fixed / test | BM25 | 20 | 0.2500 [0.1000, 0.4500] | 0.5000 [0.3000, 0.7000] | 0.3850 [0.2265, 0.5652] |
| QASPER-fixed / test | Dense MiniLM | 20 | 0.1500 [0.0000, 0.3000] | 0.6000 [0.4000, 0.8000] | 0.3500 [0.2270, 0.4957] |
| QASPER-fixed / test | Dense BGE-M3 (2024) | 20 | 0.2000 [0.0500, 0.4000] | 0.6500 [0.4500, 0.8500] | 0.3950 [0.2659, 0.5530] |
| QASPER-fixed / test | RRF (BM25+TF-IDF) | 20 | 0.2500 [0.0500, 0.4500] | 0.5000 [0.3000, 0.7000] | 0.3800 [0.2170, 0.5626] |
| QASPER-fixed / test | Zero-shot Cross-Encoder (none) | 20 | 0.3500 [0.1500, 0.5500] | 0.7000 [0.5000, 0.9000] | 0.5020 [0.3350, 0.6917] |
| QASPER-fixed / test | QASPER-only reranker (none) | 20 | 0.4000 [0.2000, 0.6500] | 0.7500 [0.5500, 0.9000] | 0.5460 [0.3667, 0.7167] |
| QASPER-fixed / test | Mixed reranker (none) | 20 | 0.4000 [0.2000, 0.6000] | 0.7000 [0.5000, 0.9000] | 0.5460 [0.3667, 0.7208] |
| QASPER-fixed / test | QASPER-only reranker (gen) | 20 | 0.5000 [0.3000, 0.7000] | 0.7500 [0.5500, 0.9500] | 0.5850 [0.3967, 0.7833] |
| QASPER-fixed / test | Mixed reranker (gen) | 20 | 0.5000 [0.3000, 0.7000] | 0.7000 [0.5000, 0.9000] | 0.5990 [0.4071, 0.8000] |
| QASPER-expanded / test | BM25 | 1241 | 0.2063 [0.1837, 0.2280] | 0.5455 [0.5181, 0.5729] | 0.3650 [0.3466, 0.3845] |
| QASPER-expanded / test | TF-IDF proxy | 1241 | 0.2095 [0.1869, 0.2337] | 0.5439 [0.5157, 0.5745] | 0.3661 [0.3467, 0.3856] |
| QASPER-expanded / test | RRF (BM25+TF-IDF) | 1241 | 0.2143 [0.1918, 0.2369] | 0.5576 [0.5302, 0.5850] | 0.3704 [0.3512, 0.3889] |
| QASPER-expanded / test | Zero-shot Cross-Encoder | 1241 | 0.3312 [0.3070, 0.3578] | 0.6930 [0.6672, 0.7188] | 0.4872 [0.4660, 0.5086] |
| QASPER-expanded / test | BGE-Reranker-v2-m3 | 1241 | 0.3658 [0.3384, 0.3940] | 0.7228 [0.6978, 0.7470] | 0.5168 [0.4944, 0.5381] |
| QASPER-expanded / test | Qwen3-Reranker-8B | 1241 | 0.4198 [0.3924, 0.4480] | 0.7760 [0.7518, 0.7994] | 0.5648 [0.5434, 0.5864] |
| QASPER-expanded / test | Mixed reranker | 1241 | 0.4561 [0.4295, 0.4843] | 0.7446 [0.7204, 0.7695] | 0.5816 [0.5591, 0.6050] |

## 口径说明

- MMLongBench-Doc 是页级证据；当前 test 有效文本题 n=48；最终主表采用 strict1 gold，dual 只作敏感性分析。
- QASPER-fixed 是 20 题冻结切片；QASPER-expanded 是官方 test 中 1,241 道可映射题，不能与 fixed 合并。
- 证据定位表明确标注答案槽；QASPER-expanded 的混合模型使用 `finetuned_none`，因为该扩展评测不生成答案。
- CI 是逐题 paired bootstrap 的绝对指标区间，不是跨数据集合并后的区间。
- Qwen3-Reranker-8B 是冻结后加入的补充零样本基线：沿用 RRF Top-20、none 答案槽与 strict1 gold，不参与训练或模型选择；其 API 成对重排评测脚本为 `project/scripts/s47_rerank_qwen3.py`。
