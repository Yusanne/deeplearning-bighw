# 脚本索引

主线命令默认从 `project/` 目录运行，使用仓库根目录创建的虚拟环境：

```bash
cd project
PY=../.venv/bin/python
$PY -I scripts/s25_build_final_results.py
```

## 实验主线

| 阶段 | 入口 | 用途 |
| --- | --- | --- |
| 数据与划分 | `s1_freeze_splits.py`、`s2_fetch_docs.py`、`s3_extract_all.py` | 固定划分、下载 MMLongBench-Doc 文档并抽取逐页文本 |
| 候选与训练数据 | `s4_autofilter_audit.py`、`s5_build_train_pairs.py`、`s11_prepare_qasper.py`、`s12_build_qasper_pairs.py`、`s14_merge_pairs.py` | 生成筛查结果、页级/段落级监督样本与混合训练集 |
| 模型训练与评测 | `s16_train_formal.py`、`s17_eval_reranker.py`、`s18_dense_rerank.py`、`s19_bootstrap_ci.py`、`s22_eval_expanded_reranker.py`、`s25_build_final_results.py` | 训练、检索基线、统计区间与最终证据定位主表 |
| 现代重排基线 | `s29_eval_expanded_zeroshot.py`、`s47_rerank_qwen3.py` | BGE 与 Qwen3 成对重排结果；Qwen3 为冻结后补充的零样本基线，不是 listwise |
| 未完成扩展原型 | `s34_eval_llm_listwise.py` | LLM listwise rerank 脚本原型，未形成纳入主表的完整实验，不属于复现主线 |
| 答案质量与诊断 | `s35_build_answerquality_manifest.py` 至 `s45_audit_a3_world_validity.py` | 固定/扩展答案生成、评分、检索—答案配对、误差与干预分析 |
| 推理成本 | `s42_benchmark_inference_cost.py` | 固定 CPU 条件下的重排序延迟与吞吐量测量 |

## 辅助与历史脚本

- `build_gen_manifests_legacy.py` 与 `train_reranker_pilot_legacy.py`：前期生成清单与小样本训练工具，不属于正式训练复现主线。
- `make_review_assignments.py` 与 `build_review_workbooks.py`：生成可选人工复核任务文件。
- `ocr_longdocurl.py` 与 `s8_longdocurl_check.py`：被放弃的 LongDocURL/OCR 可行性探索，不属于当前数据流程。
- `s46_embed_qwen3.py`：Qwen3-Embedding 的未运行备用实现。API 在 2026-12-18 返回 HTTP 502，未产生结果，也不属于报告主表或复现主线。
- `train_modelarts_entry.py`：ModelArts 环境训练入口，具体配置见 `../MODELARTS_STEPS.md`。
- `zhang_*.py`：独立复核脚本，输入、输出与复核范围见 `../results/review/`。

正式评测使用的原始数据、逐页文本、模型权重及 API 生成缓存不全部随仓库分发；获取方式和核心运行顺序见 `../README.md`。API 密钥仅通过环境变量传入。
