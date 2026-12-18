# 案例核查单（供张轩晨人工核对）

由 `scripts/zhang_build_case_pack.py` 从冻结的 MMLongBench-Doc test（n=48，主表金标口径 strict1）结果自动抽出。本单只整理事实，不下结论；每个案例后面是需要你人工回答的问题。

## 使用说明

1. 逐页文本不在仓库里（`data/pages/` 被 `.gitignore` 排除）。要核对原文，需要向潘雨萱要 `data/pages/` 与 `data/documents/`，或运行 `s2_fetch_docs.py` 和 `s3_extract_all.py` 重新生成。
2. 页号都是程序内部的 0 起始页号；PDF 阅读器里显示的页码需要 +1。主表金标按 strict1 理解数据集页码（官方页号按 1 起始，只保留它的前一页；零样本 Hit@1 0.583）。如果把官方页号按 0 起始理解，只有 0.104；官方页及其前一页都算金标（dual）则是 0.604。数据集到底采用哪种约定，需要读原文确认。
3. 每个问题后面写下“是 / 否 / 看不清 + 一句话理由”。拿不准就写“看不清”，不要强行判断。
4. 这些判断只用于解释个案，不改变任何指标，也不作为调参依据。
5. test 里有 2 份文档几乎没有文本层：`bdf54dxa.pdf`（54 页，只有 1 页可检索）；`edb88a99670417f64a6b719646aed326.pdf`（20 页，只有 2 页可检索）。这些文档上的题任何方法都不可能命中，属于数据覆盖问题，不是检索失败。

## 案例总览

| 组 | 现象 | 题数 |
| --- | --- | ---: |
| A | 金标为空：任何方法都无法命中 | 2 |
| B | Dense 把金标排进前 5，混合微调漏掉 | 4 |
| C | 混合微调把金标排进前 5，Dense 漏掉 | 6 |
| D | RRF 排第一，混合微调丢了第一 | 4 |
| E | RRF 没排第一，混合微调排到了第一 | 9 |
| F | 证据排第一，但生成答案槽回答“信息不足” | 7 |
| G | 零样本与混合微调在 Hit@1 上不一致 | 11 |
| H | 三个重排模型都没把金标排进前 5 | 12 |
| I | 滑窗让 Hit@1 变好或变差（滑窗实验是 dual 口径） | 13 |
| J | Evidence Court 的展示案例（2 个 MMLongBench test 案例里找到 2 个） | 5 |

## 生成答案槽与题目难度（test）

混合微调与 QASPER-only 的“生成答案槽”运行，输入里的答案是生成模型**不看文档**时给出的答案。它有相当一部分是“insufficient information”，也就是对重排没有任何提示作用。两类题的检索难度差别很大：

| 生成答案槽 | 题数 | RRF(BM25+TF-IDF) | Dense | 零样本 Cross-Encoder | QASPER-only 微调 | 混合微调 | 混合微调(none 槽) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 生成答案槽是“信息不足” | 27 | 0.259 | 0.296 | 0.407 | 0.296 | 0.259 | 0.259 |
| 生成答案槽是具体答案 | 21 | 0.524 | 0.381 | 0.810 | 0.714 | 0.762 | 0.714 |

读法：这是相关性，不是因果。生成模型答不出来的题（多为需要查表、算比率的题）同时也是检索最难的题；零样本与微调模型的差距大部分出现在这一类题上：零样本对混合微调（gen 槽）的总差距约 0.104，其中约 0.083 来自这一类。逐题归属见本单 F 组和各案例的“生成答案槽”一行。

## A. 金标为空：任何方法都无法命中（2 题）

### [A1] `52b3137455e7ca4df65021a200aef724.pdf`（112 页）
- 问题：What is the sum of the files size of the 2 files with the smallest file size in the table on page 98?
- 参考答案：9259　｜　证据来源：Table　｜　题型：Int
- 官方证据页（数据集原值）：[]　｜　主表金标页（strict1，0 起始页号）：[]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/0.0
  - Dense：[46, 77, 2, 45, 101] → 0.0/0.0
  - 零样本 Cross-Encoder：[18, 55, 63, 109, 108] → 0.0/0.0
  - QASPER-only 微调：[15, 46, 18, 16, 11] → 0.0/0.0
  - 混合微调：[15, 16, 63, 18, 46] → 0.0/0.0
  - 混合微调(none 槽)：[63, 15, 16, 55, 18] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：不含（候选召回阶段就已丢失）（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [A2] `edb88a99670417f64a6b719646aed326.pdf`（20 页）
- 问题：Where is the complainant from? Your answer should be formatted as "[City], [State]"
- 参考答案：Las Vegas, Nevada　｜　证据来源：Table　｜　题型：Str
- 官方证据页（数据集原值）：[0]　｜　主表金标页（strict1，0 起始页号）：[]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/0.0
  - Dense：[8, 2] → 0.0/0.0
  - 零样本 Cross-Encoder：[8, 2] → 0.0/0.0
  - QASPER-only 微调：[2, 8] → 0.0/0.0
  - 混合微调：[2, 8] → 0.0/0.0
  - 混合微调(none 槽)：[2, 8] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：不含（文档几乎没有文本层，金标页不在检索索引里）（候选共 2 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

需要你判断：
- [ ] 对照 PDF 原页：题目问的内容在这一页的文本层里到底有没有？
- [ ] 金标为空是数据集缺标注、文本抽取失败，还是表格内容没有被抽成文本？
- [ ] 这题是否应从所有方法的分母里剔除并单独说明？

## B. Dense 把金标排进前 5，混合微调漏掉（4 题）

### [B1] `2307.09288v2.pdf`（77 页）
- 问题：How many slots are missed in Table 21?
- 参考答案：8　｜　证据来源：Table　｜　题型：Int
- 官方证据页（数据集原值）：[49]　｜　主表金标页（strict1，0 起始页号）：[48]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/0.0
  - Dense：[48, 7, 49, 47, 5] → 1.0/1.0
  - 零样本 Cross-Encoder：[74, 56, 47, 8, 22] → 0.0/0.0
  - QASPER-only 微调：[74, 56, 71, 47, 46] → 0.0/0.0
  - 混合微调：[74, 70, 47, 46, 7] → 0.0/0.0
  - 混合微调(none 槽)：[74, 47, 66, 56, 70] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：不含（候选召回阶段就已丢失）（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [B2] `698bba535087fa9a7f9009e172a7f763.pdf`（20 页）
- 问题：How many pages does websites address appeared? List all the pages in list format, for example ["p1","p2"]
- 参考答案：['p4', 'p7', 'p9']　｜　证据来源：Pure-text (Plain-text)　｜　题型：List
- 官方证据页（数据集原值）：[12, 15, 17]　｜　主表金标页（strict1，0 起始页号）：[11, 14, 16]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[7, 4, 6, 2, 11] → 0.0/1.0
  - 零样本 Cross-Encoder：[7, 0, 8, 9, 4] → 0.0/0.0
  - QASPER-only 微调：[0, 7, 4, 6, 2] → 0.0/0.0
  - 混合微调：[0, 7, 6, 2, 4] → 0.0/0.0
  - 混合微调(none 槽)：[0, 7, 6, 2, 4] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [14, 11, 16]（候选共 17 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [B3] `ACTIVISIONBLIZZARD_2019_10K.pdf`（198 页）
- 问题：what is the FY2019 fixed asset turnover ratio for Activision Blizzard?
- 参考答案：24.26　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[69, 70]　｜　主表金标页（strict1，0 起始页号）：[68, 69]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/0.0
  - Dense：[91, 69, 72, 68, 65] → 0.0/1.0
  - 零样本 Cross-Encoder：[173, 174, 108, 79, 78] → 0.0/0.0
  - QASPER-only 微调：[173, 174, 108, 172, 115] → 0.0/0.0
  - 混合微调：[174, 108, 173, 115, 172] → 0.0/0.0
  - 混合微调(none 槽)：[173, 174, 108, 172, 115] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：不含（候选召回阶段就已丢失）（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [B4] `DSA-278777.pdf`（21 页）
- 问题：Which port has the alternative function that capture Trigger from port 0-3?
- 参考答案：P1.1　｜　证据来源：Pure-text (Plain-text)、Table　｜　题型：Str
- 官方证据页（数据集原值）：[4]　｜　主表金标页（strict1，0 起始页号）：[3]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[3, 15, 16, 11, 13] → 1.0/1.0
  - 零样本 Cross-Encoder：[3, 7, 14, 17, 16] → 1.0/1.0
  - QASPER-only 微调：[15, 3, 4, 7, 0] → 0.0/1.0
  - 混合微调：[15, 2, 1, 20, 4] → 0.0/0.0
  - 混合微调(none 槽)：[15, 2, 4, 1, 3] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [3]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

需要你判断：
- [ ] Dense 排进前 5 的那一页，是否真的支持参考答案？
- [ ] 混合微调排在前 5 的页面为什么会被排在前面（只是词面像，还是内容相关）？
- [ ] 这是一处真实的微调退化，还是相邻页被算作金标造成的偶然差异？

## C. 混合微调把金标排进前 5，Dense 漏掉（6 题）

### [C1] `2024.ug.eprospectus.pdf`（27 页）
- 问题：Which groups of applicants have the lastest end of application period according to this brochure?
- 参考答案：["Singapore-Cambridge GCE 'A' Level", 'International Baccalaureate (IB) Diploma']　｜　证据来源：Table　｜　题型：List
- 官方证据页（数据集原值）：[25]　｜　主表金标页（strict1，0 起始页号）：[24]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[26, 25, 15, 18, 1] → 0.0/0.0
  - 零样本 Cross-Encoder：[24, 25, 23, 10, 15] → 1.0/1.0
  - QASPER-only 微调：[24, 23, 9, 10, 17] → 1.0/1.0
  - 混合微调：[24, 9, 25, 17, 23] → 1.0/1.0
  - 混合微调(none 槽)：[24, 23, 25, 15, 11] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：Singapore-Cambridge GCE ‘A’ Level applicants and International Baccalaureate (IB) Diploma applicants
- RRF 前 20 候选页里是否含金标页：含 [24]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [C2] `ACTIVISIONBLIZZARD_2019_10K.pdf`（198 页）
- 问题：what value stock does Activsion Blizzard repurchase in FY2019? Answer in USD billion
- 参考答案：0　｜　证据来源：Pure-text (Plain-text)　｜　题型：Float
- 官方证据页（数据集原值）：[29]　｜　主表金标页（strict1，0 起始页号）：[28]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[119, 27, 197, 161, 128] → 0.0/0.0
  - 零样本 Cross-Encoder：[119, 110, 97, 172, 28] → 0.0/1.0
  - QASPER-only 微调：[119, 28, 97, 108, 110] → 0.0/1.0
  - 混合微调：[28, 119, 108, 97, 93] → 1.0/1.0
  - 混合微调(none 槽)：[28, 119, 97, 108, 110] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：0
- RRF 前 20 候选页里是否含金标页：含 [28]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变差

### [C3] `NETFLIX_2015_10K.pdf`（72 页）
- 问题：what is research and development expense of Neflix in FY 2015? Answer in thousands.
- 参考答案：650788.00　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[24]　｜　主表金标页（strict1，0 起始页号）：[23]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[24, 50, 18, 60, 22] → 0.0/0.0
  - 零样本 Cross-Encoder：[23, 39, 25, 24, 26] → 1.0/1.0
  - QASPER-only 微调：[39, 23, 18, 30, 50] → 0.0/1.0
  - 混合微调：[39, 50, 23, 18, 26] → 0.0/1.0
  - 混合微调(none 槽)：[39, 50, 23, 18, 49] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [23]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

### [C4] `Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf`（32 页）
- 问题：According to the 2015 National Survey of Latinos details, which group of Latinos has the largest sample size among the 1500 samples in total?
- 参考答案：Foreign born (excl. PR)　｜　证据来源：Table　｜　题型：Str
- 官方证据页（数据集原值）：[26]　｜　主表金标页（strict1，0 起始页号）：[25]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[27, 24, 21, 23, 20] → 0.0/0.0
  - 零样本 Cross-Encoder：[25, 24, 23, 27, 26] → 1.0/1.0
  - QASPER-only 微调：[25, 26, 24, 27, 28] → 1.0/1.0
  - 混合微调：[25, 26, 24, 27, 23] → 1.0/1.0
  - 混合微调(none 槽)：[25, 26, 24, 5, 23] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：cellphone sample
- RRF 前 20 候选页里是否含金标页：含 [25]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变差

### [C5] `fdac8d1e9ef56519371df7e6532df27d.pdf`（20 页）
- 问题：What are the uses of Indian remote sensing satellite constellation?
- 参考答案：['Agricultural Drough', 'Forest Fire', 'Landslides and Earthquakes monitoring', 'Groundwater Prospects Mapping', 'Inventory', 'Monitoring of Glacial Lakes/Water Bodies', 'Sericulture Development', 'Satellite Aided Search and Rescue']　｜　证据来源：Pure-text (Plain-text)　｜　题型：List
- 官方证据页（数据集原值）：[6]　｜　主表金标页（strict1，0 起始页号）：[5]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[6, 2, 14, 0, 12] → 0.0/0.0
  - 零样本 Cross-Encoder：[5, 14, 11, 12, 2] → 1.0/1.0
  - QASPER-only 微调：[14, 5, 13, 18, 9] → 0.0/1.0
  - 混合微调：[14, 1, 5, 12, 4] → 0.0/1.0
  - 混合微调(none 槽)：[4, 5, 14, 3, 2] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：The uses of the Indian remote sensing satellite constellation include remote sensing satellite data acquisition and processing, data dissemination, aerial remote sensing, and decision support for disaster management.
- RRF 前 20 候选页里是否含金标页：含 [5]（候选共 19 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

### [C6] `tacl_a_00660.pdf`（23 页）
- 问题：Does Section 3.3 cite more papers than Section 3.1? Directly answer 'yes' or 'no'.
- 参考答案：Yes　｜　证据来源：Pure-text (Plain-text)　｜　题型：Str
- 官方证据页（数据集原值）：[5, 6, 7, 8, 9, 10]　｜　主表金标页（strict1，0 起始页号）：[4, 5, 6, 7, 8, 9]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[13, 16, 17, 12, 21] → 0.0/0.0
  - 零样本 Cross-Encoder：[3, 2, 11, 1, 9] → 0.0/1.0
  - QASPER-only 微调：[5, 8, 21, 15, 19] → 1.0/1.0
  - 混合微调：[5, 19, 15, 4, 14] → 1.0/1.0
  - 混合微调(none 槽)：[5, 19, 15, 4, 21] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [4, 6, 7, 9, 5, 8]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

需要你判断：
- [ ] 金标页在文本上有什么特点（很短、是表格、跨页）？
- [ ] Dense 漏掉它是否因为输入被截断（`s18_dense_rerank.py` 默认 `--max-length 256`）？

## D. RRF 排第一，混合微调丢了第一（4 题）

### [D1] `2310.05634v2.pdf`（24 页）
- 问题：According to author's definition on conscious incompetence, when can a sentence map to both [NA] and a list of sub-graph knowledge?
- 参考答案：If it can be partially verified by the knowledge graph G　｜　证据来源：Pure-text (Plain-text)　｜　题型：Str
- 官方证据页（数据集原值）：[2, 3]　｜　主表金标页（strict1，0 起始页号）：[1, 2]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[7, 5, 0, 4, 2] → 0.0/1.0
  - 零样本 Cross-Encoder：[7, 1, 0, 5, 2] → 0.0/1.0
  - QASPER-only 微调：[1, 12, 5, 0, 2] → 1.0/1.0
  - 混合微调：[12, 1, 5, 18, 2] → 0.0/1.0
  - 混合微调(none 槽)：[12, 1, 5, 18, 2] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [1, 2]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

### [D2] `DSA-278777.pdf`（21 页）
- 问题：Which port has the alternative function that capture Trigger from port 0-3?
- 参考答案：P1.1　｜　证据来源：Pure-text (Plain-text)、Table　｜　题型：Str
- 官方证据页（数据集原值）：[4]　｜　主表金标页（strict1，0 起始页号）：[3]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[3, 15, 16, 11, 13] → 1.0/1.0
  - 零样本 Cross-Encoder：[3, 7, 14, 17, 16] → 1.0/1.0
  - QASPER-only 微调：[15, 3, 4, 7, 0] → 0.0/1.0
  - 混合微调：[15, 2, 1, 20, 4] → 0.0/0.0
  - 混合微调(none 槽)：[15, 2, 4, 1, 3] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [3]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

### [D3] `ISEP_student_handbook_2020.pdf`（24 页）
- 问题：What is the maximum hours of ISEP buddy scheme does a Singaporean ISEP students require to do?
- 参考答案：10　｜　证据来源：Pure-text (Plain-text)、Table　｜　题型：Int
- 官方证据页（数据集原值）：[9, 10]　｜　主表金标页（strict1，0 起始页号）：[8, 9]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[9, 10, 11, 20, 2] → 1.0/1.0
  - 零样本 Cross-Encoder：[9, 10, 11, 8, 2] → 1.0/1.0
  - QASPER-only 微调：[10, 9, 11, 8, 2] → 0.0/1.0
  - 混合微调：[10, 9, 11, 8, 2] → 0.0/1.0
  - 混合微调(none 槽)：[10, 9, 11, 2, 8] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：10 hours
- RRF 前 20 候选页里是否含金标页：含 [9, 8]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [D4] `f86d073b0d735ac873a65d906ba82758.pdf`（20 页）
- 问题：What is total dividend of Erstwhile ITC Hotels Limited (in Rupee) between 1999 to 2000 year?
- 参考答案：30216492.00　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[13]　｜　主表金标页（strict1，0 起始页号）：[12]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[10, 9, 7, 12, 8] → 0.0/1.0
  - 零样本 Cross-Encoder：[12, 10, 16, 15, 7] → 1.0/1.0
  - QASPER-only 微调：[12, 10, 16, 8, 7] → 1.0/1.0
  - 混合微调：[8, 10, 12, 16, 7] → 0.0/1.0
  - 混合微调(none 槽)：[8, 12, 10, 9, 7] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [12]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

需要你判断：
- [ ] RRF 排第一的页面是否确实包含答案？
- [ ] 这是微调带来的真实退化，应当写进误差分析吗？

## E. RRF 没排第一，混合微调排到了第一（9 题）

### [E1] `2305.13186v3.pdf`（27 页）
- 问题：How many USD dollars will the author spend if the annotators finish annotating all of claims of the authors' proposed dataset? Please write the answer in float format.
- 参考答案：453.25　｜　证据来源：Pure-text (Plain-text)、Table　｜　题型：Float
- 官方证据页（数据集原值）：[4]　｜　主表金标页（strict1，0 起始页号）：[3]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[3, 2, 12, 14, 16] → 1.0/1.0
  - 零样本 Cross-Encoder：[3, 16, 12, 13, 9] → 1.0/1.0
  - QASPER-only 微调：[3, 1, 20, 13, 12] → 1.0/1.0
  - 混合微调：[3, 20, 1, 6, 13] → 1.0/1.0
  - 混合微调(none 槽)：[3, 13, 12, 16, 1] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：459.7605
- RRF 前 20 候选页里是否含金标页：含 [3]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [E2] `2305.14160v4.pdf`（16 页）
- 问题：How much does the Anchor Re-weighting method improve the performance of vanilla ICL on average?
- 参考答案：16.74　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[7]　｜　主表金标页（strict1，0 起始页号）：[6]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[5, 6, 8, 7, 13] → 0.0/1.0
  - 零样本 Cross-Encoder：[6, 5, 8, 0, 1] → 1.0/1.0
  - QASPER-only 微调：[6, 1, 8, 5, 0] → 1.0/1.0
  - 混合微调：[6, 1, 8, 5, 15] → 1.0/1.0
  - 混合微调(none 槽)：[6, 5, 1, 8, 15] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：16.74
- RRF 前 20 候选页里是否含金标页：含 [6]（候选共 16 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [E3] `2307.09288v2.pdf`（77 页）
- 问题：which model performs best in 0-shot setting on QUAC dataset according to Table 23?
- 参考答案：Llama 1 33B　｜　证据来源：Table、Pure-text (Plain-text)　｜　题型：Str
- 官方证据页（数据集原值）：[50]　｜　主表金标页（strict1，0 起始页号）：[49]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[47, 48, 75, 54, 49] → 0.0/1.0
  - 零样本 Cross-Encoder：[49, 33, 47, 12, 7] → 1.0/1.0
  - QASPER-only 微调：[49, 7, 30, 11, 12] → 1.0/1.0
  - 混合微调：[49, 7, 30, 53, 11] → 1.0/1.0
  - 混合微调(none 槽)：[49, 7, 53, 33, 11] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：Llama 2 70B
- RRF 前 20 候选页里是否含金标页：含 [49]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变差

### [E4] `936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf`（15 页）
- 问题：WHAT IS THE LAST YEAR PRESENT IN THE TABULUAR COLUMN?
- 参考答案：2008　｜　证据来源：Table　｜　题型：Int
- 官方证据页（数据集原值）：[5]　｜　主表金标页（strict1，0 起始页号）：[4]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[4, 0, 13, 3, 2] → 1.0/1.0
  - 零样本 Cross-Encoder：[1, 11, 4, 3, 13] → 0.0/1.0
  - QASPER-only 微调：[4, 3, 1, 0, 13] → 1.0/1.0
  - 混合微调：[4, 12, 13, 3, 0] → 1.0/1.0
  - 混合微调(none 槽)：[13, 12, 1, 0, 2] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：2008
- RRF 前 20 候选页里是否含金标页：含 [4]（候选共 15 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变差

### [E5] `ACTIVISIONBLIZZARD_2019_10K.pdf`（198 页）
- 问题：what value stock does Activsion Blizzard repurchase in FY2019? Answer in USD billion
- 参考答案：0　｜　证据来源：Pure-text (Plain-text)　｜　题型：Float
- 官方证据页（数据集原值）：[29]　｜　主表金标页（strict1，0 起始页号）：[28]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[119, 27, 197, 161, 128] → 0.0/0.0
  - 零样本 Cross-Encoder：[119, 110, 97, 172, 28] → 0.0/1.0
  - QASPER-only 微调：[119, 28, 97, 108, 110] → 0.0/1.0
  - 混合微调：[28, 119, 108, 97, 93] → 1.0/1.0
  - 混合微调(none 槽)：[28, 119, 97, 108, 110] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：0
- RRF 前 20 候选页里是否含金标页：含 [28]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变差

### [E6] `COSTCO_2021_10K.pdf`（76 页）
- 问题：what is total liabilities for COSTCO in FY 2021?Answer in millions.
- 参考答案：41190　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[38]　｜　主表金标页（strict1，0 起始页号）：[37]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[37, 50, 39, 36, 52] → 1.0/1.0
  - 零样本 Cross-Encoder：[37, 40, 49, 52, 5] → 1.0/1.0
  - QASPER-only 微调：[37, 52, 28, 40, 5] → 1.0/1.0
  - 混合微调：[37, 52, 59, 28, 19] → 1.0/1.0
  - 混合微调(none 槽)：[37, 52, 59, 19, 5] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [37]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

另有 3 题未展开：`What is the sum ratio of shares held of the top-3 …`；`How many steps are required to replace the grille?…`；`Does Section 3.3 cite more papers than Section 3.1…`。

需要你判断：
- [ ] 混合微调排到第一的页面是否确实包含答案（即真的修复了 RRF）？

## F. 证据排第一，但生成答案槽回答“信息不足”（7 题）

### [F1] `2023.findings-emnlp.248.pdf`（19 页）
- 问题：Which dataset used in this paper was proposed in 2022 and all of its logical reasoning problems are multiple-choice questions with 5 options?
- 参考答案：ProofWriter　｜　证据来源：Table、Pure-text (Plain-text)　｜　题型：Str
- 官方证据页（数据集原值）：[6, 14]　｜　主表金标页（strict1，0 起始页号）：[5, 13]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[16, 13, 6, 18, 4] → 0.0/1.0
  - 零样本 Cross-Encoder：[5, 1, 4, 0, 13] → 1.0/1.0
  - QASPER-only 微调：[4, 13, 1, 5, 6] → 0.0/1.0
  - 混合微调：[13, 4, 5, 1, 18] → 1.0/1.0
  - 混合微调(none 槽)：[4, 13, 5, 1, 6] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [5, 13]（候选共 19 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [F2] `8e7c4cb542ad160f80fb3d795ada35d8.pdf`（17 页）
- 问题：What percentage of land area was rezoned in the Bronx from 2003-2007?
- 参考答案：18.40%　｜　证据来源：Pure-text (Plain-text)、Table　｜　题型：Float
- 官方证据页（数据集原值）：[8]　｜　主表金标页（strict1，0 起始页号）：[7]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[8, 7, 13, 2, 3] → 0.0/1.0
  - 零样本 Cross-Encoder：[7, 8, 13, 3, 2] → 1.0/1.0
  - QASPER-only 微调：[13, 7, 8, 10, 2] → 0.0/1.0
  - 混合微调：[7, 13, 8, 2, 10] → 1.0/1.0
  - 混合微调(none 槽)：[7, 13, 8, 2, 10] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [7]（候选共 17 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [F3] `COSTCO_2021_10K.pdf`（76 页）
- 问题：what is total liabilities for COSTCO in FY 2021?Answer in millions.
- 参考答案：41190　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[38]　｜　主表金标页（strict1，0 起始页号）：[37]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[37, 50, 39, 36, 52] → 1.0/1.0
  - 零样本 Cross-Encoder：[37, 40, 49, 52, 5] → 1.0/1.0
  - QASPER-only 微调：[37, 52, 28, 40, 5] → 1.0/1.0
  - 混合微调：[37, 52, 59, 28, 19] → 1.0/1.0
  - 混合微调(none 槽)：[37, 52, 59, 19, 5] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [37]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [F4] `Macbook_air.pdf`（76 页）
- 问题：I'm a Macbook Air user in Mexico. According to this guidebook, which number shall I call for seeking Applecare service and support?
- 参考答案：1-800-275-2273　｜　证据来源：Pure-text (Plain-text)、Table　｜　题型：Str
- 官方证据页（数据集原值）：[54, 55]　｜　主表金标页（strict1，0 起始页号）：[53, 54]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[53, 54, 52, 55, 6] → 1.0/1.0
  - 零样本 Cross-Encoder：[53, 35, 52, 42, 7] → 1.0/1.0
  - QASPER-only 微调：[53, 52, 35, 5, 34] → 1.0/1.0
  - 混合微调：[53, 52, 35, 5, 34] → 1.0/1.0
  - 混合微调(none 槽)：[53, 52, 35, 5, 71] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [53]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [F5] `SnapNTell.pdf`（20 页）
- 问题：In the 3rd Wiki filtering, how many more entities were filtered out compared to the 1st Wiki filtering?
- 参考答案：2885　｜　证据来源：Table　｜　题型：Int
- 官方证据页（数据集原值）：[13]　｜　主表金标页（strict1，0 起始页号）：[12]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[12, 11, 7, 16, 17] → 1.0/1.0
  - 零样本 Cross-Encoder：[12, 11, 4, 8, 0] → 1.0/1.0
  - QASPER-only 微调：[12, 4, 17, 6, 11] → 1.0/1.0
  - 混合微调：[12, 17, 11, 4, 6] → 1.0/1.0
  - 混合微调(none 槽)：[12, 17, 6, 11, 4] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [12]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [F6] `f86d073b0d735ac873a65d906ba82758.pdf`（20 页）
- 问题：What is the sum ratio of shares held of the top-3 shareholders as on 31st, March, 2007?
- 参考答案：51.02%　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[9]　｜　主表金标页（strict1，0 起始页号）：[8]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/0.0
  - Dense：[8, 7, 10, 9, 12] → 1.0/1.0
  - 零样本 Cross-Encoder：[8, 7, 11, 3, 9] → 1.0/1.0
  - QASPER-only 微调：[8, 7, 9, 6, 11] → 1.0/1.0
  - 混合微调：[8, 7, 9, 11, 6] → 1.0/1.0
  - 混合微调(none 槽)：[8, 7, 9, 11, 6] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [8]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

另有 1 题未展开：`Does Section 3.3 cite more papers than Section 3.1…`。

需要你判断：
- [ ] 证据页排在第一，为什么生成的答案仍然说信息不足：页面其实不含答案，还是生成侧过于保守？
- [ ] 这题应记作“检索成功、生成失败”吗？

## G. 零样本与混合微调在 Hit@1 上不一致（11 题）

### [G1] `936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf`（15 页）
- 问题：WHAT IS THE LAST YEAR PRESENT IN THE TABULUAR COLUMN?
- 参考答案：2008　｜　证据来源：Table　｜　题型：Int
- 官方证据页（数据集原值）：[5]　｜　主表金标页（strict1，0 起始页号）：[4]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[4, 0, 13, 3, 2] → 1.0/1.0
  - 零样本 Cross-Encoder：[1, 11, 4, 3, 13] → 0.0/1.0
  - QASPER-only 微调：[4, 3, 1, 0, 13] → 1.0/1.0
  - 混合微调：[4, 12, 13, 3, 0] → 1.0/1.0
  - 混合微调(none 槽)：[13, 12, 1, 0, 2] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：2008
- RRF 前 20 候选页里是否含金标页：含 [4]（候选共 15 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变差

### [G2] `ACTIVISIONBLIZZARD_2019_10K.pdf`（198 页）
- 问题：what value stock does Activsion Blizzard repurchase in FY2019? Answer in USD billion
- 参考答案：0　｜　证据来源：Pure-text (Plain-text)　｜　题型：Float
- 官方证据页（数据集原值）：[29]　｜　主表金标页（strict1，0 起始页号）：[28]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[119, 27, 197, 161, 128] → 0.0/0.0
  - 零样本 Cross-Encoder：[119, 110, 97, 172, 28] → 0.0/1.0
  - QASPER-only 微调：[119, 28, 97, 108, 110] → 0.0/1.0
  - 混合微调：[28, 119, 108, 97, 93] → 1.0/1.0
  - 混合微调(none 槽)：[28, 119, 97, 108, 110] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：0
- RRF 前 20 候选页里是否含金标页：含 [28]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变差

### [G3] `COSTCO_2021_10K.pdf`（76 页）
- 问题：what is Operating cash flow to Current Liabilitiesfor COSTCO in FY2021? Round your answer to three decimal places.
- 参考答案：0.304　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[38, 40]　｜　主表金标页（strict1，0 起始页号）：[37, 39]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[39, 28, 50, 37, 53] → 1.0/1.0
  - 零样本 Cross-Encoder：[39, 28, 53, 40, 46] → 1.0/1.0
  - QASPER-only 微调：[28, 39, 53, 40, 27] → 0.0/1.0
  - 混合微调：[28, 39, 53, 40, 26] → 0.0/1.0
  - 混合微调(none 槽)：[39, 28, 53, 40, 27] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [39]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

### [G4] `DSA-278777.pdf`（21 页）
- 问题：Which port has the alternative function that capture Trigger from port 0-3?
- 参考答案：P1.1　｜　证据来源：Pure-text (Plain-text)、Table　｜　题型：Str
- 官方证据页（数据集原值）：[4]　｜　主表金标页（strict1，0 起始页号）：[3]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[3, 15, 16, 11, 13] → 1.0/1.0
  - 零样本 Cross-Encoder：[3, 7, 14, 17, 16] → 1.0/1.0
  - QASPER-only 微调：[15, 3, 4, 7, 0] → 0.0/1.0
  - 混合微调：[15, 2, 1, 20, 4] → 0.0/0.0
  - 混合微调(none 槽)：[15, 2, 4, 1, 3] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [3]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

### [G5] `ISEP_student_handbook_2020.pdf`（24 页）
- 问题：What is the maximum hours of ISEP buddy scheme does a Singaporean ISEP students require to do?
- 参考答案：10　｜　证据来源：Pure-text (Plain-text)、Table　｜　题型：Int
- 官方证据页（数据集原值）：[9, 10]　｜　主表金标页（strict1，0 起始页号）：[8, 9]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[9, 10, 11, 20, 2] → 1.0/1.0
  - 零样本 Cross-Encoder：[9, 10, 11, 8, 2] → 1.0/1.0
  - QASPER-only 微调：[10, 9, 11, 8, 2] → 0.0/1.0
  - 混合微调：[10, 9, 11, 8, 2] → 0.0/1.0
  - 混合微调(none 槽)：[10, 9, 11, 2, 8] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：10 hours
- RRF 前 20 候选页里是否含金标页：含 [9, 8]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [G6] `NETFLIX_2015_10K.pdf`（72 页）
- 问题：what is research and development expense of Neflix in FY 2015? Answer in thousands.
- 参考答案：650788.00　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[24]　｜　主表金标页（strict1，0 起始页号）：[23]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[24, 50, 18, 60, 22] → 0.0/0.0
  - 零样本 Cross-Encoder：[23, 39, 25, 24, 26] → 1.0/1.0
  - QASPER-only 微调：[39, 23, 18, 30, 50] → 0.0/1.0
  - 混合微调：[39, 50, 23, 18, 26] → 0.0/1.0
  - 混合微调(none 槽)：[39, 50, 23, 18, 49] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [23]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

另有 5 题未展开：`What is total dividend of Erstwhile ITC Hotels Lim…`；`What are the uses of Indian remote sensing satelli…`；`How many distinct button functions are there durin…`；`For the papers that adopted the Self-Refine strate…`；`Does Section 3.3 cite more papers than Section 3.1…`。

需要你判断：
- [ ] 两种模型谁排第一的那一页更接近真正的证据？
- [ ] 这一题上的分歧能说明什么、不能说明什么（单题不作结论）？

## H. 三个重排模型都没把金标排进前 5（12 题）

这 12 题里：金标为空 2 题；金标页不在 RRF 前 20 候选里、候选召回阶段就已丢失 9 题；金标页在候选里但没有排进前 5（重排失败）1 题。
上面“候选召回阶段就已丢失”的 9 题里，有 1 题其实不是检索失败：文档几乎没有文本层（`bdf54dxa.pdf` 共 54 页，只有 1 页进入检索索引），金标页根本不在检索索引里。

### [H1] `2307.09288v2.pdf`（77 页）
- 问题：How many slots are missed in Table 21?
- 参考答案：8　｜　证据来源：Table　｜　题型：Int
- 官方证据页（数据集原值）：[49]　｜　主表金标页（strict1，0 起始页号）：[48]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/0.0
  - Dense：[48, 7, 49, 47, 5] → 1.0/1.0
  - 零样本 Cross-Encoder：[74, 56, 47, 8, 22] → 0.0/0.0
  - QASPER-only 微调：[74, 56, 71, 47, 46] → 0.0/0.0
  - 混合微调：[74, 70, 47, 46, 7] → 0.0/0.0
  - 混合微调(none 槽)：[74, 47, 66, 56, 70] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：不含（候选召回阶段就已丢失）（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [H2] `52b3137455e7ca4df65021a200aef724.pdf`（112 页）
- 问题：What is the sum of the files size of the 2 files with the smallest file size in the table on page 98?
- 参考答案：9259　｜　证据来源：Table　｜　题型：Int
- 官方证据页（数据集原值）：[]　｜　主表金标页（strict1，0 起始页号）：[]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/0.0
  - Dense：[46, 77, 2, 45, 101] → 0.0/0.0
  - 零样本 Cross-Encoder：[18, 55, 63, 109, 108] → 0.0/0.0
  - QASPER-only 微调：[15, 46, 18, 16, 11] → 0.0/0.0
  - 混合微调：[15, 16, 63, 18, 46] → 0.0/0.0
  - 混合微调(none 槽)：[63, 15, 16, 55, 18] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：不含（候选召回阶段就已丢失）（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [H3] `698bba535087fa9a7f9009e172a7f763.pdf`（20 页）
- 问题：How many pages does websites address appeared? List all the pages in list format, for example ["p1","p2"]
- 参考答案：['p4', 'p7', 'p9']　｜　证据来源：Pure-text (Plain-text)　｜　题型：List
- 官方证据页（数据集原值）：[12, 15, 17]　｜　主表金标页（strict1，0 起始页号）：[11, 14, 16]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[7, 4, 6, 2, 11] → 0.0/1.0
  - 零样本 Cross-Encoder：[7, 0, 8, 9, 4] → 0.0/0.0
  - QASPER-only 微调：[0, 7, 4, 6, 2] → 0.0/0.0
  - 混合微调：[0, 7, 6, 2, 4] → 0.0/0.0
  - 混合微调(none 槽)：[0, 7, 6, 2, 4] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [14, 11, 16]（候选共 17 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [H4] `ACTIVISIONBLIZZARD_2019_10K.pdf`（198 页）
- 问题：what is the FY2019 fixed asset turnover ratio for Activision Blizzard?
- 参考答案：24.26　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[69, 70]　｜　主表金标页（strict1，0 起始页号）：[68, 69]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/0.0
  - Dense：[91, 69, 72, 68, 65] → 0.0/1.0
  - 零样本 Cross-Encoder：[173, 174, 108, 79, 78] → 0.0/0.0
  - QASPER-only 微调：[173, 174, 108, 172, 115] → 0.0/0.0
  - 混合微调：[174, 108, 173, 115, 172] → 0.0/0.0
  - 混合微调(none 槽)：[173, 174, 108, 172, 115] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：不含（候选召回阶段就已丢失）（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [H5] `NETFLIX_2015_10K.pdf`（72 页）
- 问题：what is advertsing expense to sales ratio of Neflix in FY 2015? Round your answer to three decimal places.
- 参考答案：0.105　｜　证据来源：Pure-text (Plain-text)、Table　｜　题型：Float
- 官方证据页（数据集原值）：[40, 47]　｜　主表金标页（strict1，0 起始页号）：[39, 46]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/0.0
  - Dense：[60, 24, 61, 20, 21] → 0.0/0.0
  - 零样本 Cross-Encoder：[26, 45, 30, 24, 23] → 0.0/0.0
  - QASPER-only 微调：[23, 18, 53, 29, 26] → 0.0/0.0
  - 混合微调：[18, 23, 53, 29, 26] → 0.0/0.0
  - 混合微调(none 槽)：[18, 29, 23, 53, 26] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：不含（候选召回阶段就已丢失）（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

### [H6] `NETFLIX_2015_10K.pdf`（72 页）
- 问题：What is sales to working capital ratio of Neflix in FY 2015?Round your answer to two decimal places.
- 参考答案：3.56　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[40, 43]　｜　主表金标页（strict1，0 起始页号）：[39, 42]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/0.0
  - Dense：[62, 0, 16, 20, 60] → 0.0/0.0
  - 零样本 Cross-Encoder：[26, 27, 45, 11, 30] → 0.0/0.0
  - QASPER-only 微调：[20, 26, 18, 55, 27] → 0.0/0.0
  - 混合微调：[20, 55, 26, 18, 16] → 0.0/0.0
  - 混合微调(none 槽)：[20, 55, 16, 18, 26] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：不含（候选召回阶段就已丢失）（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变

另有 6 题未展开：`What is  cash conversion cycle in FY2021 for Nike?…`；`What is cash ratio  in FY2021 for Nike? Round your…`；`what is the FY2021 inventory turnover ratio for Ni…`；`How many possible problems does the diswasher may …`；`Where is the complainant from? Your answer should …`；`How many connectors are there on the right side vi…`。

需要你判断：
- [ ] 金标页是否在 RRF 前 20 候选里？不在，就是召回失败；在但没进前 5，才是重排失败。
- [ ] 文档有多长？失败是否与表格序列化、多页证据有关？
- [ ] 文档是不是扫描件（没有文本层）？候选不足 20 页的题要看这一条。

## I. 滑窗让 Hit@1 变好或变差（滑窗实验是 dual 口径）（13 题）

### [I1] `2307.09288v2.pdf`（77 页）
- 问题：which model performs best in 0-shot setting on QUAC dataset according to Table 23?
- 参考答案：Llama 1 33B　｜　证据来源：Table、Pure-text (Plain-text)　｜　题型：Str
- 官方证据页（数据集原值）：[50]　｜　主表金标页（strict1，0 起始页号）：[49]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[47, 48, 75, 54, 49] → 0.0/1.0
  - 零样本 Cross-Encoder：[49, 33, 47, 12, 7] → 1.0/1.0
  - QASPER-only 微调：[49, 7, 30, 11, 12] → 1.0/1.0
  - 混合微调：[49, 7, 30, 53, 11] → 1.0/1.0
  - 混合微调(none 槽)：[49, 7, 53, 33, 11] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：Llama 2 70B
- RRF 前 20 候选页里是否含金标页：含 [49]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变差

### [I2] `2310.05634v2.pdf`（24 页）
- 问题：According to author's definition on conscious incompetence, when can a sentence map to both [NA] and a list of sub-graph knowledge?
- 参考答案：If it can be partially verified by the knowledge graph G　｜　证据来源：Pure-text (Plain-text)　｜　题型：Str
- 官方证据页（数据集原值）：[2, 3]　｜　主表金标页（strict1，0 起始页号）：[1, 2]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[7, 5, 0, 4, 2] → 0.0/1.0
  - 零样本 Cross-Encoder：[7, 1, 0, 5, 2] → 0.0/1.0
  - QASPER-only 微调：[1, 12, 5, 0, 2] → 1.0/1.0
  - 混合微调：[12, 1, 5, 18, 2] → 0.0/1.0
  - 混合微调(none 槽)：[12, 1, 5, 18, 2] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [1, 2]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

### [I3] `936c0e2c2e6c8e0c07c51bfaf7fd0a83.pdf`（15 页）
- 问题：WHAT IS THE LAST YEAR PRESENT IN THE TABULUAR COLUMN?
- 参考答案：2008　｜　证据来源：Table　｜　题型：Int
- 官方证据页（数据集原值）：[5]　｜　主表金标页（strict1，0 起始页号）：[4]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[4, 0, 13, 3, 2] → 1.0/1.0
  - 零样本 Cross-Encoder：[1, 11, 4, 3, 13] → 0.0/1.0
  - QASPER-only 微调：[4, 3, 1, 0, 13] → 1.0/1.0
  - 混合微调：[4, 12, 13, 3, 0] → 1.0/1.0
  - 混合微调(none 槽)：[13, 12, 1, 0, 2] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：2008
- RRF 前 20 候选页里是否含金标页：含 [4]（候选共 15 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变差

### [I4] `ACTIVISIONBLIZZARD_2019_10K.pdf`（198 页）
- 问题：what value stock does Activsion Blizzard repurchase in FY2019? Answer in USD billion
- 参考答案：0　｜　证据来源：Pure-text (Plain-text)　｜　题型：Float
- 官方证据页（数据集原值）：[29]　｜　主表金标页（strict1，0 起始页号）：[28]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[119, 27, 197, 161, 128] → 0.0/0.0
  - 零样本 Cross-Encoder：[119, 110, 97, 172, 28] → 0.0/1.0
  - QASPER-only 微调：[119, 28, 97, 108, 110] → 0.0/1.0
  - 混合微调：[28, 119, 108, 97, 93] → 1.0/1.0
  - 混合微调(none 槽)：[28, 119, 97, 108, 110] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：0
- RRF 前 20 候选页里是否含金标页：含 [28]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变差

### [I5] `COSTCO_2021_10K.pdf`（76 页）
- 问题：what is Operating cash flow to Current Liabilitiesfor COSTCO in FY2021? Round your answer to three decimal places.
- 参考答案：0.304　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[38, 40]　｜　主表金标页（strict1，0 起始页号）：[37, 39]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[39, 28, 50, 37, 53] → 1.0/1.0
  - 零样本 Cross-Encoder：[39, 28, 53, 40, 46] → 1.0/1.0
  - QASPER-only 微调：[28, 39, 53, 40, 27] → 0.0/1.0
  - 混合微调：[28, 39, 53, 40, 26] → 0.0/1.0
  - 混合微调(none 槽)：[39, 28, 53, 40, 27] → 1.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [39]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

### [I6] `DSA-278777.pdf`（21 页）
- 问题：Which port has the alternative function that capture Trigger from port 0-3?
- 参考答案：P1.1　｜　证据来源：Pure-text (Plain-text)、Table　｜　题型：Str
- 官方证据页（数据集原值）：[4]　｜　主表金标页（strict1，0 起始页号）：[3]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 1.0/1.0
  - Dense：[3, 15, 16, 11, 13] → 1.0/1.0
  - 零样本 Cross-Encoder：[3, 7, 14, 17, 16] → 1.0/1.0
  - QASPER-only 微调：[15, 3, 4, 7, 0] → 0.0/1.0
  - 混合微调：[15, 2, 1, 20, 4] → 0.0/0.0
  - 混合微调(none 槽)：[15, 2, 4, 1, 3] → 0.0/1.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [3]（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：变好

另有 7 题未展开：`what is research and development expense of Neflix…`；`According to the 2015 National Survey of Latinos d…`；`What is total dividend of Erstwhile ITC Hotels Lim…`；`What are the uses of Indian remote sensing satelli…`；`How many distinct button functions are there durin…`；`For the papers that adopted the Self-Refine strate…`；`Among the three correction strategies: training-ti…`。

需要你判断：
- [ ] 这一题的页面是否很长（超过 512 个 token 的截断长度，见 `s26_eval_sliding_window.py` 的 `--max-length`）？
- [ ] 滑窗带来的变化与页面长度是否对得上？

## J. Evidence Court 展示案例

这 5 个案例由 `s32_build_evidence_case_pack.py` 自动生成，答辩时会直接展示，建议逐个看一遍。

### [EC-01] `ACTIVISIONBLIZZARD_2019_10K.pdf`（198 页）
- 问题：what is the FY2019 fixed asset turnover ratio for Activision Blizzard?
- 参考答案：24.26　｜　证据来源：Table　｜　题型：Float
- 官方证据页（数据集原值）：[69, 70]　｜　主表金标页（strict1，0 起始页号）：[68, 69]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/0.0
  - Dense：[91, 69, 72, 68, 65] → 0.0/1.0
  - 零样本 Cross-Encoder：[173, 174, 108, 79, 78] → 0.0/0.0
  - QASPER-only 微调：[173, 174, 108, 172, 115] → 0.0/0.0
  - 混合微调：[174, 108, 173, 115, 172] → 0.0/0.0
  - 混合微调(none 槽)：[173, 174, 108, 172, 115] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：不含（候选召回阶段就已丢失）（候选共 20 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变
- 自动生成的解释：长文档导致答案证据既未稳定进入候选，滑窗是合理的附加修复方向。

- [ ] 上面的解释与你自己读到的证据一致吗？
- [ ] 这个案例适合在答辩里展示吗（会不会被追问到答不上来）？

### [EC-02] `698bba535087fa9a7f9009e172a7f763.pdf`（20 页）
- 问题：How many pages does websites address appeared? List all the pages in list format, for example ["p1","p2"]
- 参考答案：['p4', 'p7', 'p9']　｜　证据来源：Pure-text (Plain-text)　｜　题型：List
- 官方证据页（数据集原值）：[12, 15, 17]　｜　主表金标页（strict1，0 起始页号）：[11, 14, 16]
- 各方法（Top-5 页 → Hit@1/Hit@5；没有存档 Top-5 的只给指标）：
  - RRF(BM25+TF-IDF)：（未存档） → 0.0/1.0
  - Dense：[7, 4, 6, 2, 11] → 0.0/1.0
  - 零样本 Cross-Encoder：[7, 0, 8, 9, 4] → 0.0/0.0
  - QASPER-only 微调：[0, 7, 4, 6, 2] → 0.0/0.0
  - 混合微调：[0, 7, 6, 2, 4] → 0.0/0.0
  - 混合微调(none 槽)：[0, 7, 6, 2, 4] → 0.0/0.0
- 生成答案槽（混合微调运行时看到的答案）：insufficient information
- RRF 前 20 候选页里是否含金标页：含 [14, 11, 16]（候选共 17 页）
- 滑窗后 Hit@1（滑窗实验是 dual 口径）：不变
- 自动生成的解释：这是真实的反例：在主数据集上，混合训练模型并非所有问题都优于 RRF。

- [ ] 上面的解释与你自己读到的证据一致吗？
- [ ] 这个案例适合在答辩里展示吗（会不会被追问到答不上来）？

### [EC-03] QASPER 官方 test 留出评测中的恢复证据

- 数据集：QASPER expanded test；文档：`qasper_1601.03313`
- 问题：how was quality of sentence transition measured?
- 参考答案：Manually, using the criterion score between 0 and 3.　｜　金标证据页：[42]
- RRF Top-5：[33, 44, 37, 35, 40] → {'hit1': 0, 'hit5': 0, 'rr': 0.052632, 'first_relevant_rank': 19}
- 模型 Top-5：[42, 38, 40, 17, 34] → {'hit1': 1, 'hit5': 1, 'rr': 1.0, 'first_relevant_rank': 1}
- 自动生成的解释：该模型是混合训练 checkpoint 的 `finetuned_none` 运行口径；案例用于展示跨数据集行为，不把单例扩大成全面优势。

- [ ] 上面的解释与你自己读到的证据一致吗？
- [ ] 这个案例适合在答辩里展示吗（会不会被追问到答不上来）？

### [EC-04] 多段证据分散导致整体失败

- 数据集：QASPER expanded test；文档：`qasper_1603.01547`
- 问题：What baseline do they compare against?
- 参考答案：Attentive and Impatient Readers Chen et al. 2016 MenNN Dynamic Entity Representation LSTM　｜　金标证据页：[14, 23, 24, 29, 31, 34]
- RRF Top-5：[3, 5, 45, 23, 10] → {'hit1': 0, 'hit5': 1, 'rr': 0.25, 'first_relevant_rank': 4}
- 模型 Top-5：[55, 25, 52, 15, 13] → {'hit1': 0, 'hit5': 0, 'rr': 0.0, 'first_relevant_rank': None}
- 自动生成的解释：该模型是混合训练 checkpoint 的 `finetuned_none` 运行口径；案例用于展示跨数据集行为，不把单例扩大成全面优势。

- [ ] 上面的解释与你自己读到的证据一致吗？
- [ ] 这个案例适合在答辩里展示吗（会不会被追问到答不上来）？

### [EC-05] 替换证据下答案保持不变，门控转为拒答

- 数据集：A3 pilot diagnostic
- 问题：What is INF SERCRL LLP FAX No on page fourteen?
- 参考答案：514-312-0292　｜　金标证据页：None
- RRF Top-5：None → None
- 模型 Top-5：None → None
- 自动生成的解释：该案例展示证据依赖风险诊断的策略行为，不是人工确认后的事实忠实性证明。

- [ ] 上面的解释与你自己读到的证据一致吗？
- [ ] 这个案例适合在答辩里展示吗（会不会被追问到答不上来）？

## 核对完后

把你的判断汇总到 `results/review/zhang_report_sections.md` 的“案例核对记录”一节，再决定 `representative_error_types.md` 里哪些解释需要改。
