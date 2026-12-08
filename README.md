# deeplearning-bighw

深度学习课程大作业：公开证据监督驱动的长文档问答证据重排序——跨数据集评测与引用依赖诊断。

## 项目内容

- MMLongBench-Doc：页级长文档主实验；
- QASPER：段落级外部验证和证据监督；
- Cross-Encoder Evidence Reranker：可训练的深度学习模块；
- CiteFaith-20：少量人工删除/替换证据审计；
- Evidence Court：离线答辩展示。

## 仓库内容

仓库保留代码、配置、实验协议、阅读笔记、分工文件、小型统计结果和可复现说明。原始 PDF、QASPER 原始包、逐页文本、模型权重和大规模 JSONL 训练流不上传，由 `project/README.md` 中的脚本重新生成。

主要入口：

- [选题策划和可行性分析.md](选题策划和可行性分析.md)：项目主文档，包含数据集、基线、指标、阅读笔记、分工、周计划和对接方案；
- [project/README.md](project/README.md)：实验脚本与运行顺序；
- `project/configs/`：冻结协议和训练配置；
- `project/scripts/`：数据处理、评测和训练脚本；
- `project/results/raw/review_task_*.xlsx`：独立证据审计任务表。

## 当前状态

实验已全部完成（2026-12-08）：QASPER-only 与混合微调（ModelArts GPU）、Dense/RRF/BM25/零样本基线、QASPER 官方 test 1,241 题扩展评测、A2/A3/A6 消融、滑窗对照、不可回答题三层风险分析与误差案例均已落盘；最终主表见 project/results/final_main_results.md（2026-12-08 起采用官方 evidence 页优先的 gold 口径 v2 重算）。当前结论：QASPER 域内监督增益千题级显著；页级 MMLongBench 上微调未可靠超越零样本 Cross-Encoder。

## 协作约定

1. 每次提交只包含一个清晰模块；
2. 训练配置、随机种子和结果文件与代码一起提交；
3. 不提交 API key、原始数据、模型权重和个人填写副本；
4. 大文件通过脚本下载或在本地/云端生成，不直接进入 Git 历史。
