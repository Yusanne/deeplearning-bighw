# QASPER 扩展集独立审计

> **审计范围说明（2026-12-18）：** 本审计核对的是 Qwen3-Reranker-8B 追加前的原始扩展集基线，不包含后续新增的 Qwen3 结果。当前 Qwen3 结果及配对区间见 `results/raw/qwen3_reranker_qasper_test1241/` 和 `results/raw/qwen3_vs_mixed_q1241_ci.json`；当前汇总表由 `scripts/s25_build_final_results.py` 生成。

由 `scripts/zhang_audit_expanded_qasper.py` 完成：从官方 QASPER v0.3 原始文件独立重建筛选过程，再从逐题结果重算指标与置信区间，并与仓库发布的数字比较。脚本只读实验输出。

**总体状态：`pass`**（结构与统计复核：通过；原始文件重建：通过；文档隔离：pass）。

## 1. 数量与映射

- 纳入 1241 题、405 篇论文；唯一 question_id 数 1241；平均每篇 3.06 题（最多 9 题）。
- 声明排除：不可回答 79，evidence 无法映射 131；证据单位：paragraph (not PDF page)，strict_evidence=True。
- 两个结果文件与划分文件逐题对齐：混合模型 1241 行、零样本 1241 行；缺失 0，多余 0；金标逐题一致 1241 题。
- 答案槽：混合模型 `none`，零样本 `none`。

原始文件独立重建：

- 状态：`completed`；官方 test 416 篇、1451 题，重建纳入 1241 题；排除 {'unanswerable': 79, 'no_mapped_evidence': 131}；与划分文件逐题不同的字段 0 处。

## 2. 指标与 bootstrap 文件复核

- 逐题汇总与两个文件各自发布的指标差异：混合模型 0 处，零样本 0 处。
- 同一次检索（BM25 / TF-IDF / RRF）同时写在两个文件里：BM25 0/1241 题不同，TF-IDF proxy 0/1241 题不同，RRF 0/1241 题不同。
- 用项目自己的 `s19_bootstrap_ci.py` / `s30_compare_methods_ci.py` 算法、相同种子回放：

| bootstrap 文件 | 状态 | 不一致的单元格数 |
| --- | --- | ---: |
| `results/raw/formal_mixed_qasper_test1241_eval/bootstrap_ci.json` | ok | 0 |
| `results/raw/zeroshot_current_qasper_test1241/bootstrap_ci.json` | ok | 0 |
| `results/raw/formal_mixed_qasper_test1241_eval/mixed_vs_zeroshot_ci.json` | ok | 0 |

## 3. 混合微调相对零样本 Cross-Encoder

二者都使用无答案槽，是同答案槽的比较。

| 指标 | 差值 | 95% CI（按题重采样） | 95% CI（按论文聚类重采样） |
| --- | ---: | --- | --- |
| hit1 | +0.1249 | [+0.0967, +0.1531] | [+0.0966, +0.1535] |
| hit5 | +0.0516 | [+0.0298, +0.0733] | [+0.0286, +0.0743] |
| mrr | +0.0944 | [+0.0752, +0.1136] | [+0.0757, +0.1140] |

论文聚类敏感性（另外两组比较）：

| 比较 | 指标 | 差值 | 95% CI（按论文聚类） |
| --- | --- | ---: | --- |
| 混合微调 − RRF | hit1 | +0.2417 | +0.2417 [+0.2109, +0.2751] |
| 混合微调 − RRF | hit5 | +0.1869 | +0.1869 [+0.1591, +0.2161] |
| 混合微调 − RRF | mrr | +0.2112 | +0.2112 [+0.1879, +0.2344] |
| 零样本 − RRF | hit1 | +0.1168 | +0.1168 [+0.0891, +0.1472] |
| 零样本 − RRF | hit5 | +0.1354 | +0.1354 [+0.1091, +0.1615] |
| 零样本 − RRF | mrr | +0.1168 | +0.1168 [+0.0965, +0.1379] |

## 4. 文档隔离

- 状态：`pass`。官方 train 共 888 篇。
- train ∩ 官方 test：0 篇；train ∩ 扩展集：0 篇；train ∩ 固定切片：0 篇；固定切片 dev ∩ test：0 篇。

## 5. 说明

- 扩展集只有 BM25、TF-IDF、RRF、零样本和混合模型（均为无答案槽）；没有 Dense 和 QASPER-only 的扩展结果，不能用固定 20 题的数字补齐。
- 同一篇论文的多道题相关，按论文聚类的区间比按题重采样的区间更保守；两者方向一致时结论才稳妥。
- 完整检查项见 `expanded_qasper_audit.json`。
