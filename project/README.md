# CiteFaith 复现指南

先读[实验复核说明](WORKSHOP.md)了解各个对照回答的问题。这里的所有命令都从 `project/` 运行。推荐先在云端独立副本复算已有结果，确认环境后再决定是否需要重新训练。

| 要验证的内容 | 需要的输入 | 从哪里开始 |
|---|---|---|
| 文件和汇总数字 | 仓库公开结果、划分和轻量 Python 依赖 | 第一节 |
| 原始回答的官方评分 | 再加 QASPER v0.3 测试包 | 第二节 |
| 原文、训练对和阅读器请求 | 再加训练包、PDF 或已校验文本，以及扫描件 OCR | 第三节 |
| 模型权重与从头重跑 | 对应模型、兼容的昇腾环境和足够磁盘 | [昇腾步骤](MODELARTS_STEPS.md) |
| 人工复核 | 独立评审和工作表 | [盲审操作](HUMAN_REVIEW.md) |

## 如何核对课程版发现的问题

| 问题 | 这次的处理 | 可核对的记录 |
|---|---|---|
| 页码和训练文档重合 | 按问题与页面去重，直接读取标注页，排除主评测、不可答、先导和选中审计文档 | [旧标签](results/workshop/data/historical_labels.json)、[新标签](results/workshop/data/strict_labels.json) |
| 训练和推理的句段编号不一致 | 共享编码函数，保留分词器返回的全部字段。旧权重重跑和新训练分开报告 | [编码](scripts/reranker_core.py)、[训练测试](tests/test_workshop_training.py) |
| 训练清单与答案槽缺失 | 训练前核验输入哈希、预期行数、答案槽和设备。请求生成答案槽时，缺少匹配回答会报错 | [训练入口](scripts/workshop_train.py)、[训练记录](results/workshop/retrieval/training/) |
| 拒答计为作答，包含关系计为精确命中 | 使用统一的作答定义和规范化 EM。原混合模型 157 题命中，137 题作答，46 题有可见参考字符串，其中 8 题 EM 命中 | [可见性复算](results/raw/aq_expanded_200/answer_sentence_visibility.md) |
| 证据替换后检查了错误字段 | 对比实际输入，用原金标检查替换前可见、替换后消失。19 题中 7 题改变了输入，3 题通过字面筛查 | [输入检查](results/raw/ablation_a2_a3_a6/s51_replacement_gate.md)、[边界测试](tests/test_visibility_audit.py) |
| 项目清单依赖本地文件 | 分开核验可分发文件和本地存档。用干净副本检查依赖和相对路径 | [发布清单](results/reproducibility/artifact_manifest.md)、[历史输入](configs/historical_inputs.json) |

课程版的原始生成和排序记录保留。表中两份重新计算的诊断表沿用原路径，需看修订前的输出时从提交 `b7683e8` 提取。新训练、推理和汇总输出统一放在 `results/workshop/`。

## 一、在干净副本上离线复算

如果只有 Python 3.9 至 3.11，先运行下面两条命令。它们只使用标准库。第一条检查发布文件，第二条从日志核对 12 次训练的种子和更新量，从原始生成记录核对分配、失败与用量，检查两种阅读器是否使用相同问题、是否排除了旧实验论文，并核实主表均值及离线页面的本地链接。

```bash
python -I scripts/zhang_build_artifact_manifest.py --check
python -I tests/test_workshop_release.py
```

### 完整统计复算

在云端先看可运行线程数、总线程数、负载和 CPU 配额。`/proc/loadavg` 第四项形如 `4/3270`，在容器里可能展示整个宿主机。不要仅根据 `nproc` 判定可用额度。以下示例把统计依赖限制为单线程。已有环境可以跳过创建步骤。

```bash
cat /proc/loadavg
grep Cpus_allowed_list /proc/self/status
cat /sys/fs/cgroup/cpu.max 2>/dev/null || cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export RAYON_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
python3.11 -m venv ../.venv
source ../.venv/bin/activate
python -m pip install -r requirements-replay.txt
python -I scripts/zhang_build_artifact_manifest.py --check
python -I scripts/workshop_verify.py
```

清单检查按实际文件字节校验 SHA-256，覆盖脚本、配置、划分、测试和发布结果。`workshop_verify.py` 核对请求、逐题分数、候选排列、训练记录、样本量与盲审抽样，临时重算统计表并与发布版逐字节比较。脚本会在导入数值库前显示可读取的主机负载和线程数，将常用数值库限制为单线程。两条检查命令均无需模型、网络或 API 密钥。首次安装依赖需要包源或离线安装包。

- `--sections retrieval controls answers human` 可只复核主检索、候选对照、Qwen 历史与新增评测及抽样表。可选项见 `--help`。
- `python -I -m unittest discover -s tests` 运行单元和回归测试。轻量环境会明确跳过需要导入训练模块的 9 项测试。安装兼容的 PyTorch 后可覆盖这些测试，使用小张量，无需下载模型。默认验证不会自动更新清单。
- `python -I scripts/zhang_build_artifact_manifest.py --check-local` 还会检查旧版忽略文件，适用于保留了旧训练缓存的工作区。干净副本只需 `--check`。
- 数值文件按生成环境校验。若使用不同的 NumPy 或数学库产生尾数差异，应查看具体文件和版本，避免直接改写发布版。结果目录无 Git 元数据时也能验证。

### 复算包

只有在当前文件与清单相符时，以下命令才会把清单内的源码、说明、复核所需的划分和结果以及清单本身打包。解压后进入 `project/`，先做标准库检查，再按需执行完整统计复算。复算包不含模型、PDF、向量缓存、个人填写表或环境凭据。历史记录保留了原有文件名和贡献者信息。对外分发前需另查匿名要求及数据许可。

```bash
python -I scripts/zhang_build_artifact_manifest.py --bundle work/workshop/CiteFaith-replay.zip
```

为保护已经核过的版本，指定的 ZIP 路径如已存在，请改用新文件名。打包程序会检查常见密钥格式，只允许两份内容未改变的历史空白 Excel 模板，新的双人盲评仅包含抽样设计。复算包包含的历史文档可能引用仓库外的原材料。离线核验本身只需要包内文件和 `requirements-replay.txt` 对应的依赖。

## 二、从原始回答重新评分

```bash
python -I scripts/workshop_data.py --fetch --test-only
python -I scripts/workshop_verify.py --official
```

下载器固定官方压缩包、测试 JSON 和评分器的校验值，只展开预期的普通文件。已有 `data/qasper_official/raw_test/` 时省略 `--fetch`。`--official` 用官方 `qasper_evaluator.py` 逐项重算包括旧 200 题在内的答案分数，并与评分器的整组输出交叉校验。

全部生成结果按原始请求编号连接。旧缓存同一编号的多次尝试按原流程取最后一条。新实验按问题和上下文内容去重，禁止重复、遗漏和额外编号，失败也保留在分母中。逐题向量中的 `null` 表示对应任务没有定义该指标。

### 新增生成量与失败记录

Mistral 等字符数对照在重启后完整重跑。表中只计入这次完整运行。前一次保留的 1,416 条输出另存于 `results/workshop/restart/`，仅用于[输出一致性检查](results/workshop/restart/metrics.md)。`python -I scripts/workshop_restart.py` 复算检查表，无需模型或官方测试包。

每道题在每个配置上记一次分配。在同一轮、同一个阅读器内，问题与完整上下文相同的请求只保留一条生成记录。不同轮次分别统计。旧 200 题的历史缓存、调试与中断重试不进入本表。

| 阅读器与实验 | 配置分配 | 生成记录 | 解析失败 | 未见结束符 | 输入词元 | 输出词元 |
|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5 · 六配置 | 3,942 | 3,887 | 27 | 0 | 2,984,286 | 61,448 |
| Mistral · 六配置 | 3,942 | 3,887 | 64 | 1 | 3,278,059 | 122,107 |
| Qwen2.5 · 同位置替换 | 621 | 621 | 1 | 1 | 360,422 | 10,056 |
| Mistral · 同位置替换 | 621 | 621 | 13 | 0 | 394,946 | 14,650 |
| Qwen2.5 · 新模型问答 | 5,736 | 4,047 | 17 | 0 | 3,269,068 | 60,203 |
| Qwen2.5 · 等字符数 | 2,628 | 2,590 | 18 | 1 | 1,762,660 | 39,940 |
| Mistral · 等字符数 | 2,628 | 2,590 | 31 | 0 | 1,936,981 | 70,705 |
| 合计 | 20,118 | 18,243 | 171 | 3 | 13,986,422 | 379,109 |

失败和未见结束符按生成记录计数，两列可能重合。评分时把解析失败映射回所有对应配置并给零分。输入含对话模板，不含批内填充。生成遇到结束符时，输出量计入第一个结束符。两种阅读器分词规则不同，词元数用于核对推理规模，不能直接换算成费用、吞吐率或独立样本数。

## 三、从原文重建输入

PDF 抽取使用 Python 3.11、PyMuPDF 2.1 和 MuPDF 1.28.6，版本记录见 [OCR 元数据](results/workshop/retrieval/ocr_provenance.json)。建议在单独的数据准备环境运行。`requirements.txt` 保留课程工作站依赖，昇腾镜像应按[云端配置](MODELARTS_STEPS.md)准备。

```bash
python -m pip install pymupdf==2.1
python -I scripts/workshop_data.py --fetch
python -I scripts/workshop_evidence.py
```

- `workshop_data.py` 校验 QASPER 官方训练、开发和测试包，逐份校验 MMLongBench-Doc 的 135 份 PDF 及其抽取文本。若已有 `data/pages/` 全部文件，可改用 `--verified-pages` 跳过 PDF 步骤，文本哈希仍须逐份一致。两种入口都重建冻结划分并核验训练文件。
- 在 aarch64 上对原 PDF 重新抽取时，134 份文本直接相同，`camry_ebrochure.pdf` 第二页的年份多出一个 ASCII 空格。[兼容记录](configs/page_compatibility_v1.json)只接受已核对的这一个版本。脚本核验 PDF、抽取前后两个 JSON 的摘要，将原始抽取保留在 `work/workshop/extraction_variants/`。没有已核对 PDF 的 `--verified-pages` 路径不会修改任何页文本。这个文档不在主评测或严格训练样本中。
- 旧的 `results/raw/train_pairs.jsonl` 不随 Git 发布。如果仍持有该文件，增加 `--historical results/raw/train_pairs.jsonl` 即可复核历史页级标签。新样本写入 `work/workshop/`，不会覆盖历史流。
- `workshop_evidence.py` 复核官方 1,451 题的证据映射，另生成 `work/workshop/later_reference.json`。1,241 题的主评测保持原样。
- 原始页码按 1 起算，进入索引时减 1。QASPER 段落编号直接使用。最短可检索文本为 50 个字符。缺失标注保留为未命中，禁止用参考答案所在页填补。

在数据准备机安装 Tesseract 5.3.4，并把 `TESSDATA_PREFIX` 指向包含 `eng.traineddata` 的实际目录。脚本按[OCR 配置](configs/ocr_sensitivity.json)检查语言包哈希，逐页识别整本没有可用原生文本的评测文档。原始文本保持不变。

```bash
python -I scripts/workshop_ocr.py --workers 1
python -I scripts/workshop_reader_inputs.py --rebuild
python -I scripts/workshop_verify.py --official --requests
```

`--requests` 从已发布的前五名和原文重建输入，逐项核对验证、等字符数对照、同位置替换及新训练模型的请求哈希，还会重建显式处理同分的候选。OCR 依赖环境不同可能导致文本变化，不能把不同 OCR 输出和旧排序混用。

## 四、稀疏和稠密候选

主结果始终通过 `results/workshop/retrieval/*_pool.json` 标识原始候选，排序输出绑定其哈希。`workshop_retrieval.py prepare` 默认把重建版本写到 `work/workshop/rebuilt_pool`。跨平台比较见[候选敏感性](results/workshop/portability/metrics.md)。

```bash
python -I scripts/workshop_retrieval.py prepare
python -I scripts/workshop_portability.py numpy126 --out work/workshop/check_pool
python -I scripts/workshop_portability.py stable --out work/workshop/check_pool
```

第二条命令要求 NumPy 1.26.4。第三条采用双精度余弦、显式舍入和同分次序。三条命令均需要原生页、OCR 和 QASPER 段落。主协议不会在重跑时静默换用新候选。

新增的 Qwen3 嵌入结果已发布。只有重新请求向量时才需要授权的 IAH 服务。脚本从环境读取 `IAH_API_KEY`，并校验 `IAH_BASE_URL`。输入为公开基准的检索文本和问题。绝不把密钥写入脚本或结果。部署没有公开具体权重修订，接口复跑可能随服务更新而变化。

```bash
python -I scripts/s46_embed_qwen3.py --batch 24 --out work/workshop/new_dense
python -I scripts/s46_embed_qwen3.py --offline --out work/workshop/cache_replay
```

第二条只读已有向量，需要首条命令生成的完整 `work/workshop/qwen3.sqlite`。缓存按服务地址、模型、维数和输入文本标识。跨机器转移时须使用完整数据库。发布结果可直接复算排序指标，无需分发向量。

相同向量在不同平台上与 BM25 融合后可能产生不同的前 20 名。有原缓存时，以下两条命令分别重建两种环境敏感性输入，以及在临时目录核对使用显式同分规则的排名。前者要求 NumPy 1.26.4。两条命令均不调用接口。

```bash
python -I scripts/workshop_portability.py dense --out work/workshop/check_pool
python -I scripts/workshop_verify.py --sections portability --vectors
```

## 五、数据来源与版本

- 论文问答来自 [QASPER](https://huggingface.co/datasets/allenai/qasper/blob/main/README.md)。原始压缩包及文件校验值见 [data_v1.json](configs/data_v1.json)。数据卡列出 CC BY 4.0。
- 页级问答来自 [MMLongBench-Doc](https://github.com/mayubo2333/MMLongBench-Doc/blob/main/README.md)。遵循原数据集的非商业研究许可和原文档权利要求。原 PDF、抽取全文、私有表格和模型权重均在分发范围外。
- 重排器和阅读器的修订标识见 [主协议](configs/workshop_v1.json)和[第二阅读器协议](configs/reader_replication_v1.json)。使用的模型包括 [MiniLM](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2)、[Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)、[Mistral-7B-Instruct-v0.3](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3) 和 [Qwen3-Embedding-8B](https://huggingface.co/Qwen/Qwen3-Embedding-8B)。
- 课程主表仍在 [final_main_results.md](results/final_main_results.md)。旧脚本索引、早期硬件路径和当时的配置见[归档](archive/course_20261218/README.md)。当前命令见[脚本索引](scripts/README.md)。
