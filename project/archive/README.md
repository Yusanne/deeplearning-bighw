# 归档实验

`week1_pilot/` 是项目早期的 20 题证据干预 pilot，不是主训练数据集，也不参与主结果指标。

保留它的原因：

- A3 反事实门控和 A6 Prompt-Refusal 的 pilot 复现实验仍使用其中的四种证据条件；
- `app/` 离线展示可以直接读取其中的 `results/worlds/`；
- `data/doc_list.json`、`data/samples.json` 和抽取缓存可用于复现早期筛选过程。

正式训练、主评测和扩展 QASPER 结果统一在 `project/` 下维护。原根目录 `week1/` 已迁移至此处，没有删除内容。
