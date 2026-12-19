# 固定切片 Kimi 端到端答案评测归档

本目录保存报告表 4 所用的精确输入和按当前评分器重算的结果。它包含 48 道 MMLongBench test 题与 20 道 QASPER 开发切片 test 题、8 种检索配置的清单与缓存生成输出。生成器为 kimi-k3.1-pro，温度为 0。

旧的原始缓存曾放在 Git 忽略目录中；本归档将用于复核表 4 的输入纳入版本控制。评分时按 qid 去重并保留最后一次输出，与原生成流程的合并规则一致。答案缺失、失败、空输出和拒答均保留在请求分母中；宽松文本命中要求完整词或短语边界，数值判分保留小数精度，避免子串误命中。

## 重算

从 `project/` 目录运行：

```bash
python3 scripts/s36_score_answer_quality.py \
  results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl \
  results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl \
  /tmp/aq_fixed_kimi_rescored
```

该命令从 `data_splits/eval_main80.json` 与 `data_splits/eval_qasper40.json` 读取离线参考答案，不调用生成 API。输出应与本目录的 `answer_quality.md` 和 `answer_quality.csv` 一致。

## 文件摘要

| 文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `aq_manifest.jsonl` | 7,329,085 | `0498f13816a4469aa77275ea661e79f61ba2e58260472076d55d0dd9b06f2f3a` |
| `aq_answers_kimi_cached.jsonl` | 140,706 | `0be8a57151e3319bd38fe51d79c37e9f62970c87eec794954d6e63bebf3ba136` |
| `answer_quality.md` | 1,950 | `fee5125aa29a4ebc48c0c75a59f68a9d97738c61c017a9e465ff56a7a1dfd2f2` |
| `answer_quality.csv` | 1,364 | `b6ac6eb9b2cf10fe9303f866e3c3c84836cb538fdf82bfa89170deada16082b7` |

缓存文件只包含模型输出、请求标识及生成状态，不含 API 密钥。
