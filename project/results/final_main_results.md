# 自动生成的最终主表

点估计与 95% bootstrap CI 均由 `project/scripts/s25_build_final_results.py` 从原始 JSON 自动生成；不要手工修改数字。
零样本 Cross-Encoder 已使用本机缓存模型按当前冻结口径重跑；MMLongBench 缺失页题目自动跳过，最终 test n=48。

| 数据集 / split | 方法 | n | Hit@1 [95% CI] | Hit@5 [95% CI] | MRR [95% CI] |
| --- | --- | ---: | --- | --- | --- |
| MMLongBench-Doc / test | BM25 | 48 | 0.5000 [0.3542, 0.6458] | 0.7500 [0.6250, 0.8750] | 0.6050 [0.4825, 0.7228] |
| MMLongBench-Doc / test | Dense MiniLM | 48 | 0.5420 [0.3958, 0.6667] | 0.8330 [0.7292, 0.9375] | 0.6610 [0.5554, 0.7642] |
| MMLongBench-Doc / test | RRF (BM25+TF-IDF) | 48 | 0.5420 [0.3958, 0.6875] | 0.7500 [0.6250, 0.8750] | 0.6330 [0.5113, 0.7530] |
| MMLongBench-Doc / test | Zero-shot Cross-Encoder | 48 | 0.6460 [0.5000, 0.7708] | 0.7500 [0.6250, 0.8542] | 0.6980 [0.5735, 0.8121] |
| MMLongBench-Doc / test | QASPER-only reranker | 48 | 0.5620 [0.4375, 0.7083] | 0.7290 [0.6042, 0.8542] | 0.6490 [0.5307, 0.7694] |
| MMLongBench-Doc / test | Mixed reranker | 48 | 0.5830 [0.4375, 0.7083] | 0.7500 [0.6250, 0.8542] | 0.6550 [0.5354, 0.7750] |
| QASPER-fixed / test | BM25 | 20 | 0.2500 [0.1000, 0.4500] | 0.5000 [0.3000, 0.7000] | 0.3850 [0.2265, 0.5652] |
| QASPER-fixed / test | Dense MiniLM | 20 | 0.1500 [0.0000, 0.3000] | 0.6000 [0.4000, 0.8000] | 0.3500 [0.2270, 0.4957] |
| QASPER-fixed / test | RRF (BM25+TF-IDF) | 20 | 0.2500 [0.0500, 0.4500] | 0.5000 [0.3000, 0.7000] | 0.3800 [0.2170, 0.5626] |
| QASPER-fixed / test | Zero-shot Cross-Encoder | 20 | 0.3500 [0.1500, 0.5500] | 0.7000 [0.5000, 0.9000] | 0.5020 [0.3350, 0.6917] |
| QASPER-fixed / test | QASPER-only reranker | 20 | 0.5000 [0.3000, 0.7000] | 0.7500 [0.5500, 0.9500] | 0.5850 [0.3967, 0.7833] |
| QASPER-fixed / test | Mixed reranker | 20 | 0.5000 [0.3000, 0.7000] | 0.7000 [0.5000, 0.9000] | 0.5990 [0.4071, 0.8000] |
| QASPER-expanded / test | BM25 | 1241 | 0.2063 [0.1837, 0.2280] | 0.5455 [0.5181, 0.5729] | 0.3650 [0.3466, 0.3845] |
| QASPER-expanded / test | TF-IDF proxy | 1241 | 0.2095 [0.1869, 0.2337] | 0.5439 [0.5157, 0.5745] | 0.3661 [0.3467, 0.3856] |
| QASPER-expanded / test | RRF (BM25+TF-IDF) | 1241 | 0.2143 [0.1918, 0.2369] | 0.5576 [0.5302, 0.5850] | 0.3704 [0.3512, 0.3889] |
| QASPER-expanded / test | Zero-shot Cross-Encoder | 1241 | 0.3312 [0.3070, 0.3578] | 0.6930 [0.6672, 0.7188] | 0.4872 [0.4660, 0.5086] |
| QASPER-expanded / test | Mixed reranker | 1241 | 0.4561 [0.4295, 0.4843] | 0.7446 [0.7204, 0.7695] | 0.5816 [0.5591, 0.6050] |

## 口径说明

- MMLongBench-Doc 是页级证据；当前 test 有效文本题 n=48。
- QASPER-fixed 是 20 题冻结切片；QASPER-expanded 是官方 test 中 1,241 道可映射题，不能与 fixed 合并。
- QASPER-expanded 的混合模型使用 `finetuned_none`，因为该扩展评测不生成答案；fixed 主表使用 `finetuned_gen`。
- CI 是逐题 paired bootstrap 的绝对指标区间，不是跨数据集合并后的区间。
