# CiteFaith 项目工程目录

题目：公开证据监督驱动的长文档问答证据重排序：跨证据单位评测与答案传递分析
研究说明：`../报告草稿.md`；历史策划版本保存在 `../_archive/`。

## 快速复现

```bash
# 在仓库根目录运行
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r project/requirements.txt   # 环境依赖（版本为本机实测）
# 按下方步骤获取数据并进入 project/ 目录；评测口径见 configs/frozen_protocol.yaml
```

脚本用途索引见 [`scripts/README.md`](scripts/README.md)。

## 华为云硬件兼容性提醒

课程 homework7/8 提供的 ModelArts Notebook 是昇腾 NPU + MindSpore 环境；本项目的 `s16_train_formal.py` 和 `s17_eval_reranker.py` 当前基于 PyTorch Transformers，命令中的 `--device cuda` 只适用于 CUDA GPU。不要在课程 NPU 上直接运行该命令。

创建实例后先核验：

```bash
python -c "import mindspore as ms; print(ms.__version__)"
npu-smi info
python -c "import torch; print(torch.__version__)"
python -c "import torch_npu; print('torch_npu ok')"
```

如果只有 NPU 而没有可用的 `torch_npu`，需要先把训练脚本适配到 `torch_npu`/Ascend，或向老师申请 CUDA GPU 资源；不要自行混装不匹配的 PyTorch、CANN 和 `torch_npu` 版本。

## QASPER 官方数据获取

QASPER v0.3 原始包不随仓库分发。以下链接与 SHA-256 来自 [AllenAI 官方数据集页面](https://huggingface.co/datasets/allenai/qasper)。下载后先校验，再解压到运行顺序所用目录。

```bash
cd project
mkdir -p data/qasper_official/raw_train_dev data/qasper_official/raw_test
curl --fail --location --retry 3 https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-train-dev-v0.3.tgz -o /tmp/qasper-train-dev-v0.3.tgz
echo "a28fdf966db827bcee3d873107d6b6669864fb7ca8fbf73a192f5e39191bdb5a  /tmp/qasper-train-dev-v0.3.tgz" | sha256sum -c -
tar -xzf /tmp/qasper-train-dev-v0.3.tgz -C data/qasper_official/raw_train_dev
curl --fail --location --retry 3 https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-test-and-evaluator-v0.3.tgz -o /tmp/qasper-test-v0.3.tgz
echo "72a52a41193e2838b8074f80ac074b94f956b84886c36a61c58a7df4171bdd72  /tmp/qasper-test-v0.3.tgz" | sha256sum -c -
tar -xzf /tmp/qasper-test-v0.3.tgz -C data/qasper_official/raw_test
```

解压后确认以下文件存在：`data/qasper_official/raw_train_dev/qasper-train-v0.3.json`、`qasper-dev-v0.3.json` 和 `data/qasper_official/raw_test/qasper-test-v0.3.json`。

## 运行顺序（venv python -I，脚本与数据分离）

```bash
cd project
PY=../.venv/bin/python   # 仓库根目录创建的虚拟环境
W1=archive/week1_pilot/data # samples.json / doc_list.json（复用 pilot 已下载的 16 篇 PDF）

# 1 冻结划分（秒级）
$PY -I scripts/s1_freeze_splits.py $W1/samples.json data_splits $W1/selected20.json

# 2 下载全库 135 篇 PDF（archive/week1_pilot 的 16 篇复用，其余由官方 GitHub 文档清单补齐）
$PY -I scripts/s2_fetch_docs.py $W1/doc_list.json data/documents

# 3 逐页文本抽取
$PY -I scripts/s3_extract_all.py data/documents data/pages

# 4 审计层自动筛选（strict1；检查 ≥20 门槛并产出自动筛选清单；当前有效候选为 16，未通过门槛）
GOLD_BASE_MODE=strict1 $PY -I scripts/s4_autofilter_audit.py data_splits/audit_pool.json data/pages results/raw/audit_refresh

# 5 MMLongBench-Doc 训练对构造（strict1；文档隔离；当前实际 pilot 为 15 题/660 对）
GOLD_BASE_MODE=strict1 $PY -I scripts/s5_build_train_pairs.py $W1/samples.json data_splits \
      results/raw/audit_refresh/audit_candidates.json data/pages results/raw/audit_refresh

# 6 生成答案槽（qwen-plus，train split 专用，缓存续跑）
OPENAI_API_KEY=... OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1 \
$PY -I scripts/s6_gen_train_answers.py results/raw/gen_manifest.jsonl results/raw/gen_answers.jsonl

# 7 零样本 reranker 基线行（strict1；本地 CPU；需 transformers；模型已冻结为 MiniLM-L6）
# 当前最终口径输出：results/raw/zeroshot_current_mm/zeroshot_rerank.json
# 若机器无法联网，可将 RERANK_MODEL 指向本地 Hugging Face snapshot。
GOLD_BASE_MODE=strict1 $PY -I scripts/s7_zeroshot_rerank.py data_splits/eval_main80.json data/pages results/raw/zeroshot_current_mm

# 8 QASPER 官方证据版本：构造段落单位的 40 题开发切片（dev 20 / test 20）
$PY -I scripts/s11_prepare_qasper.py data/qasper_official/raw_train_dev/qasper-train-v0.3.json \
      data/qasper_official/raw_train_dev/qasper-dev-v0.3.json \
      data/qasper_official/raw_test/qasper-test-v0.3.json \
      data/qasper_pages data_splits/eval_qasper40.json results/raw/qasper_stats.json

# 9 在 QASPER 40 题开发切片上做协议核对（不是独立外部测试）
GOLD_BASE_MODE=strict1 $PY -I scripts/s7_zeroshot_rerank.py data_splits/eval_qasper40.json data/qasper_pages results/raw/zeroshot_current_qasper
# 该切片现在 strict_evidence=true，只使用官方 evidence 段落，不扩展邻段。
$PY -I scripts/s13_bootstrap_ci.py results/raw/zeroshot_current_qasper/zeroshot_rerank.json \
      results/raw/zeroshot_current_qasper/bootstrap_ci.json 2000

# 10 构造 QASPER train 的段落 evidence 对（已实测 2,097 题 / 40,630 对）
$PY -I scripts/s12_build_qasper_pairs.py data/qasper_official/raw_train_dev/qasper-train-v0.3.json \
      results/raw/qasper_train_pairs.jsonl results/raw/qasper_train_pairs_stats.json

# 11 QASPER train evidence 对的正式训练（ModelArts；本机只跑 smoke test）
# qasper_train_pairs.jsonl 保留 40,630 行官方 gold/none 对；
# s16 会按 question-document-page-label 去重，再展开可用的 gold/gen/none 槽，
# 当前预检得到 60,918 个实际训练样本。
GOLD_BASE_MODE=strict1 $PY -I scripts/s16_train_formal.py \
  --pairs results/raw/qasper_train_pairs.jsonl \
  --gen results/raw/gen_answers_train.jsonl \
  --manifest results/raw/gen_manifest_train.jsonl \
  --out models/qasper_supervised_v1 --source-filter qasper \
  --epochs 2 --max-length 512 --batch-size 32 --device cuda

# 11b 训练后分别评测两个数据源（指标不能合并）
GOLD_BASE_MODE=strict1 $PY -I scripts/s17_eval_reranker.py models/qasper_supervised_v1 \
  data_splits/eval_main80.json data/pages results/raw/qasper_model_mm_eval \
  --answers results/raw/gen_answers_eval.jsonl --device cuda
GOLD_BASE_MODE=strict1 $PY -I scripts/s17_eval_reranker.py models/qasper_supervised_v1 \
  data_splits/eval_qasper40.json data/qasper_pages results/raw/qasper_model_qasper_eval \
  --answers results/raw/gen_answers_eval.jsonl --device cuda

# 12 混合训练（已于 2026-11-28 在 ModelArts 完成；原始文件 40,630 QASPER + 660 MMLongBench；
# s16 展开为 61,908 个实际训练样本）
$PY -I scripts/s14_merge_pairs.py results/raw/mixed_train_pairs.jsonl \
      qasper=results/raw/qasper_train_pairs.jsonl \
      mmlongbench_doc=results/raw/train_pairs.jsonl
# 配置：configs/modelarts_mixed.yaml；不能把两个数据源的指标合并。
GOLD_BASE_MODE=strict1 $PY -I scripts/s16_train_formal.py \
  --pairs results/raw/mixed_train_pairs.jsonl \
  --gen results/raw/gen_answers_train.jsonl \
  --manifest results/raw/gen_manifest_train.jsonl \
  --out models/qasper_mmlongbench_mixed_v1 \
  --epochs 2 --max-length 512 --batch-size 32 --device cuda

# 已归档结果：results/raw/formal_mixed_mm_eval/reranker_eval.json
# MMLongBench test（strict1）finetuned_gen: Hit@1=0.479, MRR=0.585
# QASPER test finetuned_gen: Hit@1=0.500, MRR=0.599
# 两个数据源必须分开报告，不能合并 Hit@k。

# 13 Dense baseline 与 CI（本机推理，不需要 GPU）
GOLD_BASE_MODE=strict1 $PY -I scripts/s18_dense_rerank.py data_splits/eval_main80.json data/pages \
  results/raw/dense_mm_eval --device cpu
GOLD_BASE_MODE=strict1 $PY -I scripts/s18_dense_rerank.py data_splits/eval_qasper40.json data/qasper_pages \
  results/raw/dense_qasper_eval --device cpu
$PY -I scripts/s19_bootstrap_ci.py \
  results/raw/formal_mixed_mm_eval/reranker_eval.json \
  results/raw/formal_mixed_mm_eval/bootstrap_ci.json 2000 rrf
$PY -I scripts/s19_bootstrap_ci.py \
  results/raw/formal_mixed_qasper_eval/reranker_eval.json \
  results/raw/formal_mixed_qasper_eval/bootstrap_ci.json 2000 rrf
$PY -I scripts/s20_compare_eval_ci.py \
  results/raw/formal_qasper_mm_eval/reranker_eval.json \
  results/raw/formal_mixed_mm_eval/reranker_eval.json \
  results/raw/formal_mixed_vs_qasper_mm_ci.json 2000 finetuned_gen

# 13b 现代零样本 BGE reranker（BAAI/bge-reranker-v2-m3；不训练）
# 模型权重不入 Git；首次运行前下载到本地目录。
$PY -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='BAAI/bge-reranker-v2-m3', local_dir='models/bge-reranker-v2-m3')"
RERANK_MODEL=models/bge-reranker-v2-m3 GOLD_BASE_MODE=strict1 $PY -I scripts/s7_zeroshot_rerank.py \
      data_splits/eval_main80.json data/pages results/raw/bge_reranker_mm
$PY -I scripts/s19_bootstrap_ci.py \
      results/raw/bge_reranker_mm/zeroshot_rerank.json \
      results/raw/bge_reranker_mm/bootstrap_ci.json 2000 rrf
$PY -I scripts/s29_eval_expanded_zeroshot.py \
      data_splits/eval_qasper_test1241.json data/qasper_pages \
      results/raw/bge_reranker_qasper_test1241 \
      --model models/bge-reranker-v2-m3 --device cpu
$PY -I scripts/s19_bootstrap_ci.py \
      results/raw/bge_reranker_qasper_test1241/expanded_zeroshot_rerank.json \
      results/raw/bge_reranker_qasper_test1241/bootstrap_ci.json 2000 rrf
# 已归档结果：MMLongBench test Hit@1/5/MRR=0.479/0.750/0.592；
# QASPER expanded Hit@1/5/MRR=0.3658/0.7228/0.5168。

# 13 表格转换（评测 CSV 全部由此生成 LaTeX，禁止手敲数字）
$PY -I scripts/s9_csv_to_latex.py results/tables/main.csv results/tables/main.tex --bold-max

# 14 QASPER 官方 test 扩展评测（独立于 40 题开发切片）
$PY -I scripts/s21_build_qasper_test_eval.py \
  data/qasper_official/raw_test/qasper-test-v0.3.json data/qasper_pages \
  data_splits/eval_qasper_test1241.json
GOLD_BASE_MODE=strict1 $PY -I scripts/s22_eval_expanded_reranker.py \
  models/qasper_mmlongbench_mixed_v1/epoch2.pt \
  data_splits/eval_qasper_test1241.json data/qasper_pages \
  results/raw/formal_mixed_qasper_test1241_eval --device cuda
$PY -I scripts/s19_bootstrap_ci.py \
  results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json \
  results/raw/formal_mixed_qasper_test1241_eval/bootstrap_ci.json 2000 rrf
# 扩展评测使用 [NO_ANSWER] evidence-only slot；生成答案槽仍只在固定主实验中报告。

# 15 A2/A3/A6 低成本消融（已完成 pilot；API key 只走环境变量）
OPENAI_API_KEY=... OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1 \
OPENAI_MODEL=qwen-flash $PY -I scripts/s23_run_a2_a3_a6.py \
  archive/week1_pilot/results/worlds archive/week1_pilot/results/llm \
  results/raw/audit_refresh/audit_candidates.json results/raw/ablation_a2_a3_a6
python3 scripts/s45_audit_a3_world_validity.py
# A2 使用 audit_refresh 的完整 53 题池检查答案串重复代理覆盖率；strict1 下当前 24/53 被自动标记为重复代理，另有 16 个自动筛得的低冗余候选（未完成人工语义复核，且未达到 20 题指标门槛）。
# A3 复用已缓存的 qwen-plus pilot 输出，s45 会审计实际输入变化并刷新汇总；A6 在相同四种上下文上比较基础/加严拒答提示。
# 结果：results/raw/ablation_a2_a3_a6/ablation_results.json

# 16 自动误差分析（不新增人工标注）
$PY -I scripts/s24_error_analysis.py
# 结果：results/error_analysis/error_analysis.md、error_analysis.json、error_cases.csv

# 17 自动生成最终证据定位主表（点估计 + 95% bootstrap CI）
$PY -I scripts/s25_build_final_results.py
# 结果：results/final_main_results.csv、results/final_main_results.md
# 当前机器无法访问 Hugging Face 时，不把旧的零样本 Cross-Encoder 结果混入 n=48 主表。

# 17a 冻结后追加的 Qwen3-Reranker-8B 成对零样本基线（不参与训练或模型选择）
# 运行 s47 前请通过安全方式导出 IAH_BASE_URL 与 IAH_API_KEY；脚本只读环境变量。
# 不要把 key 写入命令、配置文件或仓库。
$PY -I scripts/s47_rerank_qwen3.py \
  data_splits/eval_main80.json data/pages results/raw/qwen3_reranker_mm \
  --model Qwen3-Reranker-8B --splits test
$PY -I scripts/s19_bootstrap_ci.py \
  results/raw/qwen3_reranker_mm/expanded_zeroshot_rerank.json \
  results/raw/qwen3_reranker_mm/bootstrap_ci.json 2000 rrf
$PY -I scripts/s47_rerank_qwen3.py \
  data_splits/eval_qasper_test1241.json data/qasper_pages \
  results/raw/qwen3_reranker_qasper_test1241 \
  --model Qwen3-Reranker-8B --splits test
$PY -I scripts/s19_bootstrap_ci.py \
  results/raw/qwen3_reranker_qasper_test1241/expanded_zeroshot_rerank.json \
  results/raw/qwen3_reranker_qasper_test1241/bootstrap_ci.json 2000 rrf
# 对照 Mixed 的逐题差异：结果在 results/raw/qwen3_vs_mixed_q1241_ci.json。
# Qwen3 是成对 query-document 重排；真正把候选列表整体交给 LLM 的 listwise 实验仍未完成。
$PY -I scripts/s30_compare_methods_ci.py \
  results/raw/qwen3_reranker_qasper_test1241/expanded_zeroshot_rerank.json zs_none \
  results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json finetuned_none \
  results/raw/qwen3_vs_mixed_q1241_ci.json 2000
$PY -I scripts/s25_build_final_results.py
# 重新生成包含 Qwen3 行的 results/final_main_results.csv 和 .md。

# 18 长文档截断风险附加实验（不改冻结主表）
GOLD_BASE_MODE=strict1 $PY -I scripts/s26_eval_sliding_window.py \
  models/formal_mixed/epoch2.pt models/msmarco_pilot \
  data_splits/eval_main80.json data/pages \
  results/raw/formal_mixed_mm_eval/reranker_eval.json \
  results/raw/sliding_window_mm_eval_strict1 --device cpu
$PY -I scripts/s27_bootstrap_sliding_ci.py \
  results/raw/sliding_window_mm_eval_strict1/sliding_window_eval.json \
  results/raw/sliding_window_mm_eval_strict1/bootstrap_ci.json 2000

# 19 不可回答题风险诊断（API key 只注入当前进程，不写入仓库）
OPENAI_API_KEY=... OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1 \
GOLD_BASE_MODE=strict1 OPENAI_MODEL=qwen-flash $PY -I scripts/s28_eval_unanswerable_risk.py \
  data_splits/eval_unans40.json data/pages results/raw/unanswerable_risk --workers 4
# 结果：results/raw/unanswerable_risk/unanswerable_risk.md/json；当前 28 个可运行题为字面拒答 0、实质弃答 14、具体非拒答输出 12、空/无效输出 2。具体输出未逐题核验事实支持，不等同于已确认的无依据答案。

# 20 零样本 Cross-Encoder 在 QASPER 官方 test 1,241 题上的扩展对照
GOLD_BASE_MODE=strict1 $PY -I scripts/s29_eval_expanded_zeroshot.py \
  data_splits/eval_qasper_test1241.json data/qasper_pages \
  results/raw/zeroshot_current_qasper_test1241 --model /path/to/local/ms-marco-MiniLM-L6-v2
$PY -I scripts/s19_bootstrap_ci.py \
  results/raw/zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json \
  results/raw/zeroshot_current_qasper_test1241/bootstrap_ci.json 2000 rrf
# 当前结果：Zero-shot Hit@1/5/MRR=0.3312/0.6930/0.4872。

# 21 混合模型相对零样本的配对 CI
$PY -I scripts/s30_compare_methods_ci.py \
  results/raw/zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json zs_none \
  results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json finetuned_none \
  results/raw/formal_mixed_qasper_test1241_eval/mixed_vs_zeroshot_ci.json 2000

# 22 独立复核：复核原 21 行主表快照；不含后续追加的 Qwen3 行（只读，不改任何结果）
$PY -I scripts/zhang_audit_main_results.py --n-boot 2000
# 结果：results/review/main_results_crosscheck.{md,json}；中间表格在 results/tables/（不入库）

# 23 独立复核：QASPER 官方 test 扩展集的筛选重建与文档隔离（需要 data/qasper_official/raw_*）
$PY -I scripts/zhang_audit_expanded_qasper.py --n-boot 2000
# 结果：results/review/expanded_qasper_audit.{md,json}

# 24 独立复核：A2/A3/A6、滑窗、不可回答题、训练计数、文档长度分层、金标敏感性、Evidence Court
# （dual 口径的结果文件已不在工作区，脚本从 git 历史的 cbfc2b7 读取，可用 --dual-ref 指定）
$PY -I scripts/zhang_audit_diagnostics.py --n-boot 2000
# 结果：results/review/diagnostics_crosscheck.{md,json}

# 25 人工案例核查单（从冻结结果里抽出需要人工看的题；脚本不做任何判断）
$PY -I scripts/zhang_build_case_pack.py
# 结果：results/review/case_check_zhang.md
# 第 22–25 步只读实验输出，结论与待改之处见 results/review/report_errata.md。

# 26 可选扩展：华为云 GPU 本地 LLM listwise rerank（不改冻结主表）
# 每题将 RRF Top-20 候选以随机化顺序交给本地 Qwen，一次性返回完整页码排序。
# 该模式不需要阿里云 API；模型首次运行时从 Hugging Face 下载并缓存到云盘。
# 先在 MMLongBench 的 65 个可运行题（dev17 + test48）上试跑；脚本支持断点续跑。
$PY -I scripts/s34_eval_llm_listwise.py \
  data_splits/eval_main80.json data/pages results/raw/llm_listwise_mm \
  --backend local --local-model Qwen/Qwen2.5-7B-Instruct \
  --answer-slot none --device cuda --workers 1
$PY -I scripts/s19_bootstrap_ci.py \
  results/raw/llm_listwise_mm/llm_listwise_rerank.json \
  results/raw/llm_listwise_mm/bootstrap_ci.json 2000 rrf
# ModelArts 镜像若缺少依赖，先安装：pip install -U transformers accelerate sentencepiece
# 如需评测生成答案槽，增加：--answer-slot gen --answers results/raw/gen_answers_eval.jsonl
# 结果仅作为额外 baseline；只有完成实际运行、解析率检查和 CI 后才写入报告。

# 27 端到端答案质量评测（固定切片缓存已归档；不改冻结证据定位主表）
# 报告表 4 的准确输入已纳入版本控制，按当前评分规则重新计算可复核：
$PY -I scripts/s36_score_answer_quality.py \
  results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl \
  results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl \
  /tmp/aq_fixed_kimi_rescored
# 该重算不调用生成 API。历史原始缓存有 544 个请求；当前评分输出按 qid 去重后有效 441 条。
# 如要另做新一轮生成，才需重新构建 manifest 并运行以下可选 API 流程；不能覆盖上面的报告缓存。
$PY -I scripts/s35_build_answerquality_manifest.py results/raw
OPENAI_API_KEY=... OPENAI_BASE_URL=https://你的华为云兼容接口/v1 \
$PY -I scripts/s6b_gen_answers_concurrent.py \
  results/raw/aq_manifest.jsonl results/raw/aq_answers.jsonl 4
$PY -I scripts/s36_score_answer_quality.py \
  results/raw/aq_manifest.jsonl results/raw/aq_answers.jsonl results/tables
# 输出：results/tables/answer_quality.{md,csv}；API 只通过环境变量注入，不写入仓库。
# 已入报告的固定表使用 kimi-k3.1-pro、temperature=0，MMLongBench test 48 题 + QASPER development-slice test 20 题；后者只作开发阶段描述性结果。
# 固定报告表使用的精确 manifest、缓存输出、评分结果与 SHA-256 见 results/reproducibility/aq_fixed_kimi/。

# 28 QASPER 端到端扩展评测（固定种子 200 题；已完成）
# 该扩展与固定 20 题表分开报告，不替换冻结的证据定位主表。
$PY -I scripts/s37_build_answerquality_expanded_manifest.py \
  results/raw/aq_expanded_200 --n 200 --seed 20261214
# 已生成 200 道配对题 × 5 个配置（BM25、RRF、zero-shot CE、mixed、direct）= 1,000 条请求。
# 正式结果使用华为云 ModelArts 昇腾 910B3 上的 Qwen2.5-7B-Instruct，bf16、贪心解码。
# 在云端执行：
$PY -I scripts/s40_gen_local_qwen_npu.py \
  results/raw/aq_expanded_200/aq_manifest_expanded.jsonl \
  results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl \
  <QWEN_MODEL_DIR> 8
$PY -I scripts/s36_score_answer_quality.py \
  results/raw/aq_expanded_200/aq_manifest_expanded.jsonl \
  results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl \
  results/tables/answer_quality_expanded
$PY -I scripts/s38_answer_retrieval_linkage.py \
  results/raw/aq_expanded_200/aq_manifest_expanded.jsonl \
  results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl \
  results/tables/answer_retrieval_linkage_expanded.md
# 当前结果：998/1,000 条有效，配置级覆盖率为 0.990–1.000；失败记录计入分母。
# 生成缓存可能包含重试产生的重复 qid，评分脚本按 qid 保留最后一条记录。
# 绝对答案指标按点估计描述；混合模型与基线的全请求配对差附论文聚类区间。区间包含 0，不宣称答案质量改善；条件比例不作因果解释。

# 29 重跑报告中的推理成本微基准（本机 CPU，100 个真实问句—段落对）
$PY -I scripts/s42_benchmark_inference_cost.py \
  results/raw/aq_expanded_200/aq_manifest_expanded.jsonl \
  models/formal_mixed/epoch2.pt results/raw/inference_cost_cpu.json \
  --pairs 100 --batch-size 16 --repeats 10 --threads 4
# 比较零样本与微调 MiniLM 的参数量及 CPU 重排序延迟；同时统计 200 题清单中
# 各生成配置的上下文字符数。字符数是输入规模代理，不等同于 tokenizer token 数。
```

# 30 冻结后 Qwen3-Reranker-8B 端到端补充比较
# 结果单独报告，不替换原五配置主表；200 道题保持不变，BM25/Mixed 在同一推理栈重跑。
$PY -I scripts/s49_build_answerquality_modern_e2e_manifest.py --config qwen3_reranker
$PY -I scripts/s52_build_qwen3_matched_controls.py
# ModelArts 使用 CANN 8.3.RC1、PyTorch 2.1.0、torch-npu 2.1.0.post17、Transformers 4.51.3。
# 权重固定为 Qwen/Qwen2.5-7B-Instruct revision a09a35458c702b33eeacc393d103063234e8bc28。
# 在 ModelArts 上分别对下列两个清单运行 s40，输出路径必须使用新文件名：
$PY -I scripts/s40_gen_local_qwen_npu.py \
  results/raw/aq_expanded_200_qwen3_e2e/aq_manifest_qwen3_e2e.jsonl \
  results/raw/aq_expanded_200_qwen3_e2e/aqx_answers_qwen3_qwen7b.jsonl \
  <QWEN_MODEL_DIR> 8
$PY -I scripts/s40_gen_local_qwen_npu.py \
  results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aq_manifest_matched_controls.jsonl \
  results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aqx_answers_controls_qwen7b.jsonl \
  <QWEN_MODEL_DIR> 8
# 将 200 条 Qwen3 与 400 条同栈 BM25/Mixed 输出放回仓库相应目录后，合并并评分：
$PY -I scripts/s50_merge_qwen3_e2e_addon.py
$PY -I scripts/s36_score_answer_quality.py \
  results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl \
  results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl \
  results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_quality
$PY -I scripts/s38_answer_retrieval_linkage.py \
  results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl \
  results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl \
  results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_retrieval_linkage.md
$PY -I scripts/s51_qwen3_e2e_paired_analysis.py \
  results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl \
  results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl \
  results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/qwen3_paired
# 600/600 条有效；Qwen3 Hit@5 比 BM25 高 +0.210，但答案宽松命中差 +0.005、95% CI [−0.036,+0.048]。
# Qwen3 相对 Mixed 的答案差 +0.020、95% CI [−0.005,+0.049]；两区间均含 0。详见报告 §4.2 表 5–6。

## 目录

- `scripts/` 全部实验脚本（自包含，`lib_cf.py` 为共享库）
- `configs/frozen_protocol.yaml` 冻结常数
- `data_splits/` 划分与审计清单（版本控制）
- `data/` 原始文档与逐页文本（不入库，README 记录取得方式）
- `results/raw|tables/` 原始输出与论文表格
- `results/final_main_results.csv|md` 自动生成的证据定位主表（含 CI）
- `results/error_analysis/` 自动误差分类、分层统计和案例 CSV
- `results/raw/sliding_window_mm_eval_strict1/` 长文档滑窗附加实验（当前 strict1 主口径）
- `results/raw/sliding_window_mm_eval/` 旧 dual 口径滑窗结果（历史敏感性，仅供对照）
- `results/raw/sliding_window_mm_zero/` 零样本滑窗对照（用于判断滑窗是否为通用收益）
- `results/raw/unanswerable_risk/` 不可回答题风险诊断
- `results/raw/zeroshot_current_qasper_test1241/` QASPER 扩展零样本对照
- `results/raw/bge_reranker_mm/` BGE-Reranker-v2-m3 的 MMLongBench 零样本结果与 CI
- `results/raw/bge_reranker_qasper_test1241/` BGE-Reranker-v2-m3 的 QASPER 扩展结果与 CI
- `results/raw/qwen3_reranker_mm/` Qwen3-Reranker-8B 的 MMLongBench strict1 成对零样本结果与 CI（n=48）
- `results/raw/qwen3_reranker_qasper_test1241/` Qwen3-Reranker-8B 的 QASPER 官方 test 成对零样本结果与 CI（n=1,241）
- `results/raw/qwen3_vs_mixed_q1241_ci.json` Qwen3 与 Mixed 的 QASPER 配对 bootstrap 比较
- `results/raw/llm_listwise_mm/` LLM listwise rerank 扩展实验（运行后生成，不进入冻结主表）
- `results/raw/aq_expanded_200/` 固定种子 QASPER 端到端扩展评测清单与生成缓存
- `results/raw/aq_expanded_200_qwen3_e2e/` 冻结后 Qwen3 端到端补充评测；同栈 BM25/Mixed 对照共 600 条、全部有效，含逐题配对区间和模型运行信息
- `results/reproducibility/aq_fixed_kimi/` 固定表 kimi-k3.1-pro 答案评测的版本化输入、修正评分结果与复现说明
- `results/tables/answer_quality_expanded/` 扩展答案质量表（Qwen2.5-7B-Instruct，998/1,000 有效）
- `results/tables/answer_retrieval_linkage_expanded.*` 检索命中与答案质量的逐题配对分析
- `results/review/` 独立复核报告、勘误清单、文献核对与案例核查单（第 22–25 步 `zhang_*` 脚本的输出）；`results/tables/` 是这些脚本的中间表格，不入库
- `models/` reranker checkpoint 与训练日志（ModelArts 侧产出后回传）
- `archive/week1_pilot/` 前期 19 题自动 pilot 及四种证据条件，仅用于诊断复现和离线展示

## 证据干预案例文件（可选）

主实验不要求完成 20 题人工标注，也不把人工复核作为训练或主指标的前置条件。下面文件是前期 pilot 的历史任务包；如果时间允许，可从中挑选不超过 5 个案例用于答辩展示和定性说明：

- `results/raw/review_assignments.csv`：历史 20 题分工表；
- `results/raw/review_task_pan.xlsx` 与 `review_task_zhang.xlsx`：前期 pilot 任务文件，可选抽查时参考；
- `results/raw/review_task_pan.csv` 与 `review_task_zhang.csv`：对应的程序可读任务清单。

如果进行可选抽查，只填写对应案例的黄色列；不要求合并 20 题，也不计算大规模一致性。自动证据干预的主结果由程序直接生成。

## 最新结果与复现边界

- Qwen3-Reranker-8B 是冻结后追加的成对零样本基线；除了证据定位结果，还在相同 200 题上完成了独立的端到端补充对照。其答案差区间包含 0，不能据此宣称答案质量提升。
- Qwen3-Embedding-8B 的 API 请求返回 HTTP 502，未形成可用检索结果；对应脚本 `scripts/s46_embed_qwen3.py` 为未运行的备用实现，不属于复现主线。
- 运行主线不需要该备用脚本，也不需要任何 API 密钥；密钥仅在调用相应在线服务时通过环境变量提供。

## 边界

- API key 只走环境变量，绝不写入任何文件；
- 运行时（审计与最终系统）答案槽一律用生成答案，金标只出现在 train split；
- TF-IDF 只保留为历史代理对照；正式 Dense baseline 已使用 `sentence-transformers/all-MiniLM-L6-v2` 完成（`s18_dense_rerank.py`，输入上限 256 个 token），结果表必须明确区分代理结果和正式 Dense 结果。
- LongDocURL 属于 MMLongBench 内的任务，且主要是页面图像，不是本项目默认的独立第二数据集；段落级训练与留出测试使用官方 QASPER evidence。
