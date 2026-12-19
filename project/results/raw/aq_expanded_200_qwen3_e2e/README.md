# Qwen3 端到端补充结果

本目录包含冻结主实验后追加的 Qwen3-Reranker-8B 端到端稳健性检查。

## 采用的结果

`matched_controls/` 是报告表 5–6 和正文结论采用的 canonical 结果：Qwen3、BM25 和 Mixed 使用相同的 200 道题与同一答案生成推理栈；其中 BM25/Mixed 为同环境控制重跑。

## 历史结果

目录下的 `merged/` 保留了较早的非匹配合并结果，用于实验溯源。该目录中的旧 BM25/Mixed 输出与 `matched_controls/` 的控制重跑使用的缓存和运行记录不同，不作为报告表 5–6 的依据，也不应与 canonical 结果混合计算。

完整运行环境、模型 revision、逐题输出和配对区间见 `run_meta.json`、`matched_controls/` 及其下级目录。
