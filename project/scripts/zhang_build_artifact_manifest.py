#!/usr/bin/env python3
"""Build or check a portable release manifest from the actual files on disk.

The manifest can be checked without Git. To verify optional archived inputs as
well, use --check-local. Run from project/ with --check for read-only validation.
"""
import argparse
import ast
import fnmatch
import hashlib
import json
import re
from functools import lru_cache
from collections import Counter
from pathlib import Path
import tempfile
import zipfile

REPO = Path(__file__).resolve().parents[2]
PROJECT = REPO / "project"
SCOPE = PROJECT / "results"
DEFAULT_OUTDIR = SCOPE / "reproducibility"
MANIFEST_JSON = "artifact_manifest.json"
MANIFEST_MD = "artifact_manifest.md"
SCHEMA = "citefaith-artifact-manifest/2"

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
    "viewer": "交互式结果浏览器",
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

# Only these two unchanged, empty legacy templates belong in a replay ZIP.
TEMPLATES = {
    "project/results/raw/review_task_pan.xlsx": "77076533be129a280cda1e6c21f560f1401574922c4a260a2d4d9fdc0ee8e926",
    "project/results/raw/review_task_zhang.xlsx": "5eea00a268be2a451b1cbe55ce4636858a8f997065bf471a5db8c3cd03626b58",
}
SECRET_MARKER = re.compile(
    rb"\bsk-(?:iah-|proj-)?[A-Za-z0-9_-]{25,}|-----BEGIN (?:OPENSSH |RSA |EC |DSA )?PRIVATE KEY-----"
    rb"|\bBearer\s+[A-Za-z0-9_.-]{30,}|\bapi[_-]?key[\"']?\s*[:=]\s*[\"'][A-Za-z0-9_.-]{25,}", re.I)

SCORING_TABLE_PREFIXES = ("answer_quality", "answer_retrieval_linkage",
                          "answer_sentence_visibility", "answer_evidence_visibility",
                          "qwen3_e2e", "unanswerable_risk")


def categorize(rel):
    """rel is project-relative and uses forward slashes."""
    name = rel.rsplit("/", 1)[-1]
    if rel.startswith("results/workshop/"):
        if name == "index.html":
            return "viewer"
        if name.endswith(".csv"):
            return "scoring_table"
        if name in ("assignments.jsonl", "design.json", "generation.json", "saved_run.json"):
            return "manifest"
        if name == "saved_prefix.jsonl":
            return "answer_stream"
        if name == "scores.json" or name.endswith("_pool.json"):
            return "per_question"
        if name.endswith("_summary.md") or name == "metrics.md":
            return "scoring_table"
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

WORKSHOP_RULES = [
    rule("results/workshop/restart/saved_*", "scripts/workshop_generate.py", offline="no",
         requires=("reader", "ascend", "label_free_manifest"),
         note="仅用于检查相同请求的输出变化。中断运行的前缀不参加评分。"),
    rule("results/workshop/restart/*", "scripts/workshop_restart.py",
         "python -I scripts/workshop_restart.py", VERIFIED, "yes"),
    rule("results/workshop/budget/*", "scripts/workshop_budget.py",
         "python -I scripts/workshop_budget.py summarize", VERIFIED, "yes"),
    *[rule("results/workshop/answers/budget/" + name, "scripts/workshop_budget.py",
           "python -I scripts/workshop_budget.py prepare", "workshop", "no", ("datasets",))
      for name in ("assignments.jsonl", "design.json")],
    *[rule("results/workshop/" + group + "/budget/scores.json", "scripts/workshop_budget.py",
           "python -I scripts/workshop_budget.py score", "workshop", "no", ("official_test",))
      for group in ("answers", "replication")],
    rule("results/workshop/sensitivity/*", "scripts/workshop_sensitivity.py",
         "python -I scripts/workshop_sensitivity.py", VERIFIED, "yes"),
    rule("results/workshop/index.html", "scripts/workshop_dashboard.py",
         "python -I scripts/workshop_dashboard.py", VERIFIED, "yes"),
    rule("results/workshop/scoring/answer_quality.*", S36,
         "python -I scripts/s36_score_answer_quality.py results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl "
         "results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl results/workshop/scoring --single-integer",
         VERIFIED, "yes"),
    rule("results/workshop/human/design.json", "scripts/workshop_human.py",
         "python -I scripts/workshop_human.py sample", VERIFIED, "yes",
         note="仅重新生成分层抽样设计。独立评审的填写和裁决结果不进公开清单。"),
    rule("results/workshop/portability/stable/controls/*", "scripts/workshop_controls.py",
         "bash scripts/workshop_ascend.sh controls --stable", "workshop", "no", ("datasets", "models", "ascend")),
    *[rule("results/workshop/portability/" + name, "scripts/workshop_portability.py",
           "python -I scripts/workshop_portability.py dense", "workshop", "no",
           ("datasets", "cached_vectors", "numpy_1.26.4"))
      for name in ("*_numpy126_dense.json", "stable/*_dense.json")],
    rule("results/workshop/portability/*_numpy126_pool.json", "scripts/workshop_portability.py",
         "python -I scripts/workshop_portability.py numpy126", "workshop", "no", ("datasets", "numpy_1.26.4")),
    rule("results/workshop/portability/stable/*_pool.json", "scripts/workshop_portability.py",
         "python -I scripts/workshop_portability.py stable", "workshop", "no", ("datasets", "ocr_pages")),
    rule("results/workshop/portability/stable/*", "scripts/workshop_retrieval.py",
         "bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable",
         "workshop", "no", ("datasets", "models", "ascend")),
    rule("results/workshop/portability/*", "scripts/workshop_portability.py",
         "python -I scripts/workshop_portability.py summarize", VERIFIED, "yes"),
    rule("results/workshop/slots/training/*", "scripts/workshop_train.py",
         "bash scripts/workshop_ascend.sh train --slot-study", "workshop", "no", ("training_streams", "ascend")),
    *[rule("results/workshop/slots/" + name, "scripts/workshop_slots.py",
           "python -I scripts/workshop_slots.py", VERIFIED, "yes") for name in ("metrics.md", "summary.json")],
    rule("results/workshop/slots/*.json", "scripts/workshop_retrieval.py",
         "bash scripts/workshop_ascend.sh rank --slot-study", "workshop", "no", ("datasets", "models", "ascend")),
    *[rule("results/workshop/replication/*/" + name, "scripts/workshop_generate.py",
           offline="no", requires=("reader", "ascend", "label_free_manifest"))
      for name in ("predictions.jsonl", "generation.json")],
    rule("results/workshop/replication/*/scores.json", "scripts/workshop_replication.py",
         "python -I scripts/workshop_replication.py --score", "workshop", "no", ("official_test",)),
    rule("results/workshop/replication/*", "scripts/workshop_replication.py",
         "python -I scripts/workshop_replication.py", VERIFIED, "yes"),
    rule("results/raw/ablation_a2_a3_a6/s51_replacement_gate.*",
         "scripts/s51_replacement_validity_gate.py",
         "python -I scripts/s51_replacement_validity_gate.py results/review/a3_input_validity_audit.json "
         "results/raw/ablation_a2_a3_a6/s51_replacement_gate.json", VERIFIED, "yes"),
    rule("results/workshop/data/qasper_evidence.json", "scripts/workshop_evidence.py",
         "python -I scripts/workshop_evidence.py", "workshop", "no", ("official_test",)),
    rule("results/workshop/data/historical_labels.json", "scripts/workshop_data.py",
         "python -I scripts/workshop_data.py --historical results/raw/train_pairs.jsonl",
         "workshop", "no", ("archived_page_pairs", "datasets")),
    rule("results/workshop/data/*", "scripts/workshop_data.py",
         "python -I scripts/workshop_data.py", "workshop", "no", ("datasets",)),
    rule("results/workshop/retrieval/ocr_provenance.json", "scripts/workshop_ocr.py",
         "python -I scripts/workshop_ocr.py", "workshop", "no", ("pdfs", "tesseract")),
    rule("results/workshop/retrieval/*_dense.json", "scripts/s46_embed_qwen3.py",
         "python -I scripts/s46_embed_qwen3.py", "workshop", "no", ("datasets", "IAH_or_vector_cache")),
    rule("results/workshop/retrieval/*_pool.json", "scripts/workshop_retrieval.py",
         "python -I scripts/workshop_retrieval.py prepare", "workshop", "no", ("datasets", "ocr_pages")),
    rule("results/workshop/retrieval/*_summary.*", "scripts/workshop_tables.py",
         "python -I scripts/workshop_tables.py", VERIFIED, "yes"),
    rule("results/workshop/retrieval/training/*", "scripts/workshop_train.py",
         "bash scripts/workshop_ascend.sh train", "workshop", "no", ("training_streams", "base_model", "ascend"),
         "训练记录由 workshop_retrieval.py predict 核对权重后复制到发布目录。"),
    rule("results/workshop/retrieval/*.json", "scripts/workshop_retrieval.py",
         "bash scripts/workshop_ascend.sh rank", "workshop", "no", ("datasets", "models", "ascend")),
    rule("results/workshop/controls/*_summary.*", "scripts/workshop_controls.py",
         "python -I scripts/workshop_controls.py summarize", VERIFIED, "yes"),
    rule("results/workshop/controls/*.json", "scripts/workshop_controls.py",
         "bash scripts/workshop_ascend.sh controls", "workshop", "no", ("datasets", "models", "ascend")),
    rule("results/workshop/answers/*/predictions.jsonl", "scripts/workshop_generate.py",
         offline="no", requires=("ascend", "reader", "label_free_manifest")),
    rule("results/workshop/answers/*/generation.json", "scripts/workshop_generate.py",
         offline="no", requires=("ascend", "reader", "label_free_manifest")),
    *[rule("results/workshop/answers/trained/" + name, "scripts/workshop_trained_reader.py",
           "python -I scripts/workshop_trained_reader.py summarize", VERIFIED, "yes")
      for name in ("metrics.md", "summary.json")],
    rule("results/workshop/answers/trained/scores.json", "scripts/workshop_trained_reader.py",
         "python -I scripts/workshop_trained_reader.py score", "workshop", "no", ("official_test",)),
    rule("results/workshop/answers/trained/*", "scripts/workshop_trained_reader.py",
         "python -I scripts/workshop_trained_reader.py prepare", "workshop", "no", ("datasets", "ocr_pages")),
    rule("results/workshop/answers/intervention/summary.json", "scripts/workshop_intervention.py",
         "python -I scripts/workshop_intervention.py summarize", VERIFIED, "yes"),
    rule("results/workshop/answers/intervention/metrics.md", "scripts/workshop_intervention.py",
         "python -I scripts/workshop_intervention.py summarize", VERIFIED, "yes"),
    rule("results/workshop/answers/intervention/scores.json", "scripts/workshop_intervention.py",
         "python -I scripts/workshop_intervention.py score", "workshop", "no", ("official_test",)),
    rule("results/workshop/answers/intervention/*", "scripts/workshop_intervention.py",
         "python -I scripts/workshop_intervention.py prepare", "workshop", "no", ("official_test",)),
    rule("results/workshop/answers/*/summary.json", "scripts/workshop_answers.py",
         "python -I scripts/workshop_answers.py", VERIFIED, "yes"),
    rule("results/workshop/answers/*/metrics.md", "scripts/workshop_answers.py",
         "python -I scripts/workshop_answers.py", VERIFIED, "yes"),
    rule("results/workshop/answers/*/scores.json", "scripts/workshop_answers.py",
         "python -I scripts/workshop_answers.py --score", "workshop", "no", ("official_test",)),
    rule("results/workshop/answers/validation/*", "scripts/workshop_reader_inputs.py",
         "bash scripts/workshop_ascend.sh inputs", "workshop", "no", ("datasets", "archived_weights", "ascend")),
]

RULES = WORKSHOP_RULES + [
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


@lru_cache(maxsize=None)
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


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def iter_scope_files(outdir):
    outputs = {(folder / name).resolve() for folder in (DEFAULT_OUTDIR, Path(outdir))
               for name in (MANIFEST_JSON, MANIFEST_MD)}
    for path in sorted(SCOPE.rglob("*")):
        relative = path.relative_to(SCOPE)
        if not path.is_file() or path.resolve() in outputs:
            continue
        if (relative.parts[0] == "tables" or
                relative.parts[:2] in (("raw", "finetuned"), ("raw", "longdocurl_check")) or
                (relative.parent.as_posix() == "raw" and path.suffix == ".jsonl")):
            continue
        if path.is_symlink():
            raise ValueError(f"Result symlinks cannot be exported: {relative}")
        yield path


def file_record(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(2**20), b""):
            digest.update(block)
    return {"path": path.relative_to(REPO).as_posix(), "sha256": digest.hexdigest(), "bytes": path.stat().st_size}


def build_payload(git=None, outdir=DEFAULT_OUTDIR):
    # Keep the legacy positional argument so callers can upgrade without Git.
    entries = []
    for path in iter_scope_files(outdir):
        rel = path.relative_to(PROJECT).as_posix()
        item = lookup(rel) or rule(rel, note="未登记生成脚本。")
        entry = file_record(path)
        entry.update(category=categorize(rel), generator=item["generator"],
                     command=item["command"], command_source=item["command_source"],
                     reproducible_offline=item["offline"], requires=item["requires"],
                     note=item["note"], usage=docstring_usage(item["generator"]))
        entries.append(entry)
    sources = sorted(p for pattern in ("scripts/*.py", "scripts/*.sh", "configs/*.json", "configs/*.yaml",
                                        "configs/provenance/*.txt", "requirements*.txt", "data_splits/*.json",
                                        "tests/*.py", "README.md", "WORKSHOP.md", "HUMAN_REVIEW.md",
                                        "MODELARTS_STEPS.md", "scripts/README.md", "archive/course_20261218/**/*.md",
                                        "archive/week1_pilot/data/doc_list.json", "archive/week1_pilot/data/samples.json",
                                        "archive/week1_pilot/data/selected20.json", "archive/week1_pilot/results/worlds/cfw1_*.json")
                     for p in PROJECT.glob(pattern))
    return {"schema": SCHEMA, "generated_by": "scripts/zhang_build_artifact_manifest.py",
            "scope": "project/results 中可发布的结果文件，排除清单本身及本地缓存",
            "hash_rule": "按工作目录文件的实际字节计算 SHA-256，包含尚未提交的修改。",
            "counts": {"total": len(entries), "source_files": len(sources),
                       "with_generator": sum(bool(e["generator"]) for e in entries),
                       "with_command": sum(bool(e["command"]) for e in entries),
                       "verified_offline": sum(e["command_source"] == VERIFIED for e in entries),
                       "by_category": dict(sorted(Counter(e["category"] for e in entries).items()))},
            "source_files": [file_record(p) for p in sources], "artifacts": entries}


def diff_payloads(old, new):
    problems = []
    for key in ("schema", "generated_by", "scope", "hash_rule", "counts"):
        if old.get(key) != new.get(key):
            problems.append(f"changed manifest field: {key}")
    for group in ("artifacts", "source_files"):
        before, after = [{e["path"]: e for e in data.get(group, [])} for data in (old, new)]
        if len(before) != len(old.get(group, [])) or len(after) != len(new.get(group, [])):
            problems.append(f"duplicate paths in {group}")
        for path in sorted(before.keys() - after.keys()):
            problems.append(f"missing now: {path}")
        for path in sorted(after.keys() - before.keys()):
            problems.append(f"new file: {path}")
        for path in sorted(before.keys() & after.keys()):
            for field in sorted(before[path].keys() | after[path].keys()):
                if before[path].get(field) != after[path].get(field):
                    problems.append(f"changed {field}: {path}")
    return problems


def check_local():
    problems = []
    spec = json.loads((PROJECT / "configs/historical_inputs.json").read_text(encoding="utf-8"))
    for name, expected in spec["files"].items():
        path = REPO / name
        if not path.is_file():
            problems.append(f"missing archived input: {name}")
        elif file_record(path) != dict(path=name, **expected):
            problems.append(f"changed archived input: {name}")
    return problems


def render_markdown(payload):
    counts = payload["counts"]
    lines = ["# 可复现结果清单", "",
             f"包含 {counts['total']} 个结果文件和 {counts['source_files']} 个源码、配置、说明、测试及数据文件。",
             payload["hash_rule"], "在 project 目录运行 `python -I scripts/zhang_build_artifact_manifest.py --check`。"
             "完整路径与源码校验值见同目录的 JSON 文件。忽略的原始训练流和历史缓存由 "
             "`configs/historical_inputs.json` 单列，有这些本地文件时可加 `--check-local`。",
             "", "离线可复算表示能用仓库缓存重新计算对应派生表。重新训练或调用阅读器仍需相应数据与算力。",
             "", "| 类别 | 数量 | 有生成脚本 | 有命令 |", "|---|---:|---:|---:|"]
    for category, total in counts["by_category"].items():
        subset = [e for e in payload["artifacts"] if e["category"] == category]
        lines.append(f"| {CATEGORY_LABELS.get(category, category)} | {total} | "
                     f"{sum(bool(e['generator']) for e in subset)} | {sum(bool(e['command']) for e in subset)} |")
    for category in counts["by_category"]:
        lines += ["", f"## {CATEGORY_LABELS.get(category, category)}", "",
                  "| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |",
                  "|---|---:|---|---|---|"]
        for e in payload["artifacts"]:
            if e["category"] != category:
                continue
            source = (e["command"] or e["generator"] or "—").replace("|", "&#124;")
            lines.append(f"| `{e['path']}` | {e['bytes']} | `{e['sha256']}` | "
                         f"`{source}` | {e['reproducible_offline']} |")
    return "\n".join(lines) + "\n"


def write_bundle(target, records, root=REPO):
    """Export exactly the verified files, with stable ordering and no workstation metadata."""
    target = target.resolve()
    if target.suffix != ".zip" or SCOPE.resolve() in target.parents:
        raise ValueError("Choose a .zip destination outside the release results tree")
    if target.exists():
        raise FileExistsError(f"Choose a new archive path: {target}")
    target.parent.mkdir(exist_ok=True, parents=True)
    seen = set()
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        archive = Path(tmp) / target.name
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for item in sorted(records, key=lambda x: x["path"]):
                name = item["path"]
                path = root / name
                if (not name.startswith("project/") or name in seen or ".." in Path(name).parts
                        or "\\" in name or Path(name).as_posix() != name or path.resolve() != path
                        or name.startswith(("project/work/", "project/data/", "project/models/"))
                        or any(p.startswith(".") for p in Path(name).parts)
                        or (name.startswith("project/results/workshop/human/")
                            and name != "project/results/workshop/human/design.json")
                        or path.suffix.lower() in {".key", ".pem", ".pt", ".pth", ".sqlite", ".env", ".pkl",
                                                   ".xls", ".xlsm", ".safetensors", ".pdf", ".zip"}
                        or (path.suffix.lower() == ".xlsx" and TEMPLATES.get(name) != item["sha256"])):
                    raise ValueError(f"Unexpected archive entry: {name}")
                raw = path.read_bytes()
                if len(raw) != item["bytes"] or sha256_hex(raw) != item["sha256"]:
                    raise ValueError(f"File changed during packaging: {name}")
                if SECRET_MARKER.search(raw):
                    raise ValueError(f"Possible embedded credential in {name}. Archive not written.")
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
                seen.add(name)
        with zipfile.ZipFile(archive) as z:
            if not seen or z.testzip() is not None or set(z.namelist()) != seen:
                raise ValueError("Incomplete or damaged archive")
        archive.replace(target)
    return len(seen)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--outdir", type=Path, default=DEFAULT_OUTDIR)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--check-local", action="store_true", help="Also require the archived local inputs")
    parser.add_argument("--bundle", type=Path, help="Check the existing release, then write a new offline replay ZIP")
    args = parser.parse_args(argv)
    outdir = args.outdir.resolve()
    if args.bundle and outdir != DEFAULT_OUTDIR.resolve():
        parser.error("Only the published manifest can be bundled")
    payload = build_payload(outdir=outdir)
    json_path, md_path = outdir / MANIFEST_JSON, outdir / MANIFEST_MD
    markdown = render_markdown(payload)
    if args.check or args.check_local or args.bundle:
        if not json_path.exists() or not md_path.exists():
            print("Missing release manifest")
            return 1
        existing = json.loads(json_path.read_text(encoding="utf-8"))
        problems = diff_payloads(existing, payload)
        if md_path.read_text(encoding="utf-8") != markdown:
            problems.append("changed Markdown manifest")
        if args.check_local:
            problems.extend(check_local())
        if problems:
            print("\n".join(problems))
            return 1
        print(f"已验证 {payload['counts']['total']} 个结果及 {payload['counts']['source_files']} 个关联文件。")
        if args.bundle:
            records = payload["artifacts"] + payload["source_files"] + [file_record(p) for p in (json_path, md_path)]
            count = write_bundle(args.bundle, records)
            print(f"已导出 {count} 个文件到 {args.bundle}")
        return 0
    outdir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(markdown, encoding="utf-8")
    print(json.dumps(payload["counts"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
