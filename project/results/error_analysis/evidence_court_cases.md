# Evidence Court：4 个研究案例与 1 个失效干预示例

本案例包由 `project/scripts/s32_build_evidence_case_pack.py` 从冻结结果自动生成。案例用于定性解释，不替代主指标，也不增加人工标注任务。MMLongBench 的页号、QASPER 的段落号均使用程序内部 0-based evidence 单位。

## 案例总览

| ID | 数据集 | 现象 | RRF Hit@1/5 | 模型 Hit@1/5 |
| --- | --- | --- | ---: | ---: |
| EC-01 | MMLongBench-Doc test | 长文档中的候选召回/截断瓶颈 | 0/0 | 0/0 |
| EC-02 | MMLongBench-Doc test | 学习型重排序损失 RRF 命中 | 0/1 | 0/0 |
| EC-03 | QASPER expanded test | QASPER 留出测试中恢复证据 | 0/0 | 1/1 |
| EC-04 | QASPER expanded test | 多段证据分散导致整体失败 | 0/1 | 0/0 |
| EC-05 | A3 historical invalid-intervention example | 失效干预示例：未修改页仍保留原答案 | — | — |

## EC-01：长文档中的候选召回/截断瓶颈

- 数据集：MMLongBench-Doc test
- 问题：what is the FY2019 fixed asset turnover ratio for Activision Blizzard?
- 参考答案：`24.26`
- 金标证据：`[68, 69]`
- RRF Top-5：`[79, 78, 77, 173, 58]`；Hit@1/Hit@5=`0/0`
- 混合训练模型 Top-5：`[174, 108, 173, 115, 172]`；Hit@1/Hit@5=`0/0`
- 文档页数：`198`
- 解释：长文档导致答案证据既未稳定进入候选，滑窗是合理的附加修复方向。
- 原始文件：`project/data_splits/eval_main80.json`, `project/results/raw/formal_mixed_mm_eval/reranker_eval.json`

## EC-02：学习型重排序损失 RRF 命中

- 数据集：MMLongBench-Doc test
- 问题：How many pages does websites address appeared? List all the pages in list format, for example ["p1","p2"]
- 参考答案：`['p4', 'p7', 'p9']`
- 金标证据：`[11, 14, 16]`
- RRF Top-5：`[15, 14, 13, 8, 19]`；Hit@1/Hit@5=`0/1`
- 混合训练模型 Top-5：`[0, 7, 6, 2, 4]`；Hit@1/Hit@5=`0/0`
- 文档页数：`20`
- 解释：这是真实的反例：在主数据集上，混合训练模型并非所有问题都优于 RRF。
- 原始文件：`project/data_splits/eval_main80.json`, `project/results/raw/formal_mixed_mm_eval/reranker_eval.json`

## EC-03：QASPER 留出测试中恢复证据

- 数据集：QASPER expanded test
- 问题：how was quality of sentence transition measured?
- 参考答案：`Manually, using the criterion score between 0 and 3.`
- 金标证据：`[42]`
- RRF Top-5：`[33, 44, 37, 35, 40]`；Hit@1/Hit@5=`0/0`
- 混合训练模型 Top-5：`[42, 38, 40, 17, 34]`；Hit@1/Hit@5=`1/1`
- 解释：该模型是混合训练 checkpoint 的 `finetuned_none` 运行口径；案例用于展示 QASPER 同数据集留出测试行为，不把单例扩大成全面优势。
- 原始文件：`project/data_splits/eval_qasper_test1241.json`, `project/results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json`

## EC-04：多段证据分散导致整体失败

- 数据集：QASPER expanded test
- 问题：What baseline do they compare against?
- 参考答案：`Attentive and Impatient Readers Chen et al. 2016 MenNN Dynamic Entity Representation LSTM`
- 金标证据：`[14, 23, 24, 29, 31, 34]`
- RRF Top-5：`[3, 5, 45, 23, 10]`；Hit@1/Hit@5=`0/1`
- 混合训练模型 Top-5：`[55, 25, 52, 15, 13]`；Hit@1/Hit@5=`0/0`
- 解释：该模型是混合训练 checkpoint 的 `finetuned_none` 运行口径；案例用于展示 QASPER 同数据集留出测试行为，不把单例扩大成全面优势。
- 原始文件：`project/data_splits/eval_qasper_test1241.json`, `project/results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json`

## EC-05：失效干预示例：未修改页仍保留原答案

- 数据集：A3 historical invalid-intervention example
- 问题：What is INF SERCRL LLP FAX No on page fourteen?
- 参考答案：`514-312-0292`
- 原始答案：`514-312-0292`；替换证据答案：`514-312-0292`
- 替换页/替换字符串：`13` / `infavocats`
- 历史元数据代理（不是有效性证明）：`True`；历史门控动作：`refuse`
- 实际修改页：`[13]`；未修改但仍含原答案的页：`[14]`
- 干预状态：`redundant_support`；不可用于证据依赖或门控有效性判断
- 解释：第 13 页虽被替换，但未修改的第 14 页仍含原传真号，因此无法判断模型是否依赖被改证据。历史门控动作只记录规则行为；本案例不支持事实忠实性、引用依赖或门控有效性结论。
- 原始文件：`project/data_splits/audit_pool.json`, `project/results/raw/review_task_pan.csv`, `project/archive/week1_pilot/results/worlds/cfw1_003.json`, `project/results/raw/ablation_a2_a3_a6/ablation_results.json`

## 统一结论

EC-01 至 EC-04 用于讨论候选召回、学习型重排序退化、QASPER 留出集恢复和多证据失败。它们支持“监督证据重排序存在总体收益，但收益依赖数据集、证据单位和文档长度”的结论；不支持“混合模型全面最好”。

EC-05 是失效干预示例：原答案仍存在于未修改页，无法判断模型是否使用被改证据。旧门控动作不代表门控有效，也不构成事实忠实性或引用依赖证明。
