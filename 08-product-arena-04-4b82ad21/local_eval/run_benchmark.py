#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark for Challenge 08 (Intro & Related Work)."""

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
from intro_auditor import audit_intro_related, index_materials  # noqa: E402


def run_eval() -> Dict[str, Any]:
    c1 = CASES / "intro_sim_01"
    (c1 / "input").mkdir(parents=True, exist_ok=True)
    (c1 / "work").mkdir(parents=True, exist_ok=True)
    (c1 / "output").mkdir(parents=True, exist_ok=True)

    materials = {
        "literature": [
            {"ref_id": "R1", "authors": "Smith et al.", "year": 2023, "title": "Rule-Based Column Ordering", "method_route": "Geometric rules", "limitation": "Breaks on mid-page spanning captions"},
            {"ref_id": "R2", "authors": "Lee et al.", "year": 2024, "title": "VLM End-to-End Document Parsing", "method_route": "Vision-language models", "limitation": "High GPU memory and slow inference"},
        ],
        "own_work": [
            {"evidence_id": "E1", "description": "Spanning-aware XY-cut achieves 1.00 pairwise order accuracy in 0.26s CPU runtime"},
        ],
    }
    mat_file = c1 / "input" / "materials.json"
    mat_file.write_text(json.dumps(materials, ensure_ascii=False, indent=2), encoding="utf-8")
    case_json = {
        "case_id": "intro-sim-01",
        "output_contract": {
            "required_fields": ["case_id", "status", "introduction_text", "related_work_text", "related_work_groups", "research_gaps", "contributions", "uncertainty", "change_log"]
        },
    }
    (c1 / "input" / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")

    idx_path = c1 / "work" / "material_index.json"
    midx = index_materials(mat_file)
    idx_path.write_text(json.dumps(midx, ensure_ascii=False, indent=2), encoding="utf-8")

    # Baseline simulation: cliche opening, only 1 group (no thematic split), cites nonexistent [R99], unbacked contribution
    base_res = {
        "case_id": "intro-sim-01",
        "status": "success",
        "introduction_text": "In recent years, PDF parsing has attracted widespread attention [R99].",
        "related_work_text": "Smith [R1] used rules and Lee [R2] used VLMs.",
        "related_work_groups": [{"group_name": "All Papers", "ref_ids": ["R1", "R2"]}],
        "research_gaps": [{"gap_id": "G1", "description": "Needs better accuracy"}],
        "contributions": [{"claim": "Our method solves everything", "evidence_ids": []}],
        "uncertainty": [],
        "change_log": ["Baseline simulation"],
    }
    base_path = c1 / "work" / "baseline_result.json"
    base_path.write_text(json.dumps(base_res, ensure_ascii=False, indent=2), encoding="utf-8")
    base_audit = audit_intro_related(base_path, material_index_path=idx_path, case_path=c1 / "input" / "case.json")

    # With Skill
    skill_res = {
        "case_id": "intro-sim-01",
        "status": "success",
        "introduction_text": "Multi-column academic PDFs require accurate reading-order reconstruction without interleaving columns or leaking headers [R1].",
        "related_work_text": "Prior methods split into two lines: geometric heuristics [R1], which degrade on spanning captions, and vision-language models [R2], which incur prohibitive GPU latency under CPU container budgets.",
        "related_work_groups": [
            {"group_name": "Geometric Rule Parsers", "ref_ids": ["R1"], "comparison_dimensions": ["CPU runtime", "spanning-block handling"], "shared_limitations": ["Fail on mid-page spanning captions"]},
            {"group_name": "Vision-Language Document Models", "ref_ids": ["R2"], "comparison_dimensions": ["GPU requirement", "latency"], "shared_limitations": ["Exceed tight CPU budgets"]},
        ],
        "research_gaps": [
            {"gap_id": "G1", "description": "No CPU-lightweight layout parser resolves mid-page spanning blocks cleanly.", "derived_from_refs": ["R1", "R2"]},
        ],
        "contributions": [
            {"claim": "We propose a spanning-aware XY-cut parser reaching 1.00 pairwise order accuracy in 0.26s on CPU.", "evidence_ids": ["E1"]},
        ],
        "uncertainty": [{"item": "Evaluation on non-Latin three-column layouts", "reason": "Not yet covered by E1"}],
        "change_log": ["Indexed 2 refs + 1 internal evidence item.", "Audited via intro_auditor.py (0 errors, 0 warnings)."],
    }
    skill_path = c1 / "output" / "result.json"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    skill_audit = audit_intro_related(skill_path, material_index_path=idx_path, case_path=c1 / "input" / "case.json")

    # Regression: comma-separated bracket citation [R1, R99] must catch R99 as fabricated
    comma_path = c1 / "work" / "comma_tmp.json"
    comma_path.write_text(json.dumps({
        "case_id": "intro-sim-01",
        "status": "success",
        "introduction_text": "Methods [R1, R99] differ.",
        "related_work_text": "Compare R1 and R2.",
        "related_work_groups": [
            {"group_name": "G1", "ref_ids": ["R1"], "comparison_dimensions": ["a"], "shared_limitations": ["b"]},
            {"group_name": "G2", "ref_ids": ["R2"], "comparison_dimensions": ["a"], "shared_limitations": ["b"]},
        ],
        "research_gaps": [{"gap_id": "G1", "derived_from_refs": ["R1"]}],
        "contributions": [{"claim": "x", "evidence_ids": ["E1"]}],
        "uncertainty": [],
    }), encoding="utf-8")
    comma_audit = audit_intro_related(comma_path, material_index_path=idx_path, case_path=c1 / "input" / "case.json")
    comma_path.unlink(missing_ok=True)
    comma_caught = any("R99" in e for e in comma_audit["errors"])

    passed = (
        (not base_audit["valid"])
        and base_audit["error_count"] >= 4
        and base_audit["warning_count"] >= 2
        and comma_caught
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
        and skill_audit["literature_coverage_ratio"] == 1.0
    )
    summary = {"baseline_audit": base_audit, "with_skill_audit": skill_audit, "all_checks_passed": passed}
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
