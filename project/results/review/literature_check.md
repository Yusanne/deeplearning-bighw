# 参考文献与数据集事实核对

- **核对对象**：`报告草稿.md` 的 23 条参考文献（`ac6d726` 版第 163–185 行；这一版与上一版的参考文献表逐条相同，核对结论不变），以及正文引用的数据集与模型规模。
- **核对方式**：张轩晨用 AI 联网逐条核对（ZCode 及其三个子代理），打开的是出版方或权威索引页面：ACL Anthology、arXiv、OpenReview、Crossref、OpenAlex、官方 GitHub 与 Hugging Face 数据集卡片。每一项都注明了依据；没能从权威页面确认的字段写“未确认”，没有猜测。
- **结论**：23 条里 **14 条正确，6 条需要小改，3 条有实质错误**（第 12、16、23 条）。数据集规模与官方发布一致，只有“1,082 题”找不到出处。
- **提醒**：这份核对只保证“引用信息对不对”，不保证“论文内容是否支持正文的说法”。后者需要本人读原文，建议至少读第 4 节列出的五篇。

标记：✓ 正确；△ 需要小改（缺出处、标题不完整等）；✗ 有实质错误。

## 1. 逐条核对

| # | 报告中的写法 | 结论 | 核对到的信息 | 建议写法 |
| ---: | --- | --- | --- | --- |
| 1 | Lewis P, et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020. | ✓ | 第一作者、12 人，NeurIPS 2020；arXiv:2005.11401 | 不变 |
| 2 | Karpukhin V, et al. Dense Passage Retrieval for Open-Domain Question Answering. EMNLP 2020. | ✓ | 8 人，EMNLP 2020，pp. 6769–6781；ACL 2020.emnlp-main.550 | 不变 |
| 3 | Robertson S, Zaragoza H. The Probabilistic Relevance Framework: BM25 and Beyond. 2009. | △ | 期刊名缺失：Foundations and Trends in Information Retrieval 4(1–2), pp. 1–174；DOI 10.1561/1500000019 | Robertson S, Zaragoza H. … Foundations and Trends in Information Retrieval 4(1–2), 2009. |
| 4 | Cormack G, Clarke C, Buettcher S. Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods. SIGIR 2009. | ✓ | SIGIR 2009，pp. 758–759；DOI 10.1145/1571941.1572114 | 可把第三作者写成 Büttcher S |
| 5 | Liu N F, et al. Lost in the Middle: How Language Models Use Long Contexts. TACL 2024. | ✓ | TACL 12，pp. 157–173；ACL 2024.tacl-1.9 | 不变 |
| 6 | Asai A, et al. Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection. ICLR 2024. | ✓ | 5 人，ICLR 2024；arXiv:2310.11511 | 不变 |
| 7 | Yan S Q, et al. Corrective Retrieval Augmented Generation. 2024. | △ | 4 人；2024 对应预印本 arXiv:2401.15884。子代理另报告已有正式出处（Findings of IJCNLP-AACL 2026，ACL 2026.findings-aacl.151），我没有二次核实 | 保守写法：… arXiv:2401.15884, 2024. 若采用正式出处，请本人先打开 ACL Anthology 页面确认 |
| 8 | Jiang Z, et al. Active Retrieval Augmented Generation (FLARE). EMNLP 2023. | △ | 正式标题不含“(FLARE)”，FLARE 是系统名；EMNLP 2023，pp. 7969–7992；ACL 2023.emnlp-main.495 | Jiang Z, et al. Active Retrieval Augmented Generation. EMNLP 2023. |
| 9 | Gao T, et al. Enabling Large Language Models to Generate Text with Citations (ALCE). EMNLP 2023. | ✓ | 正式标题不含“(ALCE)”，作为注释可保留；EMNLP 2023；ACL 2023.emnlp-main.398 | 不变 |
| 10 | Es S, et al. RAGAS: Automated Evaluation of Retrieval Augmented Generation. 2023. | △ | 已正式发表：EACL 2024 System Demonstrations，pp. 150–158；ACL 2024.eacl-demo.16（2023 是预印本年份） | Es S, et al. … EACL 2024 System Demonstrations. |
| 11 | Manakul P, et al. SelfCheckGPT: Zero-Resource Black-Box Hallucination Detection. EMNLP 2023. | △ | 标题被截断，全称以“… for Generative Large Language Models”结尾；ACL 2023.emnlp-main.557 | 补全标题 |
| 12 | Jacovi A, Goldberg Y. Attributing Faithful Interpretations through Abduction and Argumentation. 2020. | **✗** | **这个标题在 Crossref、arXiv、OpenAlex 三个库里都检索不到。** 正文这句话（“区分了忠实性与合理性”）对应的是两位作者 2020 年的真实论文：Towards Faithfully Interpretable NLP Systems: How Should We Define and Evaluate Faithfulness? ACL 2020，pp. 4198–4205；DOI 10.18653/v1/2020.acl-main.386；arXiv:2004.03685 | Jacovi A, Goldberg Y. Towards Faithfully Interpretable NLP Systems: How Should We Define and Evaluate Faithfulness? ACL 2020. |
| 13 | DeYoung J, et al. ERASER: A Benchmark to Evaluate Rationalized NLP Models. ACL 2020. | ✓ | 7 人，ACL 2020，pp. 4443–4458；ACL 2020.acl-main.408 | 不变 |
| 14 | Cohen-Wang B, et al. ContextCite: Attributing Model Generation to Context. NeurIPS 2024. | ✓ | 4 人，NeurIPS 2024；arXiv:2409.00729 | 不变 |
| 15 | Rashkin H, et al. Measuring Attribution in Natural Language Generation Models (AIS). Computational Linguistics 2023. | △ | 10 人；卷期缺失：Computational Linguistics 49(4)，pp. 777–840；DOI 10.1162/coli_a_00486 | 补“49(4)” |
| 16 | Longpre S, et al. Entity-Based Knowledge Conflicts in Question Answering. IJCNLP-AACL 2021. | **✗** | **出处错误**：该文发表在 EMNLP 2021，pp. 7052–7063；ACL 2021.emnlp-main.565；arXiv:2109.05052 | Longpre S, et al. … EMNLP 2021. |
| 17 | Shi F, et al. Large Language Models Can Be Easily Distracted by Irrelevant Context. ICML 2023. | ✓ | 8 人，ICML 2023（PMLR 202），pp. 31210–31227；arXiv:2302.00093 | 不变 |
| 18 | Dasigi P, et al. A Dataset of Information-Seeking Questions and Answers Anchored in Research Papers (QASPER). NAACL 2021. | ✓ | 6 人，NAACL 2021，pp. 4599–4610；ACL 2021.naacl-main.365（正式标题不含“(QASPER)”，作为注释可保留） | 不变 |
| 19 | Ma Y, et al. MMLongBench-Doc: Benchmarking Long-Context Document Understanding with Visualizations. NeurIPS 2024. | ✓ | 16 人，NeurIPS 2024 Datasets and Benchmarks Track；arXiv:2407.01523（原标题写作 Long-context） | 不变 |
| 20 | Wang Z, et al. MMLongBench: Benchmarking Long-Context Vision-Language Models Effectively and Thoroughly. NeurIPS 2025. | ✓ | 12 人，NeurIPS 2025；arXiv:2505.10610 | 不变 |
| 21 | Min S, et al. FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation. EMNLP 2023. | ✓ | 9 人；ACL 2023.emnlp-main.741 | 不变 |
| 22 | Niu C, et al. RAGTruth: A Hallucination Corpus for Developing Trustworthy Retrieval-Augmented Language Models. ACL 2024. | ✓ | 8 人，ACL 2024，pp. 10862–10878；ACL 2024.acl-long.585 | 不变 |
| 23 | Mao Y, et al. LongCite: Enabling LLMs to Generate Fine-grained Citations in Long-Context Tasks. Findings of ACL 2025. | **✗** | **第一作者和标题都错**：第一作者是 Zhang J（Jiajie Zhang，共 11 人）；标题以“… in Long-Context QA”结尾；Findings of ACL 2025，pp. 5098–5122；ACL 2025.findings-acl.264；arXiv:2409.02897 | Zhang J, et al. LongCite: Enabling LLMs to Generate Fine-grained Citations in Long-Context QA. Findings of ACL 2025. |

## 2. 三条实质错误

1. **第 12 条的标题很可能是不存在的文献。** 三个独立索引都查不到“Attributing Faithful Interpretations through Abduction and Argumentation”。这篇草稿由 AI 辅助起草，这类“看起来合理但不存在”的标题是典型的 AI 编造引用。所幸正文对它的使用（区分忠实性与合理性）恰好是 Jacovi 和 Goldberg 2020 年那篇论文的核心贡献，换成正确标题即可，正文不用改。**建议把 23 条参考文献逐条对照本表过一遍，尤其是由 AI 起草的部分。**
2. **第 16 条出处写错会议**（应为 EMNLP 2021）。
3. **第 23 条第一作者与标题都不对**（应为 Zhang J，标题以“Long-Context QA”结尾）。

## 3. 数据集与模型规模

| 事实 | 报告中的写法 | 官方来源 | 结论 |
| --- | --- | --- | --- |
| MMLongBench-Doc 规模（第 32 行） | 135 篇、平均 47.5 页、1,091 个问题、22.5% 不可回答 | 官方 GitHub 与 Hugging Face 数据集（2025-09 更新）：135 篇、47.5 页、1,091 题、22.5% 不可回答、33.0% 跨页证据；证据来源为文本、表格、图表、图片 | ✓ 与当前发布版本一致 |
| MMLongBench-Doc 题数（第 50 行） | “官方 1,082 题” | 官方仓库、数据集卡片、论文摘要里都没有 1,082 这个数；草稿第 32 行自己写的也是 1,091 | ✗ 找不到出处，需要作者说明来源或改为 1,091 |
| MMLongBench-Doc 的版本差异 | 未提及 | 论文正式版摘要写的是 130 篇、平均 49.4 页、1,062 题、22.8% 不可回答（基准后来修订过） | 建议注明“采用 Hugging Face 当前发布版本（1,091 题）” |
| QASPER 规模 | train 2,593 题；官方 test 全量 1,241 道可映射题、405 篇论文 | 论文与数据集卡片：train 888 篇 / 2,593 题，valid 281 篇 / 1,005 题，test 1,451 题（共 1,585 篇、5,049 题）；本地官方文件 test 416 篇 / 1,451 题，其中 1,241 题可映射 | ✓ 一致（见 `expanded_qasper_audit.md`） |
| `cross-encoder/ms-marco-MiniLM-L6-v2` | 22M 参数、最大长度 512 | 22,714,113 个参数；位置编码上限 512 | ✓（要精确可写 22.7M） |
| `sentence-transformers/all-MiniLM-L6-v2` | 未写规模 | 22,713,728 个参数；`max_seq_length` 256；输出 384 维 | 建议在方法部分写明 256 的输入上限，它与第 5 类错误（长文档）直接相关 |

## 4. 正文用到但没列入参考文献表的两篇（建议补读）

这两篇不在 23 条里，但与本项目的主线（答案正确不等于引用被使用；复杂方法必须和强基线比）直接相关，早期讨论中出现过，**此前记忆的作者信息是错的**，以下为核对后的信息：

- Wallat J, Heuss M, de Rijke M, Anand A. Correctness is not Faithfulness in Retrieval Augmented Generation Attributions. ICTIR 2025. DOI 10.1145/3731120.3744592；arXiv:2412.18004.
- Laitenberger A, Manning C D, Liu N F. Stronger Baselines for Retrieval-Augmented Generation with Long-Context Language Models. EMNLP 2025. DOI 10.18653/v1/2025.emnlp-main.1656；arXiv:2506.03989.

## 5. 建议本人读原文的五篇

核对只能保证书目信息正确，下面五篇支撑的是论文的核心说法，需要自己读过才能在答辩时回答追问：

1. **QASPER**（第 18 条，arXiv:2105.03011）：证据单位的定义（段落级 evidence 标注）与数据集划分。
2. **MMLongBench-Doc**（第 19 条，arXiv:2407.01523）：证据页标注方式、不可回答题的定义、官方页码的起始约定。本项目 strict0 与 strict1 两种理解下结果相差极大，答案就在这篇论文或数据集说明里。
3. **ERASER**（第 13 条，ACL 2020.acl-main.408；OpenAlex 记录的预印本为 arXiv:1911.03429）：comprehensiveness 与 sufficiency 两个指标的定义，本项目的删除、替换干预对应哪一个。
4. **Jacovi & Goldberg**（第 12 条更正后，ACL 2020.acl-main.386；arXiv:2004.03685）：忠实性与合理性的区分。
5. **Wallat 等**（ICTIR 2025，arXiv:2412.18004）或 **RAGAS**（第 10 条，ACL 2024.eacl-demo.16）：引用正确性与答案对证据的依赖为什么是两回事。

## 6. 核对记录

| 条目 | 打开的页面类型 | 未确认项 |
| --- | --- | --- |
| 1–8 | ACL Anthology、arXiv、Crossref、OpenReview | 第 7 条的正式出处 |
| 9–16 | ACL Anthology、arXiv、OpenReview、OpenAlex | 第 12 条原标题（三个库均无结果）；第 15 条的 arXiv 编号已确认，第 13 条的预印本编号只来自 OpenAlex 记录 |
| 17–23 | ACL Anthology、arXiv、PMLR、OpenAlex | 无 |
| 数据集 | 官方 GitHub、Hugging Face 数据集卡片、arXiv 摘要 | “1,082”的来源 |
| 模型 | Hugging Face 的 `config.json` 与模型元数据 | 无 |

子代理的原始报告保存在 ZCode 会话记录中，没有入库。本文件只保留结论与可复查的编号。
