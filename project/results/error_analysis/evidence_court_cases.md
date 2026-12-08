# Evidence Court：5 个可复核案例

本案例包由 `project/scripts/s32_build_evidence_case_pack.py` 从冻结结果自动生成。案例用于定性解释，不替代主指标，也不增加人工标注任务。MMLongBench 的页号、QASPER 的段落号均使用程序内部 0-based evidence 单位。

## 案例总览

| ID | 数据集 | 现象 | RRF Hit@1/5 | 模型 Hit@1/5 |
| --- | --- | --- | ---: | ---: |
| EC-01 | MMLongBench-Doc test | 长文档中的候选召回/截断瓶颈 | 0/0 | 0/0 |
| EC-02 | MMLongBench-Doc test | 学习型重排序损失 RRF 命中 | 1/1 | 0/0 |
| EC-03 | QASPER expanded test | QASPER 外部验证中恢复证据 | 0/0 | 1/1 |
| EC-04 | QASPER expanded test | 多段证据分散导致整体失败 | 0/1 | 0/0 |
| EC-05 | A3 pilot diagnostic | 替换证据下答案保持不变，门控转为拒答 | — | — |

## EC-01：长文档中的候选召回/截断瓶颈

- 数据集：MMLongBench-Doc test
- 问题：what is the FY2019 fixed asset turnover ratio for Activision Blizzard?
- 参考答案：`24.26`
- 金标证据：`[69, 68, 70, 71]`
- RRF Top-5：`[79, 78, 77, 173, 58]`；Hit@1/Hit@5=`0/0`
- 混合训练模型 Top-5：`[174, 108, 173, 115, 172]`；Hit@1/Hit@5=`0/0`
- 文档页数：`198`
- 解释：长文档导致答案证据既未稳定进入候选，滑窗是合理的附加修复方向。
- 原始文件：`project/data_splits/eval_main80.json`, `project/results/raw/formal_mixed_mm_eval/reranker_eval.json`

## EC-02：学习型重排序损失 RRF 命中

- 数据集：MMLongBench-Doc test
- 问题：How many pages does websites address appeared? List all the pages in list format, for example ["p1","p2"]
- 参考答案：`['p4', 'p7', 'p9']`
- 金标证据：`[12, 11, 13, 15, 14, 16, 17, 18]`
- RRF Top-5：`[15, 14, 13, 8, 19]`；Hit@1/Hit@5=`1/1`
- 混合训练模型 Top-5：`[0, 7, 6, 2, 4]`；Hit@1/Hit@5=`0/0`
- 文档页数：`20`
- 解释：这是真实的反例：在主数据集上，混合训练模型并非所有问题都优于 RRF。
- 原始文件：`project/data_splits/eval_main80.json`, `project/results/raw/formal_mixed_mm_eval/reranker_eval.json`

## EC-03：QASPER 外部验证中恢复证据

- 数据集：QASPER expanded test
- 问题：how was quality of sentence transition measured?
- 参考答案：`Manually, using the criterion score between 0 and 3.`
- 金标证据：`[42]`
- RRF Top-5：`[33, 44, 37, 35, 40]`；Hit@1/Hit@5=`0/0`
- 混合训练模型 Top-5：`[42, 38, 40, 17, 34]`；Hit@1/Hit@5=`1/1`
- 解释：该模型是混合训练 checkpoint 的 `finetuned_none` 运行口径；案例用于展示跨数据集行为，不把单例扩大成全面优势。
- 原始文件：`project/data_splits/eval_qasper_test1241.json`, `project/results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json`

## EC-04：多段证据分散导致整体失败

- 数据集：QASPER expanded test
- 问题：What baseline do they compare against?
- 参考答案：`Attentive and Impatient Readers Chen et al. 2016 MenNN Dynamic Entity Representation LSTM`
- 金标证据：`[14, 23, 24, 29, 31, 34]`
- RRF Top-5：`[3, 5, 45, 23, 10]`；Hit@1/Hit@5=`0/1`
- 混合训练模型 Top-5：`[55, 25, 52, 15, 13]`；Hit@1/Hit@5=`0/0`
- 解释：该模型是混合训练 checkpoint 的 `finetuned_none` 运行口径；案例用于展示跨数据集行为，不把单例扩大成全面优势。
- 原始文件：`project/data_splits/eval_qasper_test1241.json`, `project/results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json`

## EC-05：替换证据下答案保持不变，门控转为拒答

- 数据集：A3 pilot diagnostic
- 问题：What is INF SERCRL LLP FAX No on page fourteen?
- 参考答案：`514-312-0292`
- 原始答案：`514-312-0292`；替换证据答案：`514-312-0292`
- 替换页/替换字符串：`13` / `infavocats`
- 有效替换代理：`True`；门控动作：`refuse`
- 解释：该案例展示证据依赖风险诊断的策略行为，不是人工确认后的事实忠实性证明。
- 原始文件：`project/data_splits/audit_pool.json`, `project/results/raw/review_task_pan.csv`, `project/results/raw/ablation_a2_a3_a6/ablation_results.json`

## 统一结论

这 5 个案例覆盖候选召回/长文档截断、学习型重排序退化、跨数据集恢复、多证据失败和证据依赖诊断。它们支持“监督证据重排序存在总体收益，但收益依赖数据集、证据单位和文档长度”的结论；不支持“混合模型全面最好”或“已经证明了冗余感知忠实性”。

EC-05 只作为 pilot 级策略诊断，不能写成事实忠实性或准确率证明。
