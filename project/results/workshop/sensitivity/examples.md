# 两套评分怎样看待同一题

以下例子来自新增 657 题。先排除抽入双人盲评的全部问题，以及任一侧输出无效的比较。在每种阅读器的各个分歧组内，按官方 F1 差值的绝对值从小到大、再按完整题号排序。取中间一题，偶数时取靠前的一题。仅列有样本的分组。选例规则在查看汇总后制定，用来解释评分，不能代替独立判定。

表内为解析后的模型回答。宽松列与单参考 F1 都针对首个可答标注，拒答计零。官方 F1 考虑全部参考且保留有效拒答。编号从零开始，按输入顺序列出。表格将连续空白压成一个空格，原始输出和所有参考的来源见[复现指南](../../../README.md)。

## Qwen · 宽松判平，F1 偏向原混合模型

组内 149 题。论文 1911.04474，题号 `6e040e80f2da69d50386a90a38ed6d2fa4f77bbd`。

**问题**　Which NER dataset do they use?

**首个可答参考**　CoNLL2003 OntoNotes 5.0 OntoNotes 4.0. Chinese NER dataset MSRA Weibo NER Resume NER

该参考映射到段落 50, 51, 52, 53, 54, 55, 56。本题共 4 条参考标注。

| 选段 | 输入段号 | 回答 | 宽松 | 单参考 F1 | 官方 F1 |
|---|---|---|---:|---:|---:|
| BM25 | 45, 54, 52, 64, 60 | insufficient information | 0 | 0.0000 | 0.0000 |
| 原混合 | 51, 50, 54, 52, 59 | CoNLL2003 and four Chinese NER datasets | 0 | 0.3158 | 0.3158 |

## Qwen · 宽松判平，F1 偏向 BM25

组内 71 题。论文 1901.01590，题号 `d0048ef1cba3f63b5d60c568d5d0ba62ac4d7e75`。

**问题**　How does the paper use language model for context aware search?

**首个可答参考**　the language model is combined with cross-lingual word embedding to obtain context information in the word-by-word translation

该参考映射到段落 14, 15, 16, 17, 18。本题共 3 条参考标注。

| 选段 | 输入段号 | 回答 | 宽松 | 单参考 F1 | 官方 F1 |
|---|---|---|---:|---:|---:|
| BM25 | 14, 12, 20, 32, 19 | The language model (LM) is combined with cross-lingual word embedding to integrate context information into word-by-word translation. | 0 | 0.8387 | 0.8387 |
| 原混合 | 17, 15, 14, 19, 12 | The paper integrates context information into word-by-word translation by combining a language model (LM) with cross-lingual word embedding. | 0 | 0.6452 | 0.6452 |

## Mistral · 宽松判平，F1 偏向原混合模型

组内 188 题。论文 1910.14589，题号 `290ebf0d1c49b67a6d1858366be751d89086a78b`。

**问题**　what automatic evaluation is performed?

**首个可答参考**　BLEU BIBREF28 indirect evaluation on an Aspect-Based Sentiment Analysis (ABSA) task task-related evaluation based on polysemous words

该参考映射到段落 43, 45。本题共 2 条参考标注。

| 选段 | 输入段号 | 回答 | 宽松 | 单参考 F1 | 官方 F1 |
|---|---|---|---:|---:|---:|
| BM25 | 64, 8, 25, 52, 59 | BLEU evaluation | 0 | 0.2222 | 0.5000 |
| 原混合 | 60, 61, 45, 63, 62 | BLEU | 0 | 0.1176 | 0.6667 |

## Mistral · 宽松判平，F1 偏向 BM25

组内 104 题。论文 1904.02306，题号 `3b4077776f4e828f0d1687d0ce8018c9bce4fdc6`。

**问题**　what previous work do they also look at?

**首个可答参考**　N18-1126 UDPipe D15-1272 Morfette

该参考映射到段落 27, 28, 29, 30, 31。本题共 2 条参考标注。

| 选段 | 输入段号 | 回答 | 宽松 | 单参考 F1 | 官方 F1 |
|---|---|---|---:|---:|---:|
| BM25 | 28, 30, 24, 2, 5 | N18-1126 | 0 | 0.4000 | 0.4000 |
| 原混合 | 31, 30, 24, 27, 3 | The previous work they also look at includes D15-1272 and N18-1126. | 0 | 0.2857 | 0.2857 |

## Mistral · 两种规则给出相反方向

组内 5 题。论文 1908.05803，题号 `ab895ed198374f598e13d6d61df88142019d13b8`。

**问题**　What is the strong baseline model used?

**首个可答参考**　an uncased base BERT QA model BIBREF9 trained on SQuAD 1.1 BIBREF0

该参考映射到段落 4。本题共 2 条参考标注。

| 选段 | 输入段号 | 回答 | 宽松 | 单参考 F1 | 官方 F1 |
|---|---|---|---:|---:|---:|
| BM25 | 4, 6, 1, 2, 8 | The strong baseline model used is not explicitly mentioned in the provided document. However, it is mentioned that an uncased base BERT QA model BIBREF9 trained on SQuAD 1.1 BIBREF0 is used as an adversary. | 1 | 0.5238 | 0.5238 |
| 原混合 | 10, 2, 4, 5, 1 | The strong baseline model used is an uncased base BERT QA model trained on SQuAD 1.1. | 0 | 0.7200 | 0.7200 |
