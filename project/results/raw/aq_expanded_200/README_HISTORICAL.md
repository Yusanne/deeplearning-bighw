# 本目录两套端到端结果的关系（historical vs controlled）

- `aqx_answers_qwen7b.jsonl`：**历史缓存运行**（2026-12-15）。生成时的模型 revision 与完整推理栈未留存，
  评分规则为复核收紧后的版本。报告表 3/表 5 引用的即为该运行的复核重算值。
- `../aq_expanded_200_qwen3_e2e/`：**同环境控制运行**（冻结后追加）。固定 checkpoint revision
  `Qwen/Qwen2.5-7B-Instruct@a09a35458c702b33eeacc393d103063234e8bc28`、910B3、bf16 贪心解码；
  含 Qwen3-Reranker Top-5 的 200 条与 BM25/Mixed 的 400 条控制输出。报告表 6–7 引用该运行。

两套运行的绝对数值略有差异（缓存未存 revision 所致），报告正文已注明"历史缓存 vs 同环境重跑"，
不替换、不合并。
