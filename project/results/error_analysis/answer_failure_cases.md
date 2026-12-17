# 检索命中但答案仍错误：逐题案例

以下案例来自 QASPER 200 题扩展评测，使用混合微调配置的 Top-5 上下文和同一份 Qwen2.5-7B-Instruct 输出。案例按冻结的宽松答案匹配规则判为错误；它们用于解释总体统计中的传递断点，不构成因果证据。

## 案例 1：完整金标段落已检出，答案仍漏掉明确事实

- **题目：** What are the characteristics of the dataset of Twitter users?
- **金标答案：** 413 名用户（4%）标为 bot，7,849 名（75.35%）标为 non-bot，20.69% 标为 unavailable。
- **检索：** Top-5 为 `[3, 0, 14, 6, 5]`，金标段落 3 位于首位；这是单证据题。
- **模型答案：** 介绍了语料来源、超过 4 亿条推文和 10,417 名抽样用户，没有回答三类标签及其比例。
- **可观察到的错误：** 金标段落 3 同时包含问题所问的三类标签及比例，生成答案却选择了同段落中较早出现的背景数字。这个例子显示，证据命中不保证生成器抽取了与问题对应的事实。
- **qid：** `aqx::mixed::qasper::qasper_1909.13184::0abc2499195185c94837e0340d00cd3b83ee795e`

## 案例 2：Top-5 命中部分证据，但多证据答案不完整

- **题目：** What were the most salient features extracted by the models?
- **金标答案要点：** unigrams、bigrams、word2vec、人工构建词典、情感嵌入。
- **检索：** 金标段落为 `[15, 16, 17]`；Top-5 为 `[15, 17, 20, 27, 4]`，命中段落 15 和 17，但漏掉段落 16。
- **模型答案：** “word unigrams and bigrams, manually constructed lexica, and pre-trained sentiment embeddings”，遗漏 word2vec。
- **可观察到的错误：** 输出覆盖了已检出的部分要点，却没有完整列出答案所需的特征。与多证据覆盖不足的解释一致，但单个案例不能确认遗漏完全由检索造成。
- **qid：** `aqx::mixed::qasper::qasper_1905.00472::35cdaa0fff007add4d795850b139df80af7d1ffc`
