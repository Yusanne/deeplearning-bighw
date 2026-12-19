# Evidence Court：4 个可复核案例

本案例包由 `project/scripts/s32_build_evidence_case_pack.py` 从冻结结果自动生成。案例用于定性解释，不替代主指标，也不增加人工标注任务。MMLongBench 的页号、QASPER 的段落号均使用程序内部 0-based evidence 单位。

## 案例总览

| ID | 数据集 | 现象 | RRF Hit@1/5 | 模型 Hit@1/5 |
| --- | --- | --- | ---: | ---: |
| EC-01 | MMLongBench-Doc test | 长文档中的候选召回失败 | 0/0 | 0/0 |
| EC-02 | MMLongBench-Doc test | 学习型重排序损失 RRF 命中 | 0/1 | 0/0 |
| EC-03 | QASPER expanded test | QASPER 留出测试中的证据排序个案 | 0/0 | 1/1 |
| EC-04 | QASPER expanded test | QASPER 留出测试中的重排序退化反例 | 0/1 | 0/0 |

## EC-01：长文档中的候选召回失败

- 数据集：MMLongBench-Doc test
- 问题：what is the FY2019 fixed asset turnover ratio for Activision Blizzard?
- 参考答案：`24.26`
- 金标证据：`[68, 69]`
- RRF Top-5：`[79, 78, 77, 173, 58]`；Hit@1/Hit@5=`0/0`
- 混合训练模型 Top-5：`[174, 108, 173, 115, 172]`；Hit@1/Hit@5=`0/0`
- 文档页数：`198`
- 解释：金标页未进入 RRF 前 20 候选，混合模型 Top-5 也未命中；该例支持候选召回失败的解释，不能用于证明滑窗修复截断。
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

## EC-03：QASPER 留出测试中的证据排序个案

- 数据集：QASPER expanded test
- 问题：how was quality of sentence transition measured?
- 参考答案：`Manually, using the criterion score between 0 and 3.`
- 金标证据：`[42]`
- RRF Top-5：`[33, 44, 37, 35, 40]`；Hit@1/Hit@5=`0/0`
- 混合训练模型 Top-5：`[42, 38, 40, 17, 34]`；Hit@1/Hit@5=`1/1`
- 解释：QASPER 训练与此 test 属于同一数据集的留出评测。该单例说明混合模型能将一个证据段排到第一位，不代表总体优势。
- 原始文件：`project/data_splits/eval_qasper_test1241.json`, `project/results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json`

## EC-04：QASPER 留出测试中的重排序退化反例

- 数据集：QASPER expanded test
- 问题：What baseline do they compare against?
- 参考答案：`Attentive and Impatient Readers Chen et al. 2016 MenNN Dynamic Entity Representation LSTM`
- 金标证据：`[14, 23, 24, 29, 31, 34]`
- RRF Top-5：`[3, 5, 45, 23, 10]`；Hit@1/Hit@5=`0/1`
- 混合训练模型 Top-5：`[55, 25, 52, 15, 13]`；Hit@1/Hit@5=`0/0`
- 解释：这是 QASPER 留出测试中的排序反例：六个标注段落中，RRF Top-5 命中一个（第 4 位），混合模型 Top-5 未命中；该结果不能单独证明生成器未利用已检出的证据。
- 原始文件：`project/data_splits/eval_qasper_test1241.json`, `project/results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json`

## 统一结论

这 4 个案例展示候选召回失败、学习型重排序退化，以及 QASPER 留出测试中的证据排序正反例。案例用于解释逐题现象，不承担总体效果或因果结论。

A3 反事实 pilot 未列为案例：输入有效性复核发现部分替换未改变上下文，另有案例在未修改页面保留原答案，因此不用于支持证据依赖结论。
