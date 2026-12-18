# deeplearning-bighw

深度学习课程大作业：公开证据监督驱动的长文档问答证据重排序——跨证据单位评测与答案传递分析。

## 项目内容

- MMLongBench-Doc：页级长文档主实验；
- QASPER：段落级训练与同数据集留出测试；
- Cross-Encoder Evidence Reranker：可训练的深度学习模块；
- Evidence intervention pilot：自动删除/替换/无关证据诊断，人工只做可选案例抽查；
- Evidence Court：离线答辩展示。

## 仓库内容

仓库保留代码、配置、实验协议、阅读笔记、分工文件、小型统计结果和可复现说明。原始 PDF、QASPER 原始包、逐页文本、模型权重和大规模 JSONL 训练流不上传，由 `project/README.md` 中的脚本重新生成。

主要入口：

- [报告草稿.md](报告草稿.md)：当前研究问题、方法、实验结果、局限与参考文献；
- [历史选题策划](_archive/选题策划和可行性分析.md)：早期策划版本，仅供查看项目演进；
- [项目说明（非技术版）.md](项目说明（非技术版）.md)：面向完全不了解技术的读者，解释项目为什么做、具体做什么、实验结果和相关工作；
- [project/README.md](project/README.md)：数据获取、环境配置与实验运行顺序；
- [脚本索引](project/scripts/README.md)：主线、辅助与历史脚本说明；
- `project/configs/`：冻结协议和训练配置；
- `project/scripts/`：数据处理、评测和训练脚本；
- `project/results/final_main_results.md`：两数据集证据定位主表及逐方法置信区间。
- `project/results/tables/answer_quality_expanded/`：200 题端到端答案质量结果。

## 当前状态

截至 2026-12-18，证据定位与端到端扩展主线均已完成：QASPER-only 与混合微调（ModelArts GPU）、Dense/RRF/BM25/零样本基线、BGE-Reranker-v2-m3 与 Qwen3-Reranker-8B 补充对照、QASPER 官方 test 1,241 题留出测试、A2/A3/A6 消融、滑窗对照、不可回答题三层风险分析、误差案例和 QASPER 200 题端到端扩展评测均已落盘。扩展集由本地 Qwen2.5-7B-Instruct 在昇腾 910B3 上统一生成，1,000 条请求中 998 条有效，并完成逐题检索—答案配对分析。最终证据定位主表见 `project/results/final_main_results.md`，答案质量表见 `project/results/tables/answer_quality_expanded/`。当前核心结论：QASPER 留出测试中监督模型的 Hit@1 高于零样本 Cross-Encoder、BGE 与 Qwen3 成对重排器；Qwen3 的 Hit@5 最高。页级 MMLongBench 上微调未可靠超越零样本 Cross-Encoder；检索命中提升未稳定传递到最终答案。Qwen3-Embedding API 曾返回 HTTP 502，未形成实验结果，不计入基线。

## 协作约定

1. 每次提交只包含一个清晰模块；
2. 训练配置、随机种子和结果文件与代码一起提交；
3. 不提交 API key、原始数据、模型权重和个人填写副本；
4. 大文件通过脚本下载或在本地/云端生成，不直接进入 Git 历史。
