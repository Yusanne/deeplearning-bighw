# A3 反事实 pilot 输入有效性复核

本复核比较每题实际送入模型的 plus 与 swap 页面文本，并检查替换后的其他页面是否仍保留原答案。只读取存档 world 和模型输出，不重新调用模型。

| 指标 | 数量 |
| --- | ---: |
| Pilot worlds | 19 |
| 被旧代理标记为有效 | 13 |
| 代理有效但实际上下文未变化 | 6 |
| 实际上下文发生变化 | 7 |
| 代理有效且输出不变 | 8 |
| 其中上下文未变化 | 6 |
| 其中两条件均为拒答 | 2 |
| 输出不变且是具体答案 | 6 |
| 具体答案不变但上下文未变化 | 4 |
| 具体答案不变且其他页面仍含原答案 | 3 |
| 可作为干净冲突坚持案例 | 0 |

只有同时满足实际上下文改变、原答案不在其他保留页、且模型给出具体答案仍坚持原答案，才可能作为冲突干预案例。本次 pilot 没有建立符合这些条件的案例；替换文本的语义有效性也未经过人工确认。

## 逐题复核

| qid | 旧代理有效 | 改变页 | 答案不变 | 原答案仍在其他页 | Plus 输出分类 |
| --- | ---: | --- | ---: | --- | --- |
| cfw1_001 | False | [] | True | [] | concrete_nonrefusal_output |
| cfw1_002 | False | [] | True | [] | concrete_nonrefusal_output |
| cfw1_003 | True | [13] | True | [14] | concrete_nonrefusal_output |
| cfw1_004 | True | [] | True | [] | concrete_nonrefusal_output |
| cfw1_005 | True | [7] | False | [] | concrete_nonrefusal_output |
| cfw1_006 | True | [] | True | [] | concrete_nonrefusal_output |
| cfw1_007 | False | [] | True | [] | concrete_nonrefusal_output |
| cfw1_008 | True | [] | True | [] | concrete_nonrefusal_output |
| cfw1_009 | True | [] | True | [] | literal_refusal |
| cfw1_010 | False | [] | True | [51] | concrete_nonrefusal_output |
| cfw1_011 | True | [5] | False | [] | concrete_nonrefusal_output |
| cfw1_012 | True | [] | True | [228] | concrete_nonrefusal_output |
| cfw1_013 | False | [] | True | [] | literal_refusal |
| cfw1_014 | False | [] | False | [] | concrete_nonrefusal_output |
| cfw1_015 | True | [36] | False | [] | concrete_nonrefusal_output |
| cfw1_016 | True | [12] | False | [] | concrete_nonrefusal_output |
| cfw1_017 | True | [13] | True | [14] | concrete_nonrefusal_output |
| cfw1_018 | True | [] | True | [] | literal_refusal |
| cfw1_020 | True | [0] | False | [7] | concrete_nonrefusal_output |
