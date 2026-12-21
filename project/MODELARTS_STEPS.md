# 昇腾运行与资源约束

本轮模型实验使用独占的 ModelArts 容器工作目录。`project/` 为以下命令的起点。放置原始数据、模型缓存和重跑结果时，建议使用独立实验副本，另留一份只读发布结果供核对。课程阶段的 GPU 路径保存在[旧运行记录](archive/course_20261218/MODELARTS_STEPS_original.md)。

## 设备与线程

两套运行环境均为 aarch64、Ascend 910B3、64 GiB 显存、24 核容器 CPU 配额、PyTorch 2.1.0 和 Transformers 4.51.3。厂商驱动与 PyTorch 适配器需相互兼容。请使用对应的独立环境，避免在系统环境中直接升级。

| 用途 | Python | CANN | torch-npu | 版本记录 |
|---|---|---|---|---|
| 重排训练、检索和前六组阅读器生成 | 3.9.10 | 7.0.RC1 | 2.1.0.rc1 | [主环境](requirements-ascend.txt) |
| Mistral 的等字符数对照 | 3.11.10 | 8.3.RC1 | 2.1.0.post17 | [生成记录](results/workshop/replication/budget/generation.json) |

第二套环境中 tokenizers、huggingface-hub、safetensors、sentencepiece 和 NumPy 版本与第一套一致，Jinja2 为 3.1.6。前次运行未能取回全量结果。本轮从头生成全部 2,590 条，评分只取同一轮，未将中断的部分记录拼入。模型文件、输入文本和生成参数按摘要与协议核对。Mistral 等字符数对照内的配置使用同一环境。跨轮差异还包括运行库、批次与生成波动。

```bash
cat /proc/loadavg
grep Cpus_allowed_list /proc/self/status
cat /sys/fs/cgroup/cpu.max 2>/dev/null || cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us
npu-smi info
export OMP_NUM_THREADS=2 OMP_THREAD_LIMIT=4 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export RAYON_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
export TE_PARALLEL_COMPILER=2 MAX_COMPILE_CORE_NUMBER=2 GOLD_BASE_MODE=strict1
export HF_HOME="$PWD/work/hf"
mkdir -p work/workshop work/logs
```

`bash scripts/workshop_ascend.sh` 会打印主机负载与可运行线程，加工作目录锁，核对单卡健康和空闲状态，并按进程亲和性与容器 CPU 配额把任务限定在至多六个核上。一次只运行一个模型任务。设备未就绪、被占用、状态格式无法识别或检测到多卡时，入口会退出。

模型前向和反向计算使用 NPU。分词、调度、读写和少量不支持的辅助算子使用云端宿主 CPU。例如当前版本会提示 `aten::isin` 在 CPU 上运行。默认 OpenMP 两线程，BLAS 和分词器单线程，编译并发上限为二。厂商库另有后台线程。可在云端用 `npu-smi info` 查对应 PID，再检查 `/proc/<PID>/status` 的 `Threads` 和 `Cpus_allowed_list`。禁止将运行库的并行度设置当作进程的总线程数。

统计与校验任务另限单线程。选择一个属于 `Cpus_allowed_list` 的核，例如本次云端使用的核 12。在共享工作站仅做文件处理与轻量离线复算，先看可运行线程、平均负载和可用核，再用 `nice` 和 `taskset` 将复算绑定到一个核，所有数值库单线程。数据准备、重排训练和阅读器可以使用不同的隔离环境。模型命令使用当前激活的解释器，不携带忽略厂商 Python 路径的 `-I`。数据准备和离线核验命令的 `-I` 要求依赖已安装到对应的虚拟环境。

## 先准备文件

1. 按[复现指南](README.md)校验划分、页文本、OCR 和两份训练流。云端至少要有 `data/pages`、`data/qasper_pages`、`data/qasper_official/raw_test`、`work/workshop/ocr_pages`、`work/workshop/later_reference.json` 和 `work/workshop/*train_pairs.jsonl`。临时数据盘可能随实例释放。每完成一对训练应保存两轮权重、训练日志和必要的续训状态。
2. 保留发布的 `results/workshop/retrieval/*_pool.json` 与 `*_dense.json`。云端当前 NumPy 版本得到的候选顺序可能与历史环境不同。比较同一批模型时必须使用同一份候选。
3. 论文中的两个历史模型有独立权重，分别放在 `models/formal_qasper_only/epoch2.pt` 与 `models/formal_mixed/epoch2.pt`。模型权重不进 Git。缺少它们时可以复算已发布的排名、从已发布的前五名重建请求，也可只重跑新训练模型。旧标签流和生成答案未完整发布，无法保证从公开仓库恢复相同的历史权重。

在允许下载的云端环境预取模型。阅读器下载仅在需要重新生成时执行。生成脚本会核对所有已登记文件。

```bash
python - <<'PY'
import json
from pathlib import Path
from huggingface_hub import snapshot_download
spec = json.loads(Path("configs/workshop_v1.json").read_text())
snapshot_download(spec["model"], revision=spec["revision"], max_workers=2,
                  allow_patterns=["config.json", "model.safetensors", "tokenizer*.json",
                                  "special_tokens_map.json", "vocab.txt"])
PY
python scripts/workshop_fetch_reader.py configs/workshop_v1.json models/qwen work/workshop/qwen_files.json
python scripts/workshop_fetch_reader.py configs/reader_replication_v1.json models/mistral work/workshop/mistral_files.json
```

## 训练和检索

以下命令在实验副本运行，按顺序等待前一条完成。固定第二轮用于测试。两轮开发集分数只用于记录，不用来选种子或轮数。

```bash
bash scripts/workshop_ascend.sh train --preflight
bash scripts/workshop_ascend.sh train
bash scripts/workshop_ascend.sh rank
python scripts/workshop_tables.py
bash scripts/workshop_ascend.sh controls
python scripts/workshop_controls.py summarize
```

- 缺少历史权重时，用 `bash scripts/workshop_ascend.sh rank --models zero qasper_matched mixed_strict` 重排。发布的历史排名仍可参与离线汇总，无法在缺少旧权重时重新生成候选对照。
- `workshop_train.py` 检查数据、协议、模型修订、已完成权重和训练代码的哈希。重复执行会跳过已验证的完整训练。从 `last.pt` 续跑时还校验运行签名、优化器和随机状态。不同来源的检查点不得拼接。权重和优化器张量均以 CPU 可读取的格式写盘。
- 主训练的原始代码快照位于 `configs/provenance/`，后续增加训练时参考答案对照与 CPU 防护。旧代码哈希只用于核对已经完成的历史运行。
- 更改训练输入、推理设备或模型文件后应使用独立目录。NPU 上的舍入和非确定性内核可能使新训练权重与发布哈希不同。复算发布结果和从头训练是两类验证。

## 额外对照

```bash
python scripts/workshop_portability.py stable
python scripts/workshop_portability.py dense
bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable
bash scripts/workshop_ascend.sh controls --stable
python scripts/workshop_portability.py summarize
bash scripts/workshop_ascend.sh train --slot-study --preflight
bash scripts/workshop_ascend.sh train --slot-study
bash scripts/workshop_ascend.sh rank --slot-study
python scripts/workshop_slots.py
```

显式同分规则使用独立候选与输出目录。`dense` 步骤需要单独的完整向量缓存和 NumPy 1.26.4，缺少缓存时可以复用发布的向量排名。第二组对照在同样的混合训练样本上改变参考答案是否对模型可见。它检查每个种子两侧的批次顺序、填充宽度和问题分配哈希。推理时均为 `[NO_ANSWER]`。

## 阅读器推理

在准备好原文和排序后运行。`--rebuild` 直接从已发布的排序恢复 657 题的六种输入。若要复核原混合模型的交叉顺序，可在独立目录执行 `bash scripts/workshop_ascend.sh inputs --out work/workshop/reordered --requests work/workshop/reordered.jsonl` 并比较哈希。

```bash
python scripts/workshop_reader_inputs.py --rebuild
python scripts/workshop_intervention.py prepare
python scripts/workshop_trained_reader.py prepare
python scripts/workshop_budget.py prepare
```

下面的例子把生成结果写到独立目录。`CANN_VERSION` 要与实际安装版本相符。每次提交标签隔离的清单，只包含内容编号、问题和上下文。脚本对原生对话模板只添加一次特殊词元。模型输出按原样保存，解析失败不按分数重试。

```bash
export CANN_VERSION=7.0.RC1
for group in validation intervention trained budget
do
    bash scripts/workshop_ascend.sh generate "work/workshop/$group.jsonl" models/qwen \
        work/workshop/qwen_files.json "work/workshop/generated/answers/$group" \
        --cann "$CANN_VERSION" --min-width 1024 --fill-last-batch
done
for group in intervention validation
do
    bash scripts/workshop_ascend.sh generate "work/workshop/$group.jsonl" models/mistral \
        work/workshop/mistral_files.json "work/workshop/generated/replication/$group" \
        --cann "$CANN_VERSION" --min-width 1024 --fill-last-batch
done
```

要与已保存的 Mistral 等字符数运行环境对应，在上表的第二套环境使用相同模型文件和 `budget.jsonl`，再单独执行以下命令。

```bash
bash scripts/workshop_ascend.sh generate work/workshop/budget.jsonl models/mistral \
    work/workshop/mistral_files.json work/workshop/generated/replication/budget \
    --cann 8.3.RC1 --min-width 1024 --fill-last-batch
```

Qwen 首轮验证和替换实验分别在 3,880 和 608 条结果后遇到末批算子错误。新增 `--continue-from` 仅接受匹配的原版未完成输出。在原始文件保持不变的情况下，将末尾短输入左填充并补齐批量，丢弃额外填充行，只新增 7 条和 13 条。`generation.json` 中的 `prefix` 记录原始文件哈希和行数。复核时会重新计算前缀摘要。示例从第一批起使用补齐策略，输出可能存在硬件与批次差异。

### 连接中断后如何恢复

1. 重连后先运行 `npu-smi info`，核对进程编号、输出目录和最新批次日志。若原进程仍在写入，继续观察。单条较长的生成可能使整批耗时超过一分钟。
2. 确认进程已退出后，将本轮请求文件、模型文件摘要、`generation.json` 和 `predictions.jsonl` 一起备份到持久存储。检查输出能逐行读成 JSON。文件末行若不完整，保留原文件，在单独目录核对已完整写入的行。
3. 同版程序恢复时，使用原有参数、原请求文件和原输出目录重新执行该组的 `generate` 命令。程序核对模型文件、请求哈希和生成设置，按请求编号跳过已保存的输出。以前解析失败的记录也会保留。`--continue-from` 只适用于上面记载的旧版迁移。
4. 如果临时盘已经释放，先根据持久副本确认哪些组已完成。可以用已发布的排序及核过哈希的原文单独重建请求。以等字符数实验为例，`workshop_budget.py prepare` 应生成 2,590 个不同请求，摘要须与 `results/workshop/answers/budget/design.json` 的 `requests_sha256` 一致。只补缺少的实验组，记录新运行的环境。

### 重新评分

在独立实验副本中，将每组输出的 `predictions.jsonl` 和 `generation.json` 放入 `results/workshop/answers/<组名>/` 或 `results/workshop/replication/<组名>/`，保留对应的 `design.json` 与 `assignments.jsonl`。第二阅读器与第一阅读器共用分配表。发布副本只运行验证命令，避免混用旧分数和新生成结果。

```bash
python scripts/workshop_answers.py --score
python scripts/workshop_intervention.py score
python scripts/workshop_replication.py --score
python scripts/workshop_trained_reader.py score
python scripts/workshop_budget.py score
python scripts/workshop_restart.py
python scripts/workshop_human.py sample
python scripts/workshop_sensitivity.py
python scripts/workshop_dashboard.py
python scripts/workshop_verify.py --official --requests --weights
```

## 复算与保护

发布版可用 `python -I scripts/zhang_build_artifact_manifest.py --check` 核对。若进行了新的独立实验，先比较每组差异并保留原清单，再在新副本运行不带 `--check` 的清单构造器。检查失败时不能通过重写发布版清单来消除差异。
