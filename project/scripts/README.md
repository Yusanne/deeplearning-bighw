# 实验脚本索引

从 `project/` 运行。安装、输入与命令见[复现指南](../README.md)，设备约束见[昇腾指南](../MODELARTS_STEPS.md)。脚本中 `workshop_*.py` 对应课程提交之后的复核。

| 阶段 | 入口 | 检查或输出 |
|---|---|---|
| 验证 | `zhang_build_artifact_manifest.py --check`、`workshop_verify.py` | 检查文件内容并在临时目录复算 |
| 原始数据 | `workshop_data.py`、`workshop_evidence.py`、`workshop_ocr.py` | 原文与划分哈希、旧标签审计、严格页标注、参考证据覆盖、扫描页 |
| 训练 | `workshop_ascend.sh train`、`workshop_train.py`、`s16_train_formal.py` | 逐种子限线程串行训练，校验续训来源 |
| 编码与排序 | `reranker_core.py`、`workshop_rank.py`、`workshop_retrieval.py` | 问题模板、句段编号、候选、权重和全排名 |
| 检索分析 | `workshop_tables.py`、`workshop_stats.py`、`workshop_slots.py` | 按文档配对分析，单列训练变异与训练答案干预 |
| 候选与粒度 | `s46_embed_qwen3.py`、`workshop_controls.py`、`workshop_portability.py` | 嵌入检索、连续段落分组、候选跨环境复核 |
| 生成输入 | `workshop_reader_inputs.py`、`workshop_intervention.py`、`workshop_trained_reader.py` | 按论文排除旧样本，交叉改变选段与顺序，构造同位置替换，跟踪新模型的最终答案 |
| 长度控制与得分变化 | `workshop_budget.py`、`workshop_changes.py` | 匹配段落字符数，按展示位置重新编号，检查得分上升、下降、解析失败和作答状态变化 |
| 阅读器 | `workshop_fetch_reader.py`、`workshop_generate.py` | 固定模型修订，校验请求内容，保留原始输出与失败 |
| 重启后的输出一致性 | `workshop_restart.py` | 逐条对照前次保留的输出和完整重跑结果。单列解析失败，不把中断记录计入主分析 |
| 评分 | `workshop_answers.py`、`workshop_replication.py`、`workshop_sensitivity.py`、`workshop_metrics.py` | 官方多参考答案 F1、逐题判平与反向、跨阅读器配对、多重比较与重复输入 |
| 展示 | `workshop_dashboard.py` | 从汇总数据重新生成独立 HTML 结果页 |
| 人工复核 | `workshop_human.py` | 分层抽样、独立盲表、冲突裁决和按抽样概率加权的汇总 |

## 历史入口

- S7、S17、S18、S22、S26、S29、S41 与早期试训脚本默认选择昇腾。若指定设备不可用会退出。历史 CPU 耗时对照 S42 单独保留。运行库上限及 CPU 模式的线程与负载预检见 `runtime_limits.py`。历史命令若需要原设备，请在合适的计算节点显式指定 `--device`。
- `s1` 到 `s5`、`s11`、`s12`、`s14`、`s21` 是当前数据构造器的子程序。`s5` 直接使用严格页码，无法由当前代码生成历史 660 行标签流。
- `s7`、`s17`、`s22` 可用来检查个别旧模型。批量比较使用 `workshop_retrieval.py`。`s25` 输出课程主表。`s29` 和 `s47` 对应 BGE 与 Qwen3 的成对重排缓存。
- `s35` 至 `s45` 保留历史生成、分层评分和证据诊断。`s39` 只接受显式服务与模型。`s48` 与 `s51_replacement_validity_gate.py` 的字面审计共享 `answer_visibility.py`。
- `s34` 列表重排和 LongDocURL 仍是早期探索。`zhang_*.py` 的审计记录位于 [results/review](../results/review)。[历史索引](../archive/course_20261218/scripts/README.md)中保留旧命令的背景。
