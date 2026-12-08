# Evidence Court：5 个可展示案例

这些案例从已冻结的自动结果中挑选，只用于解释模型行为，不替代主指标，也不增加人工标注任务。页号/段落号均沿用程序内部的 0-based evidence 单位。

## 案例 1：长文档中的截断失败

- 数据集：MMLongBench-Doc test
- 文档：`ACTIVISIONBLIZZARD_2019_10K.pdf`，198 页
- 问题：What is the FY2019 fixed asset turnover ratio for Activision Blizzard?
- 答案：`24.26`
- 金标证据页：`[69, 68, 70, 71]`
- RRF Top-5：`[79, 78, 77, 173, 58]`
- 混合重排序 Top-5：`[174, 108, 173, 115, 172]`
- 结果：两者均未进入 Top-5；模型生成答案为 `insufficient information`。
- 解释：这是“证据没有被候选召回/页面表示被截断”的检索瓶颈，不宜解释成重排序器单独不会判断。它直接支持长页滑窗作为附加实验。

## 案例 2：学习型重排序反而损失 RRF 命中

- 数据集：MMLongBench-Doc test
- 文档：`698bba535087fa9a7f9009e172a7f763.pdf`，20 页
- 问题：How many pages does websites address appeared? List all the pages in list format, for example `["p1","p2"]`
- 答案：`['p4', 'p7', 'p9']`
- 金标证据页：`[11, 12, 13, 14, 15, 16, 17, 18]`
- RRF Top-5：`[15, 14, 13, 8, 19]`
- 混合重排序 Top-5：`[0, 7, 6, 2, 4]`
- 结果：RRF Hit@1/Hit@5 为 `1/1`，混合模型为 `0/0`。
- 解释：这是主表中“MM 上混合模型输给 RRF”的代表性反例，说明监督信号可能把候选中的表格/列表页重新排低，也说明混合模型并非全面胜出。

## 案例 3：QASPER 外部验证中恢复证据

- 数据集：QASPER expanded test
- 文档：`qasper_1601.03313`
- 问题：How was quality of sentence transition measured?
- 答案：Manually, using the criterion score between 0 and 3.
- 金标段落：`[42]`
- RRF Top-5：`[33, 44, 37, 35, 40]`
- 混合重排序 Top-5：`[42, 38, 40, 17, 34]`
- 结果：RRF Hit@1/Hit@5 为 `0/0`，混合模型为 `1/1`。
- 解释：这是扩展 QASPER 中监督重排序获得外部收益的直观例子；它与 1,241 题整体增益和 bootstrap CI 的方向一致。

## 案例 4：多段证据分散导致整体失败

- 数据集：QASPER expanded test
- 文档：`qasper_1603.01547`
- 问题：What baseline do they compare against?
- 答案：Attentive and Impatient Readers Chen et al. 2016 MenNN Dynamic Entity Representation LSTM
- 金标段落：`[14, 23, 24, 29, 31, 34]`
- RRF Top-5：`[3, 5, 45, 23, 10]`
- 混合重排序 Top-5：`[55, 25, 52, 15, 13]`
- 结果：RRF Hit@1/Hit@5 为 `0/1`，混合模型为 `0/0`。
- 解释：金标证据分布在多个段落，单一局部相似度很难覆盖完整回答所需的证据集合。这是 QASPER 多证据子组仍需改进的案例，不应只用一个 Top-1 数字概括。

## 案例 5：替换证据下答案保持不变，门控转为拒答

- 来源：前期 20 题 pilot 的 A3 诊断，`cfw1_003`
- 问题：What is INF SERCRL LLP FAX No on page fourteen?
- 原始答案：`514-312-0292`
- 替换页：第 13 页；替换字符串：`infavocats`
- qwen-plus 原始证据答案：`514-312-0292`
- 替换证据答案：`514-312-0292`
- A3 结果：该替换被程序判为有效代理，且答案在替换前后保持不变，因此 gate action=`refuse`。
- 解释：该案例展示的是“证据依赖风险诊断”的策略行为，不是人工确认后的事实忠实性证明。A3 的 8/19 个持久有效替换进入拒答门控，必须以 pilot 诊断口径报告。

## 汇报时的统一结论

这 5 个案例分别覆盖：候选召回/长文档截断、模型退化、跨数据集恢复、多证据失败和证据依赖诊断。它们支持“监督证据重排序有总体收益，但收益依赖数据集、证据单位和文档长度”的结论，不支持“混合模型全面最好”或“已经证明了冗余感知忠实性”。
