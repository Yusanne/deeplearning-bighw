"""Check raw response repeatability on an interrupted run, without adding scores."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workshop_common import RESULTS, index, load, save, sha256, stream, write_text
from workshop_generate import parse

OUT = RESULTS / "restart"
RUN = RESULTS / "replication/budget"
PLAN = RESULTS / "answers/budget/design.json"
RUNTIME = ("python", "cann", "torch_npu")


def compare(prefix, complete, earlier, current):
    """Match the entire saved prefix in request order. Reject partial joins."""
    if (not 0 < len(prefix) < len(complete) or len(complete) != current["requests"]
            or list(prefix) != list(complete)[:len(prefix)]):
        raise ValueError("The backup must be an ordered prefix of a complete run")
    if (earlier.keys() != current.keys()
            or any(earlier[k] != current[k] for k in current if k not in RUNTIME)):
        raise ValueError("Model, request or decoding settings differ")
    widths = [r["prompt_tokens"] for r in complete.values()]
    if widths != sorted(widths, reverse=True) or min(widths) <= 0:
        raise ValueError("Expected longest prompts first")
    result = {"requests": len(prefix), "complete": len(complete),
              "runtime": {k: [earlier[k], current[k]] for k in RUNTIME},
              "min_tokens": widths[len(prefix)-1], "max_tokens": widths[0],
              "raw_changed": 0, "both_valid": 0, "answer_changed_when_valid": 0,
              "valid_to_failed": 0, "failed_to_valid": 0, "both_failed": 0}
    for key, old in prefix.items():
        new = complete[key]
        if old["prompt_tokens"] != new["prompt_tokens"]:
            raise ValueError("Prompt lengths differ for a shared request")
        for r in (old, new):
            answer, error = parse(r["raw"])
            if (r["gen_answer"], r["error"], r["failed"]) != (answer, error, bool(error)):
                raise ValueError("Inconsistent response parse")
        result["raw_changed"] += int(old["raw"] != new["raw"])
        if not old["failed"] and not new["failed"]:
            result["both_valid"] += 1
            result["answer_changed_when_valid"] += int(old["gen_answer"] != new["gen_answer"])
        elif old["failed"] and new["failed"]:
            result["both_failed"] += 1
        else:
            result["failed_to_valid" if old["failed"] else "valid_to_failed"] += 1
    return result


def render(r):
    versions = r["runtime"]
    lines = ["# 换环境后，相同请求能否得到相同输出", "",
             f"Mistral 等字符数实验保存了前一次运行的前 {r['requests']:,} 条输出。"
             f"后一次从头生成全部 {r['complete']:,} 条。只用后一次完整运行计算[回答得分](../budget/metrics.md)。"
             "本表单独核对两轮中相同请求的输出，不读取参考答案。", "",
             "| 环境 | 已保存的前缀 | 完整重跑 |", "|---|---|---|"]
    for key, label in zip(RUNTIME, ("Python", "CANN", "torch-npu")):
        a, b = versions[key]
        lines.append(f"| {label} | {a} | {b} |")
    lines += ["", "输入文件、模型文件和生成脚本的摘要相同，解码参数相同。"
              "逐项检查请求编号和顺序，每条输入的词元数均一致。", "",
              "| 比较项 | 请求数 |", "|---|---:|",
              f"| 保存的原始输出字符串变化 | {r['raw_changed']:,} |",
              f"| 两次均解析成功 | {r['both_valid']:,} |",
              f"| 其中解析后的回答字符串变化 | {r['answer_changed_when_valid']:,} |",
              f"| 解析成功转为失败 | {r['valid_to_failed']} |",
              f"| 解析失败转为成功 | {r['failed_to_valid']} |",
              f"| 两次均解析失败 | {r['both_failed']} |", "",
              f"生成器按输入词元数从长到短分批。前缀覆盖 {r['min_tokens']} 至 {r['max_tokens']} 词元的请求，"
              "无法代表全部问题。不同检索配置可能共用请求，计数按生成记录去重。"
              "字符串变化不等同于语义或事实正确性变化。软硬件环境和生成轮次一起改变，无法归因到单个因素。"]
    return "\n".join(lines) + "\n"


def summarize(out=OUT):
    files = [OUT / "saved_run.json", OUT / "saved_prefix.jsonl",
             RUN / "generation.json", RUN / "predictions.jsonl", PLAN]
    old, new = load(files[0]), load(files[2])
    if (new["requests_sha256"] != load(PLAN)["requests_sha256"]
            or new["requests"] != load(PLAN)["requests"]
            or any(sha256(Path("scripts") / k) != h for k, h in new["scripts"].items())):
        raise ValueError("Generation records differ from the published protocol")
    result = compare(index(stream(files[1])), index(stream(files[3])), old, new)
    result["inputs"] = {str(p): sha256(p) for p in files}
    save(out / "summary.json", result)
    write_text(out / "metrics.md", render(result))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    summarize(parser.parse_args().out)
