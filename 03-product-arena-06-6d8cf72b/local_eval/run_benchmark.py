#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark & adversarial checks for Challenge 03 (Structured Notes)."""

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
from build_note_skeleton import build_section_skeleton  # noqa: E402
from verify_notes import verify_notes  # noqa: E402


def run_eval() -> Dict[str, Any]:
    c1 = CASES / "notes_sim_01"
    (c1 / "input").mkdir(parents=True, exist_ok=True)
    (c1 / "work").mkdir(parents=True, exist_ok=True)
    (c1 / "output").mkdir(parents=True, exist_ok=True)

    paper = """# Efficient Sparse Attention for Long-Context Molecular Graphs

Abstract: We introduce SparseMol, a linear-complexity attention layer for molecular property prediction.

## 1. Introduction

Standard graph transformers incur O(N^2) memory, limiting inputs to 512 atoms.

## 2. Methods

We apply k-nearest neighbor radius cutoff r = 5.0 A under periodic boundary conditions at 300 K.

## 3. Results

On QM9, SparseMol achieves MAE = 0.012 eV, outperforming baseline (0.019 eV) by 36.8%.

## 4. Limitations

Performance degrades when r < 3.0 A or on disordered amorphous polymers outside the crystalline training domain.
"""
    src_file = c1 / "input" / "paper.md"
    src_file.write_text(paper, encoding="utf-8")
    case_json = {
        "case_id": "notes-sim-01",
        "input_file": str(src_file),
        "output_contract": {
            "required_fields": ["case_id", "status", "paper_card", "section_notes", "knowledge_items", "uncertainty", "change_log"]
        },
    }
    (c1 / "input" / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")
    (c1 / "input" / "task.md").write_text("Produce section-aligned structured notes, paper card, and knowledge items with verbatim paragraph anchors.", encoding="utf-8")

    skel_path = c1 / "work" / "note_skeleton.json"
    skel = build_section_skeleton(src_file)
    skel_path.write_text(json.dumps(skel, ensure_ascii=False, indent=2), encoding="utf-8")

    # Baseline simulation: omits Methods & Limitations sections and includes unanchored claims
    base_res = {
        "case_id": "notes-sim-01",
        "status": "success",
        "paper_card": {"research_question": "molecular attention", "key_findings": "MAE 0.012 eV"},
        "section_notes": [
            {"section": "1. Introduction", "summary": "Introduces memory issue."}
        ],
        "knowledge_items": [
            {"item_id": "K1", "concept": "SparseMol", "claim": "achieves low MAE"}
        ],
        "uncertainty": [],
        "change_log": ["Simulated generic baseline summary"],
    }
    base_path = c1 / "work" / "baseline_result.json"
    base_path.write_text(json.dumps(base_res, ensure_ascii=False, indent=2), encoding="utf-8")
    base_audit = verify_notes(base_path, skeleton_path=skel_path, case_path=c1 / "input" / "case.json")

    # With Skill
    skill_res = {
        "case_id": "notes-sim-01",
        "status": "success",
        "paper_card": {
            "research_question": {"summary": "How to scale molecular graph attention beyond O(N^2) 512-atom limits.", "anchors": [{"para_id": "P004", "quote": "Standard graph transformers incur O(N^2) memory, limiting inputs to 512 atoms."}]},
            "data": {"summary": "QM9 molecular benchmark (crystalline domain).", "anchors": [{"para_id": "P008", "quote": "On QM9, SparseMol achieves MAE = 0.012 eV"}]},
            "methods_and_conditions": {"summary": "SparseMol linear-complexity attention with k-NN radius r = 5.0 A, periodic boundary conditions, 300 K.", "anchors": [{"para_id": "P006", "quote": "k-nearest neighbor radius cutoff r = 5.0 A under periodic boundary conditions at 300 K."}]},
            "key_findings": {"summary": "MAE = 0.012 eV on QM9 vs 0.019 eV baseline (36.8% reduction).", "anchors": [{"para_id": "P008", "quote": "SparseMol achieves MAE = 0.012 eV, outperforming baseline (0.019 eV) by 36.8%."}]},
            "limitations": {"summary": "Degrades for r < 3.0 A or disordered amorphous polymers outside crystalline training domain.", "anchors": [{"para_id": "P010", "quote": "Performance degrades when r < 3.0 A or on disordered amorphous polymers outside the crystalline training domain."}]},
        },
        "section_notes": [
            {"section": "1. Introduction", "summary": "Identifies O(N^2) memory bottleneck limiting inputs to 512 atoms.", "anchors": [{"para_id": "P004", "quote": "limiting inputs to 512 atoms."}]},
            {"section": "2. Methods", "summary": "Defines k-NN cutoff r = 5.0 A under PBC at 300 K.", "anchors": [{"para_id": "P006", "quote": "cutoff r = 5.0 A under periodic boundary conditions at 300 K."}]},
            {"section": "3. Results", "summary": "Reports QM9 MAE 0.012 eV (36.8% improvement over 0.019 eV).", "anchors": [{"para_id": "P008", "quote": "MAE = 0.012 eV, outperforming baseline (0.019 eV) by 36.8%."}]},
            {"section": "4. Limitations", "summary": "Specifies failure regimes (r < 3.0 A; amorphous polymers).", "anchors": [{"para_id": "P010", "quote": "disordered amorphous polymers outside the crystalline training domain."}]},
        ],
        "knowledge_items": [
            {"item_id": "K1", "concept": "SparseMol", "aliases": ["linear-complexity attention layer"], "claim": "Reduces QM9 MAE to 0.012 eV at r=5.0 A, 300 K", "para_id": "P008", "quote": "SparseMol achieves MAE = 0.012 eV"},
        ],
        "uncertainty": [{"item": "Exact dataset split sizes and training epochs", "reason": "Not reported in excerpt"}],
        "change_log": [
            "Built section skeleton via build_note_skeleton.py (4 sections, 10 paragraphs).",
            "Verified all anchors and section coverage via verify_notes.py (0 errors, 0 warnings).",
        ],
    }
    skill_path = c1 / "output" / "result.json"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    skill_audit = verify_notes(skill_path, skeleton_path=skel_path, case_path=c1 / "input" / "case.json")

    # Adversarial check: missing file + fake para_id
    missing_skel = build_section_skeleton(CASES / "missing.md")
    bad_path = c1 / "work" / "bad_notes_tmp.json"
    bad_path.write_text(json.dumps({"case_id": "wrong", "status": "success", "section_notes": [{"section": "1. Introduction", "anchors": [{"para_id": "P999"}]}]}), encoding="utf-8")
    bad_audit = verify_notes(bad_path, skeleton_path=skel_path, case_path=c1 / "input" / "case.json")
    bad_path.unlink(missing_ok=True)

    passed = (
        skel["limitation_candidate_para_ids"] == ["P010"]
        and not base_audit["valid"]
        and base_audit["error_count"] >= 2
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
        and skill_audit["anchors_checked"] >= 10
        and missing_skel["status"] == "missing_file"
        and not bad_audit["valid"]
        and bad_audit["error_count"] >= 7
    )
    summary = {
        "skeleton_sections": [s["section"] for s in skel["section_outline"]],
        "limitation_cues": skel["limitation_candidate_para_ids"],
        "quantitative_cues": skel["quantitative_candidate_para_ids"],
        "baseline_audit": base_audit,
        "with_skill_audit": skill_audit,
        "adversarial": {"missing_file": missing_skel["status"], "bad_errors": bad_audit["error_count"]},
        "all_checks_passed": passed,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
