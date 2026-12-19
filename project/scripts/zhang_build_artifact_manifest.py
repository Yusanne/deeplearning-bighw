#!/usr/bin/env python3
"""Build a read-only reproducibility manifest for the published result artifacts.

Scope: every file under ``project/results/`` (tracked or local-only), excluding
the two manifest outputs themselves.  For each file the manifest records size,
SHA-256, git blob id, category, generating script and — only where it can be
stated without guessing — the exact command that produced it.

Hash rule: tracked files are hashed over the committed git blob, so the value
does not depend on ``core.autocrlf`` or on the checkout platform.  Files that
are not in git (``project/results/tables/`` is git-ignored) are hashed from the
working tree and flagged ``local_only``.

Nothing under ``project/results/`` is modified; only the two manifest files are
written.

Usage (from ``project/``):
  python scripts/zhang_build_artifact_manifest.py
  python scripts/zhang_build_artifact_manifest.py --check
  python scripts/zhang_build_artifact_manifest.py --git "D:/Git/cmd/git.exe"
"""
import argparse
import ast
import fnmatch
import hashlib
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PROJECT = REPO / "project"
SCOPE = PROJECT / "results"
DEFAULT_OUTDIR = SCOPE / "reproducibility"
MANIFEST_JSON = "artifact_manifest.json"
MANIFEST_MD = "artifact_manifest.md"
SCHEMA = "citefaith-artifact-manifest/1"

CATEGORY_LABELS = {
    "final_table": "报告用最终表",
    "scoring_table": "答案质量与可见性评分表",
    "per_question": "逐题结果",
    "review_report": "复核报告",
    "error_analysis": "误差分析",
    "manifest": "生成清单（manifest）",
    "answer_stream": "答案流 / 模型输出缓存",
    "result_json": "评测与统计 JSON",
    "review_worksheet": "人工复核工作表",
    "note": "说明性 Markdown",
    "log": "运行日志",
    "other": "其他",
}

PER_QUESTION = {
    "results/tables/unified_rows.csv",
    "results/error_analysis/error_cases.csv",
}

REVIEW_WORKSHEETS = {
    "results/raw/audit_refresh/review_shortlist.csv",
    "results/raw/review_assignments.csv",
    "results/raw/review_task_pan.csv",
    "results/raw/review_task_zhang.csv",
    "results/raw/review_task_pan.xlsx",
    "results/raw/review_task_zhang.xlsx",
}

SCORING_TABLE_PREFIXES = ("answer_quality", "answer_retrieval_linkage",
                          "answer_sentence_visibility", "answer_evidence_visibility",
                          "qwen3_e2e", "unanswerable_risk")


def categorize(rel):
    """rel is project-relative and uses forward slashes."""
    name = rel.rsplit("/", 1)[-1]
    if rel in PER_QUESTION:
        return "per_question"
    if rel in REVIEW_WORKSHEETS:
        return "review_worksheet"
    if rel.startswith("results/raw/ablation_a2_a3_a6/raw/") or rel.startswith(
            "results/raw/unanswerable_risk/raw/"):
        return "answer_stream"
    if name.endswith(".jsonl"):
        return "manifest" if "manifest" in name else "answer_stream"
    if rel.startswith("results/review/"):
        return "review_report"
    if rel.startswith("results/error_analysis/"):
        return "error_analysis"
    if rel.startswith("results/tables/"):
        return "final_table"
    if rel.count("/") == 1 and name.endswith((".csv", ".md", ".tex")):
        return "final_table"
    if rel.startswith("results/raw/") or rel.startswith("results/reproducibility/"):
        if name.endswith(".csv"):
            return "scoring_table"
    if name.endswith(".md") and name.startswith(SCORING_TABLE_PREFIXES):
        return "scoring_table"
    if name.endswith(".log"):
        return "log"
    if name.endswith(".md"):
        return "note"
    if name.endswith(".json"):
        return "result_json"
    return "other"


def rule(pattern, generator=None, command=None, command_source=None,
         offline="unverified", requires=(), note=None):
    return {"match": pattern, "generator": generator, "command": command,
            "command_source": command_source, "offline": offline,
            "requires": list(requires), "note": note}


VERIFIED = "verified_offline_recompute"
S36 = "scripts/s36_score_answer_quality.py"
S38 = "scripts/s38_answer_retrieval_linkage.py"
S48 = "scripts/s48_answer_sentence_visibility.py"
S51 = "scripts/s51_qwen3_e2e_paired_analysis.py"

RULES = [
    # --- artifacts whose regeneration was re-run and compared in this phase ---
    rule("results/reproducibility/aq_fixed_kimi/answer_quality.*", S36,
         "python scripts/s36_score_answer_quality.py "
         "results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl "
         "results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl "
         "results/reproducibility/aq_fixed_kimi",
         VERIFIED, "yes", (),
         "本阶段用同一命令重算到临时目录，输出与入库文件在换行归一后逐字节一致。"),
    rule("results/raw/aq_fixed_kimi_rescored/answer_quality.*", S36,
         "python scripts/s36_score_answer_quality.py "
         "results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl "
         "results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl "
         "results/raw/aq_fixed_kimi_rescored",
         VERIFIED, "yes", (),
         "与 reproducibility/aq_fixed_kimi 下的同名文件内容一致；重算已核对。"),
    rule("results/raw/aq_expanded_200/answer_quality_rescored/*", S36,
         "python scripts/s36_score_answer_quality.py "
         "results/raw/aq_expanded_200/aq_manifest_expanded.jsonl "
         "results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl "
         "results/raw/aq_expanded_200/answer_quality_rescored",
         VERIFIED, "yes", (),
         "评分输入全部入库；重算已核对。"),
    rule("results/raw/aq_expanded_200/answer_retrieval_linkage_rescored*", S38,
         "python scripts/s38_answer_retrieval_linkage.py "
         "results/raw/aq_expanded_200/aq_manifest_expanded.jsonl "
         "results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl "
         "results/raw/aq_expanded_200/answer_retrieval_linkage_rescored.md",
         VERIFIED, "yes", (),
         "含 2,000 次按文档聚类的 bootstrap；重算已核对。"),
    rule("results/raw/aq_expanded_200/answer_sentence_visibility.md", S48,
         "python scripts/s48_answer_sentence_visibility.py "
         "results/raw/aq_expanded_200/aq_manifest_expanded.jsonl "
         "results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl "
         "results/raw/aq_expanded_200/answer_sentence_visibility.md",
         VERIFIED, "yes", (),
         "可见性为规范化包含匹配代理；重算已核对。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/merged/answer_quality/*", S36,
         "python scripts/s36_score_answer_quality.py "
         "results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/merged/answer_quality",
         VERIFIED, "yes", (), "重算已核对。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/merged/answer_retrieval_linkage*", S38,
         "python scripts/s38_answer_retrieval_linkage.py "
         "results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/merged/answer_retrieval_linkage.md",
         VERIFIED, "yes", (), "重算已核对。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/merged/qwen3_paired/*", S51,
         "python scripts/s51_qwen3_e2e_paired_analysis.py "
         "results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/merged/qwen3_paired --bootstrap 2000",
         VERIFIED, "yes", (), "重算已核对。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_quality/*", S36,
         "python scripts/s36_score_answer_quality.py "
         "results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_quality",
         VERIFIED, "yes", (), "重算已核对。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_retrieval_linkage*", S38,
         "python scripts/s38_answer_retrieval_linkage.py "
         "results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_retrieval_linkage.md",
         VERIFIED, "yes", (), "重算已核对。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/qwen3_paired/*", S51,
         "python scripts/s51_qwen3_e2e_paired_analysis.py "
         "results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl "
         "results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/qwen3_paired --bootstrap 2000",
         VERIFIED, "yes", (), "重算已核对。"),

    # --- review / audit outputs ---
    rule("results/review/diagnostics_crosscheck.*", "scripts/zhang_audit_diagnostics.py",
         "python -I scripts/zhang_audit_diagnostics.py --n-boot 2000",
         "verified_previous_phase", "yes", (),
         "第一阶段已用该命令重跑，16 项复核标志全部为 true。"),
    rule("results/tables/by_document_length*.csv", "scripts/zhang_audit_diagnostics.py",
         "python -I scripts/zhang_audit_diagnostics.py --n-boot 2000",
         "verified_previous_phase", "yes", (),
         "由同一脚本的 --tables-dir 输出；results/tables/ 为 git 忽略目录。"),
    rule("results/raw/gold_base_sensitivity.md", "scripts/zhang_audit_diagnostics.py",
         "python -I scripts/zhang_audit_diagnostics.py --n-boot 2000",
         "verified_previous_phase", "yes", (), "金标口径敏感性说明，由复核脚本写出。"),
    rule("results/review/main_results_crosscheck.*", "scripts/zhang_audit_main_results.py",
         "python -I scripts/zhang_audit_main_results.py", "script_defaults", "unverified", (),
         "全部参数取脚本默认值；本阶段未在本机重跑验证。"),
    rule("results/tables/available_results.csv", "scripts/zhang_audit_main_results.py",
         "python -I scripts/zhang_audit_main_results.py", "script_defaults", "unverified", (),
         "results/tables/ 为 git 忽略目录，仅本地存在。"),
    rule("results/tables/coverage.csv", "scripts/zhang_audit_main_results.py",
         "python -I scripts/zhang_audit_main_results.py", "script_defaults", "unverified", (),
         "results/tables/ 为 git 忽略目录，仅本地存在。"),
    rule("results/tables/final_table_check.csv", "scripts/zhang_audit_main_results.py",
         "python -I scripts/zhang_audit_main_results.py", "script_defaults", "unverified", (),
         "results/tables/ 为 git 忽略目录，仅本地存在。"),
    rule("results/tables/gold_*_impact.csv", "scripts/zhang_audit_main_results.py",
         "python -I scripts/zhang_audit_main_results.py", "script_defaults", "unverified", (),
         "results/tables/ 为 git 忽略目录，仅本地存在。"),
    rule("results/tables/main_results.csv", "scripts/zhang_audit_main_results.py",
         "python -I scripts/zhang_audit_main_results.py", "script_defaults", "unverified", (),
         "results/tables/ 为 git 忽略目录，仅本地存在。"),
    rule("results/tables/pairwise_ci.csv", "scripts/zhang_audit_main_results.py",
         "python -I scripts/zhang_audit_main_results.py", "script_defaults", "unverified", (),
         "results/tables/ 为 git 忽略目录，仅本地存在。"),
    rule("results/tables/unified_rows.csv", "scripts/zhang_audit_main_results.py",
         "python -I scripts/zhang_audit_main_results.py", "script_defaults", "unverified", (),
         "逐题逐方法明细；results/tables/ 为 git 忽略目录，仅本地存在。"),
    rule("results/tables/main_*_test.csv", "scripts/zhang_audit_main_results.py",
         "python -I scripts/zhang_audit_main_results.py", "script_defaults", "unverified", (),
         "results/tables/ 为 git 忽略目录，仅本地存在。"),
    rule("results/tables/main_mmlongbench_doc_test.tex", "scripts/s9_csv_to_latex.py",
         "python -I scripts/s9_csv_to_latex.py results/tables/main_mmlongbench_doc_test.csv "
         "results/tables/main_mmlongbench_doc_test.tex",
         "script_usage", "unverified", (), "由同名 CSV 转 LaTeX；--bold-max 是否使用未记录。"),
    rule("results/tables/main_qasper_test.tex", "scripts/s9_csv_to_latex.py",
         "python -I scripts/s9_csv_to_latex.py results/tables/main_qasper_test.csv "
         "results/tables/main_qasper_test.tex",
         "script_usage", "unverified", (), "由同名 CSV 转 LaTeX；--bold-max 是否使用未记录。"),
    rule("results/tables/missing_questions.csv", None, None, None, "unverified", (),
         "仓库内没有脚本写出该文件，生成方式未记录。"),
    rule("results/tables/result_audit.json", None, None, None, "unverified", (),
         "仓库内没有脚本写出该文件，生成方式未记录。"),
    rule("results/review/expanded_qasper_audit.*", "scripts/zhang_audit_expanded_qasper.py",
         "python -I scripts/zhang_audit_expanded_qasper.py", "script_defaults", "no",
         ("data/qasper_official",),
         "需要 git 忽略的 QASPER 官方原始文件，本机无法重跑。"),
    rule("results/review/a3_input_validity_audit.*", "scripts/s45_audit_a3_world_validity.py",
         "python scripts/s45_audit_a3_world_validity.py", "script_defaults", "yes", (),
         "只读复核：输入为已入库 world 与 ablation_results.json，不调用模型；"
         "本阶段以只读方式重算核对，未重写文件。"),
    rule("results/review/case_check_zhang.md", "scripts/zhang_build_case_pack.py",
         "python -I scripts/zhang_build_case_pack.py", "script_usage", "unverified", (),
         "人工核对工作表；脚本只负责选题与重算 Top-5。"),
    rule("results/review/report_errata.md", None, None, None, "unverified", (),
         "人工撰写的历史勘误清单，无生成脚本。"),
    rule("results/review/literature_check.md", None, None, None, "unverified", (),
         "人工文献核对记录，无生成脚本。"),
    rule("results/review/zhang_report_sections.md", None, None, None, "unverified", (),
         "人工撰写的补充章节，无生成脚本。"),
    rule("results/review/mmlongbench_page_convention_audit.md", None, None, None, "unverified", (),
         "人工页码约定核对记录，无生成脚本。"),

    # --- report-facing tables ---
    rule("results/final_main_results.*", "scripts/s25_build_final_results.py",
         "python scripts/s25_build_final_results.py", "script_defaults", "unverified", (),
         "由已入库评测 JSON 与 bootstrap 文件拼表；本阶段未在本机重跑验证。"),
    rule("results/main_results.md", None, None, None, "unverified", (),
         "手工维护的固定表，无生成脚本；report_errata.md 按行号引用该文件。"),
    rule("results/error_analysis/error_analysis.*", "scripts/s24_error_analysis.py",
         "python3 project/scripts/s24_error_analysis.py", "script_usage", "no",
         ("data/pages",), "需要 git 忽略的页面文本。"),
    rule("results/error_analysis/error_cases.csv", "scripts/s24_error_analysis.py",
         "python3 project/scripts/s24_error_analysis.py", "script_usage", "no",
         ("data/pages",), "逐题误差明细；需要 git 忽略的页面文本。"),
    rule("results/error_analysis/evidence_court_cases.*", "scripts/s32_build_evidence_case_pack.py",
         "python3 project/scripts/s32_build_evidence_case_pack.py", "script_usage", "no",
         ("data/pages", "data/qasper_pages"), "需要 git 忽略的页面与段落文本。"),
    rule("results/error_analysis/answer_failure_cases.md", None, None, None, "unverified", (),
         "人工整理的案例说明，无生成脚本。"),
    rule("results/error_analysis/representative_error_types.md", None, None, None, "unverified", (),
         "人工整理的错误类型说明，无生成脚本。"),

    # --- A2 / A3 / A6 ablation ---
    rule("results/raw/ablation_a2_a3_a6/ablation_results.json",
         "scripts/s23_run_a2_a3_a6.py",
         None, None, "no", ("openai_api",),
         "由 s23 生成后由 s45 改写 A3 块；s23 需要模型 API 与历史缓存，本机无法完整重跑。"),
    rule("results/raw/ablation_a2_a3_a6/raw/*", "scripts/s23_run_a2_a3_a6.py",
         None, None, "no", ("openai_api",),
         "A6 两臂提示的模型输出缓存；不可离线重跑。"),
    rule("results/raw/audit_candidates.json", "scripts/s4_autofilter_audit.py",
         None, None, "no", ("data/pages",),
         "v1 口径历史文件，已标记 archival_status=historical_v1_superseded。"),
    rule("results/raw/audit_refresh/audit_candidates.json", "scripts/s4_autofilter_audit.py",
         None, None, "no", ("data/pages",), "当前口径的自动筛查结果。"),
    rule("results/raw/audit_refresh/review_shortlist.csv", "scripts/s4_autofilter_audit.py",
         None, None, "no", ("data/pages",), "人工复核候选短名单。"),
    rule("results/raw/review_assignments.csv", "scripts/make_review_assignments.py",
         None, None, "unverified", (), "两人复核分配表；调用参数未记录。"),
    rule("results/raw/review_task_*.csv", "scripts/make_review_assignments.py",
         None, None, "unverified", (), "复核任务表；调用参数未记录。"),
    rule("results/raw/review_task_*.xlsx", "scripts/build_review_workbooks.py",
         None, None, "unverified", (), "由复核任务 CSV 生成的工作簿；调用参数未记录。"),

    # --- unanswerable set ---
    rule("results/raw/unanswerable_risk/unanswerable_risk.*",
         "scripts/s28_eval_unanswerable_risk.py",
         "python scripts/s28_eval_unanswerable_risk.py project/data_splits/eval_unans40.json "
         "project/data/pages results/raw/unanswerable_risk --topk 5",
         "artifact_protocol", "no", ("openai_api", "data/pages"),
         "参数取自工件内 protocol 字段；随后由 "
         "python scripts/s44_relabel_cached_unanswerable.py results/raw/unanswerable_risk "
         "按 answer_labels.py 重贴标签。"),
    rule("results/raw/unanswerable_risk/raw/*", "scripts/s28_eval_unanswerable_risk.py",
         None, None, "no", ("openai_api", "data/pages"), "逐题模型输出缓存。"),

    # --- answer-quality manifests, answer streams and their scoring ---
    rule("results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl",
         "scripts/s35_build_answerquality_manifest.py",
         "python -I scripts/s35_build_answerquality_manifest.py results/reproducibility/aq_fixed_kimi",
         "script_usage", "no", ("data/pages", "data/qasper_pages"),
         "输出目录按归档位置推断；原始输出目录未记录。"),
    rule("results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl",
         None, None, None, "no", ("openai_api",),
         "kimi-k3.1-pro 生成缓存；仓库内没有对应的生成脚本（s6b 默认 qwen-plus）。"),
    rule("results/reproducibility/aq_fixed_kimi/README.md", None, None, None, "unverified", (),
         "手工归档说明；其中记录的字节数与 SHA-256 与当前工作区不一致（换行转换），"
         "以本清单的 git blob 哈希为准。"),
    rule("results/raw/aq_expanded_200/aq_manifest_expanded.*",
         "scripts/s37_build_answerquality_expanded_manifest.py",
         "python -I scripts/s37_build_answerquality_expanded_manifest.py "
         "results/raw/aq_expanded_200 --n 200 --seed 20261214",
         "script_docstring+artifact_meta", "no", ("data/qasper_pages",),
         "--n 与 --seed 与 aq_manifest_expanded_meta.json 记录一致。"),
    rule("results/raw/aq_expanded_200/aqx_answers_*.jsonl", "scripts/s40_gen_local_qwen_npu.py",
         None, None, "no", ("model_weights", "npu"),
         "本地 Qwen2.5-7B-Instruct 输出；模型目录与批大小未记录。"),
    rule("results/raw/aq_expanded_200/answer_evidence_visibility.*",
         "scripts/s43_audit_answer_evidence_visibility.py",
         "python scripts/s43_audit_answer_evidence_visibility.py "
         "results/raw/aq_expanded_200/aq_manifest_expanded.jsonl data/qasper_pages "
         "results/raw/aq_expanded_200/answer_evidence_visibility.md",
         "script_usage", "no", ("data/qasper_pages",), "需要 git 忽略的 QASPER 段落文本。"),
    rule("results/raw/aq_expanded_200/README_HISTORICAL.md", None, None, None, "unverified", (),
         "手工说明，区分历史缓存运行与同环境控制运行。"),
    rule("results/raw/aq_expanded_200_modern_rerankers/*",
         "scripts/s49_build_answerquality_modern_e2e_manifest.py",
         "python -I scripts/s49_build_answerquality_modern_e2e_manifest.py "
         "--config qwen3_reranker --outdir results/raw/aq_expanded_200_modern_rerankers",
         "script_usage", "unverified", (),
         "入库清单为 400 行（bge+qwen3）合并版，与当前脚本的单配置输出不一致；"
         "manifest_meta.json 记录 status=manifest_only_generation_not_run。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/aq_manifest_qwen3_e2e.jsonl",
         "scripts/s49_build_answerquality_modern_e2e_manifest.py",
         "python -I scripts/s49_build_answerquality_modern_e2e_manifest.py --config qwen3_reranker",
         "script_usage", "unverified", (),
         "脚本 docstring 的 Usage 行把脚本名写成 s48_...，为仓库内既有笔误。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/manifest_meta.json",
         "scripts/s49_build_answerquality_modern_e2e_manifest.py",
         "python -I scripts/s49_build_answerquality_modern_e2e_manifest.py --config qwen3_reranker",
         "script_usage", "unverified", (), "同清单一起写出。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/aqx_answers_*.jsonl",
         "scripts/s40_gen_local_qwen_npu.py", None, None, "no", ("model_weights", "npu"),
         "同环境控制运行输出；run_meta.json 记录 revision 与推理栈。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/run_meta.json",
         "scripts/s40_gen_local_qwen_npu.py", None, None, "no", ("model_weights", "npu"),
         "运行元数据；由生成脚本或运行包装写出，调用参数未记录。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/generation.log",
         "scripts/s40_gen_local_qwen_npu.py", None, None, "no", ("model_weights", "npu"),
         "生成日志。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl",
         "scripts/s50_merge_qwen3_e2e_addon.py", "python scripts/s50_merge_qwen3_e2e_addon.py",
         "script_defaults", "unverified", (),
         "全部参数取脚本默认值，默认输出目录即本目录。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl",
         "scripts/s50_merge_qwen3_e2e_addon.py", "python scripts/s50_merge_qwen3_e2e_addon.py",
         "script_defaults", "unverified", (), "按 qid 保留最后一条记录。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/merged/merge_meta.json",
         "scripts/s50_merge_qwen3_e2e_addon.py", "python scripts/s50_merge_qwen3_e2e_addon.py",
         "script_defaults", "unverified", (), "合并元数据。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aq_manifest_matched_controls.jsonl",
         "scripts/s52_build_qwen3_matched_controls.py",
         "python scripts/s52_build_qwen3_matched_controls.py",
         "script_defaults", "unverified", (), "默认 --source 与 --outdir 即本目录。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/matched_controls/manifest_meta.json",
         "scripts/s52_build_qwen3_matched_controls.py",
         "python scripts/s52_build_qwen3_matched_controls.py",
         "script_defaults", "unverified", (), "同清单一起写出。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aqx_answers_*.jsonl",
         "scripts/s40_gen_local_qwen_npu.py", None, None, "no", ("model_weights", "npu"),
         "同环境控制输出（BM25 与 Mixed 各 200 题）。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/matched_controls/controls_run_meta.json",
         "scripts/s40_gen_local_qwen_npu.py", None, None, "no", ("model_weights", "npu"),
         "运行元数据。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/matched_controls/controls_generation.log",
         "scripts/s40_gen_local_qwen_npu.py", None, None, "no", ("model_weights", "npu"),
         "生成日志。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl",
         "scripts/s50_merge_qwen3_e2e_addon.py",
         "python scripts/s50_merge_qwen3_e2e_addon.py "
         "--base-manifest results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aq_manifest_matched_controls.jsonl "
         "--base-answers results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aqx_answers_controls_qwen7b.jsonl "
         "--outdir results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged",
         "artifact_protocol", "unverified", (),
         "参数由 merge_meta.json 的 base/addon 行数还原；--addon-* 取脚本默认值。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl",
         "scripts/s50_merge_qwen3_e2e_addon.py",
         "python scripts/s50_merge_qwen3_e2e_addon.py "
         "--base-manifest results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aq_manifest_matched_controls.jsonl "
         "--base-answers results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aqx_answers_controls_qwen7b.jsonl "
         "--outdir results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged",
         "artifact_protocol", "unverified", (), "同合并命令。"),
    rule("results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/merge_meta.json",
         "scripts/s50_merge_qwen3_e2e_addon.py",
         "python scripts/s50_merge_qwen3_e2e_addon.py "
         "--base-manifest results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aq_manifest_matched_controls.jsonl "
         "--base-answers results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aqx_answers_controls_qwen7b.jsonl "
         "--outdir results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged",
         "artifact_protocol", "unverified", (), "同合并命令。"),

    # --- retrieval / reranker evaluation outputs ---
    rule("results/raw/qwen3_reranker_*/expanded_zeroshot_rerank.json", "scripts/s47_rerank_qwen3.py",
         None, None, "no", ("openai_api",), "Qwen3-Reranker-8B 零样本重排；需要 IAH 网关。"),
    rule("results/raw/sliding_window_*/bootstrap_ci.json", "scripts/s27_bootstrap_sliding_ci.py",
         None, None, "unverified", (), "滑窗配对 bootstrap；调用参数未记录。"),
    rule("results/raw/sliding_window_*/sliding_window_eval.json", "scripts/s26_eval_sliding_window.py",
         None, None, "no", ("model_weights", "data/pages"), "滑窗评测；需要模型权重与页面文本。"),
    rule("results/raw/*/reranker_eval.json", "scripts/s17_eval_reranker.py",
         None, None, "no", ("model_weights", "data/pages"), "训练后重排器评测。"),
    rule("results/raw/*/zeroshot_rerank.json", "scripts/s7_zeroshot_rerank.py",
         None, None, "no", ("model_weights", "data/pages"), "零样本 Cross-Encoder 评测。"),
    rule("results/raw/*/dense_rerank.json", "scripts/s18_dense_rerank.py",
         None, None, "no", ("model_weights", "data/pages"), "稠密检索基线。"),
    rule("results/raw/*/expanded_reranker_eval.json", "scripts/s22_eval_expanded_reranker.py",
         None, None, "no", ("model_weights", "data/qasper_pages"), "扩展 QASPER test 评测。"),
    rule("results/raw/*/expanded_zeroshot_rerank.json", "scripts/s29_eval_expanded_zeroshot.py",
         None, None, "no", ("model_weights", "data/qasper_pages"), "扩展 QASPER test 零样本评测。"),
    rule("results/raw/*/bootstrap_ci.json", None, None, None, "unverified", (),
         "成对 bootstrap CI；可能由 s13/s19/s27 生成，入库文件未记录调用参数。"),
    rule("results/raw/*/train_log.json", "scripts/s16_train_formal.py",
         None, None, "no", ("model_weights",), "训练日志；训练超参未记录。"),
    rule("results/raw/smooth_*/s41_smooth_*.json", "scripts/s41_smooth_rerank.py",
         None, None, "no", ("model_weights", "data/pages"), "证据邻接平滑重排。"),
    rule("results/raw/*_ci.json", None, None, None, "unverified", (),
         "方法间成对 CI；可能由 s20 或 s30 生成，入库文件未记录调用参数。"),
    rule("results/raw/inference_cost_cpu.json", "scripts/s42_benchmark_inference_cost.py",
         None, None, "no", ("model_weights",), "CPU 推理成本探针；--pairs/--repeats 等参数未记录。"),
    rule("results/raw/train_pairs_stats.json", "scripts/s5_build_train_pairs.py",
         None, None, "no", ("data/pages",), "训练对统计。"),
    rule("results/raw/qasper_stats.json", "scripts/s11_prepare_qasper.py",
         None, None, "no", ("data/qasper_official", "data/qasper_pages"), "QASPER 切片统计。"),
    rule("results/raw/qasper_train_pairs_stats.json", "scripts/s12_build_qasper_pairs.py",
         None, None, "no", ("data/qasper_official", "data/qasper_pages"), "QASPER 训练对统计。"),
    rule("results/raw/mixed_train_pairs.jsonl.stats.json", "scripts/s14_merge_pairs.py",
         None, None, "no", ("data/pages", "data/qasper_pages"), "合并训练对统计。"),
    rule("results/raw/*.log", None, None, None, "unverified", (),
         "运行日志；日志本身未记录生成命令。"),
]


def lookup(rel):
    for item in RULES:
        if fnmatch.fnmatchcase(rel, item["match"]):
            return item
    return None


def docstring_usage(generator):
    """Best-effort extraction of the documented usage block of a script."""
    if not generator:
        return None
    path = PROJECT / generator
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError):
        return None
    doc = ast.get_docstring(tree)
    if not doc:
        return None
    lines = doc.splitlines()
    for index, line in enumerate(lines):
        if line.strip().lower().startswith("usage"):
            block = [line.strip()]
            for following in lines[index + 1:]:
                if not following.strip():
                    break
                block.append(following.strip())
            return " ".join(block)[:400]
    return None


def run_git(git, args, cwd=REPO):
    try:
        proc = subprocess.run([git] + args, cwd=str(cwd), capture_output=True)
    except OSError as exc:
        return 127, b"", str(exc).encode()
    return proc.returncode, proc.stdout, proc.stderr


def git_info(git):
    info = {"available": False, "version": None, "head": None, "head_subject": None,
            "dirty": None, "dirty_paths": []}
    code, out, _ = run_git(git, ["--version"])
    if code != 0:
        return info
    info["available"] = True
    info["version"] = out.decode(errors="replace").strip()
    code, out, _ = run_git(git, ["rev-parse", "HEAD"])
    if code == 0:
        info["head"] = out.decode().strip()
    code, out, _ = run_git(git, ["log", "-1", "--pretty=%s"])
    if code == 0:
        info["head_subject"] = out.decode(errors="replace").strip()
    code, out, _ = run_git(git, ["status", "--porcelain"])
    if code == 0:
        paths = [line[3:].strip() for line in out.decode(errors="replace").splitlines() if line.strip()]
        info["dirty"] = bool(paths)
        info["dirty_paths"] = sorted(paths)
    return info


def tracked_blobs(git):
    code, out, err = run_git(git, ["ls-tree", "-r", "HEAD", "--", "project/results"])
    if code != 0:
        raise RuntimeError("git ls-tree 失败（可用 --git 指定可用的 git 可执行文件）："
                           + err.decode(errors="replace"))
    blobs = {}
    for line in out.decode(errors="replace").splitlines():
        if not line.strip():
            continue
        meta, path = line.split("\t", 1)
        parts = meta.split()
        if len(parts) >= 3 and parts[1] == "blob":
            blobs[path.strip()] = parts[2]
    return blobs


def blob_contents(git, oids):
    if not oids:
        return {}
    payload = ("\n".join(oids) + "\n").encode()
    proc = subprocess.run([git, "cat-file", "--batch"], cwd=str(REPO), input=payload,
                          capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError("git cat-file --batch failed: "
                           + proc.stderr.decode(errors="replace"))
    out = proc.stdout
    contents = {}
    position = 0
    for oid in oids:
        newline = out.index(b"\n", position)
        header = out[position:newline].decode().split()
        if len(header) < 3 or header[1] != "blob":
            raise RuntimeError(f"unexpected cat-file header for {oid}: {header}")
        size = int(header[2])
        start = newline + 1
        contents[oid] = out[start:start + size]
        position = start + size + 1
    return contents


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def iter_scope_files(outdir):
    for path in sorted(SCOPE.rglob("*")):
        if not path.is_file():
            continue
        if path.parent == outdir and path.name in {MANIFEST_JSON, MANIFEST_MD}:
            continue
        yield path


def collect_entries(git="git", outdir=DEFAULT_OUTDIR):
    info = git_info(git)
    if not info["available"]:
        raise RuntimeError("git 不可用，无法按 blob 计算哈希；请用 --git 指定可用的 git 可执行文件。")
    blobs = tracked_blobs(git)
    wanted = {}
    for path in iter_scope_files(outdir):
        repo_rel = path.relative_to(REPO).as_posix()
        oid = blobs.get(repo_rel)
        if oid:
            wanted.setdefault(oid, []).append(path)
    contents = blob_contents(git, list(wanted)) if wanted else {}

    entries = []
    for path in iter_scope_files(outdir):
        repo_rel = path.relative_to(REPO).as_posix()
        project_rel = path.relative_to(PROJECT).as_posix()
        oid = blobs.get(repo_rel)
        if oid:
            data = contents[oid]
            hash_source = "git_blob"
        else:
            data = path.read_bytes()
            hash_source = "worktree"
        worktree_data = path.read_bytes() if hash_source == "git_blob" else None
        entry = {
            "path": repo_rel,
            "category": categorize(project_rel),
            "tracked": bool(oid),
            "hash_source": hash_source,
            "sha256": sha256_hex(data),
            "bytes": len(data),
            "git_blob_oid": oid,
            "worktree_sha256": None,
            "worktree_bytes": None,
        }
        if worktree_data is not None and worktree_data != data:
            entry["worktree_sha256"] = sha256_hex(worktree_data)
            entry["worktree_bytes"] = len(worktree_data)
        item = lookup(project_rel)
        entry["generator"] = item["generator"] if item else None
        entry["command"] = item["command"] if item else None
        entry["command_source"] = item["command_source"] if item else None
        entry["reproducible_offline"] = item["offline"] if item else "unverified"
        entry["requires"] = item["requires"] if item else []
        entry["note"] = item["note"] if item else "未登记生成脚本。"
        entry["usage"] = docstring_usage(entry["generator"])
        entries.append(entry)
    return entries, info


def build_payload(git="git", outdir=DEFAULT_OUTDIR):
    entries, info = collect_entries(git, outdir)
    self_paths = set()
    for name in (MANIFEST_JSON, MANIFEST_MD):
        try:
            self_paths.add((Path(outdir) / name).resolve().relative_to(REPO).as_posix())
        except ValueError:
            pass
    if info["dirty_paths"]:
        excluded = sorted(path for path in info["dirty_paths"] if path in self_paths)
        info["dirty_paths"] = [path for path in info["dirty_paths"] if path not in self_paths]
        info["dirty"] = bool(info["dirty_paths"])
        info["self_paths_excluded_from_dirty_check"] = excluded
    by_category = Counter(entry["category"] for entry in entries)
    payload = {
        "schema": SCHEMA,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "generated_by": "scripts/zhang_build_artifact_manifest.py",
        "scope": "project/results/**（不含本清单自身）",
        "hash_rule": "已入库文件按 git blob 内容计算 SHA-256；未入库文件按工作区字节计算并标记 local_only。",
        "command_rule": "command 仅在已离线重算核对，或脚本默认值/docstring/工件自身记录了完整参数时填写；"
                        "否则为 null，并在 note 中说明原因。",
        "git": info,
        "python": sys.version.split()[0],
        "counts": {
            "total": len(entries),
            "tracked": sum(1 for e in entries if e["tracked"]),
            "local_only": sum(1 for e in entries if not e["tracked"]),
            "with_generator": sum(1 for e in entries if e["generator"]),
            "with_command": sum(1 for e in entries if e["command"]),
            "verified_offline": sum(1 for e in entries if e["command_source"] == VERIFIED),
            "by_category": dict(sorted(by_category.items())),
        },
        "artifacts": entries,
    }
    return payload


def diff_payloads(old, new):
    problems = []
    old_map = {e["path"]: e for e in old.get("artifacts", [])}
    new_map = {e["path"]: e for e in new.get("artifacts", [])}
    for path in sorted(set(old_map) - set(new_map)):
        problems.append(f"missing now: {path}")
    for path in sorted(set(new_map) - set(old_map)):
        problems.append(f"new file: {path}")
    for path in sorted(set(old_map) & set(new_map)):
        before, after = old_map[path], new_map[path]
        for field in ("sha256", "bytes", "git_blob_oid", "category", "tracked"):
            if before.get(field) != after.get(field):
                problems.append(f"changed {field}: {path} ({before.get(field)} -> {after.get(field)})")
    return problems


def render_markdown(payload):
    git = payload["git"]
    counts = payload["counts"]
    lines = [
        "# 结果工件可复现清单", "",
        f"- 生成时间：{payload['generated_at']}",
        f"- 生成脚本：`{payload['generated_by']}`",
        f"- 代码提交：`{git['head']}`（{git['head_subject']}）",
        f"- git：{git['version']}",
        f"- python：{payload['python']}",
        f"- 工作区状态：{'clean' if git['dirty'] is False else ('dirty' if git['dirty'] else '未知')}"
        f"（{len(git['dirty_paths'])} 个路径；本清单自身不计入）",
        f"- 范围：{payload['scope']}，共 {counts['total']} 个文件"
        f"（已入库 {counts['tracked']}，仅本地 {counts['local_only']}）",
        f"- 哈希口径：{payload['hash_rule']}",
        f"- 命令口径：{payload['command_rule']}",
        "- 本清单自身在生成之后的提交中入库，不改变任何工件内容。", "",
        "## 汇总", "",
        "| 类别 | 文件数 | 已入库 | 仅本地 | 有生成脚本 | 有可执行命令 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for category, total in counts["by_category"].items():
        subset = [e for e in payload["artifacts"] if e["category"] == category]
        lines.append(
            f"| {CATEGORY_LABELS.get(category, category)} | {total} | "
            f"{sum(1 for e in subset if e['tracked'])} | {sum(1 for e in subset if not e['tracked'])} | "
            f"{sum(1 for e in subset if e['generator'])} | {sum(1 for e in subset if e['command'])} |")
    lines += ["", f"其中 {counts['verified_offline']} 个文件的生成命令已在本阶段离线重算并逐字节核对。", ""]

    for category in counts["by_category"]:
        subset = [e for e in payload["artifacts"] if e["category"] == category]
        lines += [f"## {CATEGORY_LABELS.get(category, category)}（{len(subset)}）", "",
                  "| 路径 | 字节 | SHA-256 | 生成脚本 | 生成命令 | 离线可重算 | 说明 |",
                  "| --- | ---: | --- | --- | --- | --- | --- |"]
        for entry in subset:
            command = entry["command"] or "—"
            if entry["usage"] and not entry["command"]:
                command = f"（docstring）{entry['usage']}"
            note = entry["note"] or ""
            if entry["worktree_sha256"]:
                note = (note + " 工作区字节因换行转换与 blob 不同："
                        f"{entry['worktree_bytes']} 字节 / {entry['worktree_sha256']}。").strip()
            if entry["requires"]:
                note = (note + " 需要：" + "、".join(entry["requires"]) + "。").strip()
            lines.append(
                f"| `{entry['path']}` | {entry['bytes']} | `{entry['sha256']}` | "
                f"{('`' + entry['generator'] + '`') if entry['generator'] else '—'} | "
                f"{command} | {entry['reproducible_offline']} | {note} |")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--git", default="git", help="git 可执行文件（默认从 PATH 解析）")
    parser.add_argument("--outdir", default=str(DEFAULT_OUTDIR),
                        help="清单输出目录（默认 results/reproducibility）")
    parser.add_argument("--check", action="store_true",
                        help="只比对现有清单与当前工件，不写文件；有差异时退出码为 1")
    args = parser.parse_args(argv)
    outdir = Path(args.outdir).resolve()

    payload = build_payload(args.git, outdir)
    json_path = outdir / MANIFEST_JSON
    if args.check:
        if not json_path.exists():
            print(f"missing manifest: {json_path}")
            return 1
        existing = json.loads(json_path.read_text(encoding="utf-8"))
        problems = diff_payloads(existing, payload)
        if problems:
            print(f"{len(problems)} 处差异：")
            for problem in problems:
                print("  " + problem)
            return 1
        print(f"清单与当前工件一致（{payload['counts']['total']} 个文件）。")
        return 0

    outdir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (outdir / MANIFEST_MD).write_text(render_markdown(payload) + "\n", encoding="utf-8")
    print(json.dumps(payload["counts"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
