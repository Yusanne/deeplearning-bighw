# CiteFaith · 长文档问答中段落选择与呈现顺序的相对贡献

[论文 PDF](报告.pdf) ｜ [汇报 PDF](pre/深度学习学术汇报_蓝色简约.pdf) ｜ [双人提词卡](pre/汇报提词卡.pdf) ｜ [复现指南](project/README.md) ｜ [成员分工与 AI 使用](AI_USAGE.md)

在 QASPER 的 657 道题上，我们固定阅读器每次看到的段落数为 5，交叉组合 BM25 和原混合重排器的选段与排序结果，再用双因素 Shapley 分解估计两者对答案 F1 的贡献。两种阅读器的平均增益都主要来自选段。另一个等量训练实验检验少量页级监督能否改善证据定位。

## 目录导航

| 目录 | 内容 |
|---|---|
| [pre/](pre/) | [逐页讲稿](pre/汇报方案.md)、[分人排练材料](pre/分人汇报/)、蓝色汇报及提词卡的 PDF 与源码 |
| [figures/](figures/) | 论文插图、[框架图制作记录](figures/report_framework_prompt.md)与[绘图脚本](figures/make_report_figures.py) |
| [project/](project/) | [实验复核](project/WORKSHOP.md)、[运行脚本](project/scripts/README.md)、[配置](project/configs/)、[测试](project/tests/)和[逐题结果](project/results/workshop/) |
| [analysis/](analysis/) | 论文的分组分析、截断实验、评分敏感性和训练记录复核 |
| [app/](app/README.md) | 先导实验的离线证据对照工具 |
| [_archive/](_archive/README.md) | 早期选题、阅读笔记、阶段修正说明和旧版图件 |

## 关键结果

- **跨单位训练**。在三对随机种子、相同更新次数和相同候选下，加入 231 个严格页级样本相对增加等量段落样本，QASPER 的 Hit@1 变化为 +0.05 个百分点，48 道可提取原生文本的页级题为 −3.47 个百分点。两项配对区间均跨零。详见[段落结果](project/results/workshop/retrieval/qasper_summary.md)和[页面结果](project/results/workshop/retrieval/mm_summary.md)。
- **检索与回答**。新增 657 题来自 244 篇论文，与课程版 200 题的论文没有重合。在 Qwen2.5-7B-Instruct 上，原混合重排器相对 BM25 的官方 Answer F1 从 0.3640 升至 0.4525。交叉替换前五段的集合和展示顺序后，选段贡献约 +0.086，顺序贡献约 +0.002。相对零样本和 Qwen3 重排器的差值区间均跨零。详见[逐配置结果](project/results/workshop/answers/validation/metrics.md)与[第二阅读器复核](project/results/workshop/replication/metrics.md)。
- **选段与排序**。把每道题四种输入的可见字符数和各段长度分布匹配后，选段贡献仍高于展示顺序贡献。两者相减，在 Qwen 和 Mistral 上分别为 +0.079 和 +0.078 F1。[等字符数对照](project/results/workshop/budget/metrics.md)给出校正区间、词元数接近的子集和解析失败的影响。[重跑检查](project/results/workshop/restart/metrics.md)记录了换环境后对同一输入作答的差异。
- **评分会影响结论**。保留课程版 200 题的原始回答，原混合重排器相对 BM25 的单参考宽松命中差为 +0.005，多参考 Answer F1 差为 +0.102。两种指标的含义不同。[评分分歧表](project/results/workshop/sensitivity/metric_choices.md)分开计算参考数量、评分规则和拒答计分的影响，[逐题实例](project/results/workshop/sensitivity/examples.md)展示分数变化对应的原回答。
- **稠密候选**。在 1,241 道 QASPER 题中，保留 BM25，把 TF-IDF 换为 Qwen3-Embedding-8B 并做排名融合，前 20 个候选的命中题数从 1,100 增至 1,157。原混合模型重排后的 Hit@5 提升约 3.2 个百分点，Hit@1 没有同样的改善。详见[候选对照](project/results/workshop/controls/qasper_summary.md)。

这里的原混合重排器是课程阶段留下的模型。新训练模型、旧权重重跑和原始记录分别列示。区间按文档配对重采样 10,000 次。新增生成样本在检索分析中曾出现，复核采用回顾性设计。词元重叠不能直接衡量事实正确性或证据是否充分。

## 如何查看

1. 阅读[实验复核与结论](project/WORKSHOP.md)，选择关心的比较。下载仓库后，可用浏览器直接打开 `project/results/workshop/index.html` 切换图表，页面无需联网。
2. 从 [project/README.md](project/README.md) 的离线复算开始。仓库保留划分、配置、逐题排序、回答、分数及[文件校验清单](project/results/reproducibility/artifact_manifest.md)，无需先训练模型或申请 API 密钥。
3. 如果需要重新运行模型，按[昇腾运行说明](project/MODELARTS_STEPS.md)检查资源和依赖。含密钥的配置、原始 PDF、抽取全文、模型权重、向量缓存和个人填写表留在各自的受控环境中。
4. [双人盲审方案](project/HUMAN_REVIEW.md)记录了抽样和评分流程。本次未完成人工评审，论文中的答案质量比较使用自动指标。

## 课程材料与协作

论文[《长文档问答中段落选择与呈现顺序的相对贡献》](报告.pdf)提供 [XeLaTeX 源码](报告.tex)和 [Markdown 正文](报告草稿.md)。

[补充分析](analysis/README.md)报告第 4.5 节的证据段数分组、附录 A 的检索截断实验和附录 B 的评分阈值分析。安装 NumPy 后，在仓库根目录运行 `python3 -I -B analysis/report_supplement.py` 可复核表 3、表 A2 和表 B1。运行 `python3 -I -B analysis/metric_sensitivity.py` 可复核多参考精确匹配、页级标签和开发集训练曲线。两条命令均可离线运行，默认不修改文件。

论文沿用 [Rongsheng Wang’s Arxiv Template](https://github.com/Arxiv-Template/Arxiv-Template) 的 [mystyle.cls](mystyle.cls)，使用 11 磅 Letter 单栏版式。从仓库根目录编译时，请保留该类文件和 `figures/` 下的三张插图。使用含中文支持的完整 TeX Live，连续运行两次 XeLaTeX 以更新书签和交叉引用。

归档 PDF 的中文使用宋体（SimSun），西文使用模板的 XCharter。未安装宋体时，源码会依次尝试 Noto Serif CJK SC 和 Fandol 宋体。字体不同可能改变换行和分页。

```bash
xelatex -no-shell-escape -interaction=nonstopmode -halt-on-error 报告.tex
xelatex -no-shell-escape -interaction=nonstopmode -halt-on-error 报告.tex
```

## 课堂汇报

[蓝色简约汇报 PDF](pre/深度学习学术汇报_蓝色简约.pdf)沿用原模板，主讲 9 页，附录 6 页。张轩晨先讲第 1–4 页的研究问题、数据集和方法框架，潘雨萱接讲第 5–9 页的实验结果、结论及成员分工。预计用时 4 分 55 秒，含 5 秒交接。放映到第 9 页结束。

[双人提词卡 PDF](pre/汇报提词卡.pdf)可单面打印，每人一张。单独排练可使用[张轩晨的提词卡](pre/分人汇报/张轩晨_提词卡.pdf)和[潘雨萱的提词卡](pre/分人汇报/潘雨萱_提词卡.pdf)。另有[逐页讲稿与编译方法](pre/汇报方案.md)和 [Beamer 源码](pre/深度学习学术汇报_蓝色简约.tex)。

## 历史版本

[非技术说明](_archive/项目说明（非技术版）.md)及[课程主表](project/results/final_main_results.md)保留课程阶段的实验口径。历次修正及旧版运行说明见[归档索引](_archive/README.md)。

每次提交聚焦一个模块，实验变更同步记录配置、随机种子和结果。遵循数据集和模型的使用许可，不提交凭据和私人副本。
