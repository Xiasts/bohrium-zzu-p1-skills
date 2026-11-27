#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark & adversarial test for Challenge 02 (Literature Translation)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skill" / "scripts"
CASES = Path(__file__).resolve().parent / "cases"

sys.path.insert(0, str(SCRIPTS))
from segment_document import segment_document  # noqa: E402
from verify_translation import verify_translation_result  # noqa: E402


def build_cases() -> None:
    c1 = CASES / "trans_sim_01"
    (c1 / "input").mkdir(parents=True, exist_ok=True)
    (c1 / "work").mkdir(parents=True, exist_ok=True)
    (c1 / "output").mkdir(parents=True, exist_ok=True)

    paper_md = """# Title: Graph Neural Networks for Catalyst Discovery

Abstract: We propose a Graph Neural Network (GNN) framework for predicting adsorption energies. The GNN reduces Root Mean Square Error (RMSE) to 0.14 eV, representing a 28.4% improvement over baseline [1].

## 1. Introduction

Traditional DFT pipelines do not scale to 10000 candidate alloys without surrogate screening [2]. As illustrated in Fig. 1, our GNN requires only atomic coordinates and does not rely on hand-crafted descriptors.

## 2. Results

Table 1 shows that RMSE stays below 0.15 eV across all 3 test splits [1]. However, accuracy decreases when coordination numbers are omitted.
"""
    src_file = c1 / "input" / "paper.md"
    src_file.write_text(paper_md, encoding="utf-8")
    case_json = {
        "case_id": "trans-sim-01",
        "input_file": str(src_file),
        "target_language": "zh-CN",
        "output_contract": {
            "required_fields": [
                "case_id",
                "status",
                "glossary",
                "bilingual_paragraphs",
                "verification_report",
                "uncertainty",
                "change_log",
            ]
        },
    }
    (c1 / "input" / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")
    (c1 / "input" / "task.md").write_text("Translate the paper into Chinese with locked terminology and paragraph-level verification.", encoding="utf-8")


def run_eval() -> Dict[str, Any]:
    build_cases()
    c1 = CASES / "trans_sim_01"
    src_file = c1 / "input" / "paper.md"
    seg_path = c1 / "work" / "segmented_doc.json"

    seg = segment_document(src_file, max_words_per_chunk=120)
    seg_path.write_text(json.dumps(seg, ensure_ascii=False, indent=2), encoding="utf-8")
    paras = seg["paragraphs"]

    # Check candidate term extraction caught GNN and RMSE
    term_abbrs = {t.get("abbreviation") for t in seg.get("candidate_terms", [])}
    terms_caught = {"GNN", "RMSE"}.issubset(term_abbrs)

    glossary = [
        {"term_en": "Graph Neural Network", "term_zh": "图神经网络", "aliases": ["GNN"], "first_seen": "P002", "source": "auto_extracted"},
        {"term_en": "GNN", "term_zh": "图神经网络", "aliases": ["GNN"], "first_seen": "P002", "source": "auto_extracted"},
        {"term_en": "Root Mean Square Error", "term_zh": "均方根误差", "aliases": ["RMSE"], "first_seen": "P002", "source": "auto_extracted"},
        {"term_en": "RMSE", "term_zh": "均方根误差", "aliases": ["RMSE"], "first_seen": "P002", "source": "auto_extracted"},
    ]

    # Simulated Baseline (typical LLM failure: inconsistent GNN translation '图网络' in P004, dropped [2] and negation 'without' in P004, dropped '0.15' in P006)
    baseline_res = {
        "case_id": "trans-sim-01",
        "status": "success",
        "glossary": glossary,
        "bilingual_paragraphs": [
            {"para_id": "P001", "original": paras[0]["text"], "translation": "# 标题：用于催化剂发现的图神经网络"},
            {"para_id": "P002", "original": paras[1]["text"], "translation": "摘要：我们提出一种用于预测吸附能的图神经网络框架，将均方根误差降至 0.14 eV，较基线提升 28.4% [1]。"},
            {"para_id": "P003", "original": paras[2]["text"], "translation": "## 1. 引言"},
            {"para_id": "P004", "original": paras[3]["text"], "translation": "传统 DFT 流程能扩展到 10000 种候选合金并结合代理筛选。如图 1 所示，该图网络仅需原子坐标并依赖人工描述符。"},
            {"para_id": "P005", "original": paras[4]["text"], "translation": "## 2. 结果"},
            {"para_id": "P006", "original": paras[5]["text"], "translation": "表 1 表明所有测试集上的误差均保持较低水平 [1]。但当缺少配位数时精度会下降。"},
        ],
        "verification_report": {},
        "uncertainty": [],
        "change_log": ["Simulated baseline without Skill guard"],
    }
    base_path = c1 / "work" / "baseline_result.json"
    base_path.write_text(json.dumps(baseline_res, ensure_ascii=False, indent=2), encoding="utf-8")
    base_audit = verify_translation_result(base_path, segmented_path=seg_path, case_path=c1 / "input" / "case.json")

    # With Skill (locked glossary + verifier feedback fixed)
    skill_res = {
        "case_id": "trans-sim-01",
        "status": "success",
        "glossary": glossary,
        "bilingual_paragraphs": [
            {"para_id": "P001", "section": paras[0]["section"], "original": paras[0]["text"], "translation": "# 标题：用于催化剂发现的图神经网络", "back_refs": ["P001"], "uncertainty": "低"},
            {"para_id": "P002", "section": paras[1]["section"], "original": paras[1]["text"], "translation": "摘要：我们提出了一种用于预测吸附能的图神经网络（GNN）框架。该图神经网络将均方根误差（RMSE）降低至 0.14 eV，相较基线提升 28.4% [1]。", "back_refs": ["[1]", "0.14 eV", "28.4%"], "uncertainty": "低"},
            {"para_id": "P003", "section": paras[2]["section"], "original": paras[2]["text"], "translation": "## 1. 引言", "back_refs": ["P003"], "uncertainty": "低"},
            {"para_id": "P004", "section": paras[3]["section"], "original": paras[3]["text"], "translation": "在没有代理筛选的情况下，传统 DFT 流程无法扩展至 10000 种候选合金 [2]。如图 1 所示，我们的图神经网络仅需原子坐标，并不依赖人工设计的描述符。", "back_refs": ["[2]", "Fig. 1 -> 图 1", "10000"], "uncertainty": "低"},
            {"para_id": "P005", "section": paras[4]["section"], "original": paras[4]["text"], "translation": "## 2. 结果", "back_refs": ["P005"], "uncertainty": "低"},
            {"para_id": "P006", "section": paras[5]["section"], "original": paras[5]["text"], "translation": "表 1 显示在全部 3 个测试划分上，均方根误差均保持在 0.15 eV 以下 [1]。然而，当省略配位数时准确率会下降。", "back_refs": ["Table 1 -> 表 1", "0.15 eV", "3", "[1]"], "uncertainty": "低"},
        ],
        "verification_report": {"terminology_consistency_rate": 1.0, "fact_alignment_issues": []},
        "uncertainty": [],
        "change_log": [
            "Segmented via segment_document.py (6 paragraphs).",
            "Locked glossary terms GNN->图神经网络, RMSE->均方根误差.",
            "Verified via verify_translation.py (0 errors, 0 warnings).",
        ],
    }
    skill_path = c1 / "output" / "result.json"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    skill_audit = verify_translation_result(skill_path, segmented_path=seg_path, case_path=c1 / "input" / "case.json")

    # Adversarial check: missing file + missing paragraph + wrong case_id
    missing_seg = segment_document(CASES / "nonexistent_trans.md")
    bad_path = c1 / "work" / "bad_trans_tmp.json"
    bad_path.write_text(json.dumps({"case_id": "bad", "status": "success", "bilingual_paragraphs": [{"para_id": "P001", "original": "x", "translation": ""}]}), encoding="utf-8")
    bad_audit = verify_translation_result(bad_path, segmented_path=seg_path, case_path=c1 / "input" / "case.json")
    bad_path.unlink(missing_ok=True)

    # Edge regression checks: CJK "如图1所示", scientific notation "1e-4", Eq.(1) -> 式(1)
    edge_path = c1 / "work" / "edge_trans_tmp.json"
    edge_path.write_text(json.dumps({
        "case_id": "trans-sim-01",
        "status": "success",
        "glossary": [],
        "bilingual_paragraphs": [
            {"para_id": "P001", "original": "See Fig. 1 and Eq. (1) with lr=1e-4.", "translation": "如图1所示，式(1)中学习率为1e-4。"},
        ],
        "uncertainty": [],
    }, ensure_ascii=False), encoding="utf-8")
    edge_audit = verify_translation_result(edge_path, case_path=c1 / "input" / "case.json")
    edge_path.unlink(missing_ok=True)
    # Force-verify all fields missing error wasn't counted as alignment issue
    edge_align_ok = len(edge_audit["metrics"]["fact_alignment_issues"]) == 0

    passed = (
        terms_caught
        and (not base_audit["valid"])
        and base_audit["metrics"]["terminology_consistency_rate"] < 1.0
        and len(base_audit["metrics"]["fact_alignment_issues"]) >= 3
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
        and skill_audit["metrics"]["terminology_consistency_rate"] == 1.0
        and len(skill_audit["metrics"]["fact_alignment_issues"]) == 0
        and edge_align_ok
        and missing_seg["status"] == "missing_file"
        and (not bad_audit["valid"]) and bad_audit["error_count"] >= 6
    )
    summary = {
        "terms_auto_extracted": sorted(x for x in term_abbrs if x),
        "baseline_audit": base_audit,
        "with_skill_audit": skill_audit,
        "adversarial": {"missing_file": missing_seg["status"], "bad_errors": bad_audit["error_count"]},
        "all_checks_passed": passed,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
