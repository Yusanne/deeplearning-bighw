# AI 使用记录与实验核验

## 成员分工

两位成员共同讨论研究问题、实验方案与结果解释，准备报告和答辩。课程阶段的主要工作可由以下材料核查。

| 成员 | 负责工作 | 可核查材料 |
|---|---|---|
| 潘雨萱 | 样本构建与检索基线、重排训练与评测、云端推理、消融、制图及初稿 | [训练脚本](project/scripts/s16_train_formal.py)、[评测脚本](project/scripts/s17_eval_reranker.py)、[训练日志](project/results/raw/formal_mixed/train_log.json) |
| 张轩晨 | 文献与标注复核、主表和区间复算、文档隔离核查、误差分析及答辩材料 | [主表复算](project/scripts/zhang_audit_main_results.py)、[样本划分核查](project/results/review/expanded_qasper_audit.md)、[误差分析](project/results/error_analysis/error_analysis.md) |

## 辅助范围

课程阶段使用 Kimi Code 和 ZCode 辅助编程、文献核查与结果复核。扩展阶段使用 Codex 辅助对照设计、脚本开发、云端训练与推理、统计复算、报告撰写和汇报排版。图 1 使用 OpenAI 图像生成工具绘制，按实验协议核查样本数和分组，详见[制作记录](figures/report_framework_prompt.md)。图 2 和图 3 由[脚本](figures/make_report_figures.py)读取实验记录绘制。

## 三项关键判断

| 工具及用途 | 核验依据 | 未采纳的做法及原因 |
|---|---|---|
| Kimi Code、Codex 协助检查证据替换 | [对比实际输入](project/results/raw/ablation_a2_a3_a6/s51_replacement_gate.md)。19 题中有 7 题的输入改变，仅 3 题通过原答案字符串移除检查 | 放弃用自动替换标签估计忠实率。移除一个字符串后，其他文字仍可能支持相同答案。 |
| ZCode 协助复核 QASPER 评测样本 | [从官方划分重建](project/results/review/expanded_qasper_audit.md)。1,451 题中有 79 题不可回答，131 题证据映射失败 | 未把 1,241 题的结果称作完整测试集表现。主问答实验另按论文隔离，保留 657 题。 |
| Codex 协助核查页码与设计训练对照 | [既有标签](project/results/workshop/data/historical_labels.json)中 13/218 个正例对应标注页，[严格重训标签](project/results/workshop/data/strict_labels.json)中为 39/39。对照[训练日志](project/results/workshop/retrieval/training/)复核样本数和更新次数 | 未把既有系统相对 BM25 的全部收益归给页面标注。两套系统的选段和排序均可能变化，页级监督另用等量训练估计。 |

[事后复核脚本](analysis/metric_sensitivity.py)读取已有逐题得分、标签和训练日志，核对评分敏感性与两轮开发集表现。[双人盲评方案](project/HUMAN_REVIEW.md)中的 120 题尚无独立人工评分。自动评分只能说明与参考答案的匹配程度。

[论文附录 D](报告.pdf)汇总分工与核验结论。[分阶段工作记录](project/archive/ai_usage_history.md)保留早期的工具用途、版本差异和未采纳方案。
