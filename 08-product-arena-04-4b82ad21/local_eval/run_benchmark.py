#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark for Challenge 08 (Intro & Related Work)."""

from __future__ import annotations

import json
import subprocess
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
    inp = c1 / "input"
    inp.mkdir(parents=True, exist_ok=True)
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
    mat_file = inp / "materials.json"
    mat_file.write_text(json.dumps(materials, ensure_ascii=False, indent=2), encoding="utf-8")

    # Prompt/contract files containing fake [R88] and E99 that MUST be excluded (0 refs/evidence from prompt!)
    task_prompt_text = (
        "# Task\nWrite /app/output/result.json matching /input/case.json output_contract.\n"
        "- [R88] Fake prompt citation (2025)\n- [E99] Fake prompt evidence item\n"
    )
    (inp / "task.md").write_text(task_prompt_text, encoding="utf-8")
    prompt_copy = inp / "copied_prompt.md"
    prompt_copy.write_text(task_prompt_text, encoding="utf-8")

    case_json = {
        "case_id": "intro-sim-01",
        "materials": "Fake embedded [R77] prompt reference (2025) should be ignored.",
        "output_contract": {
            "required_fields": [
                "case_id", "status", "introduction_text", "related_work_text",
                "related_work_groups", "research_gaps", "contributions",
                "uncertainty", "change_log",
            ]
        },
    }
    (inp / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")

    idx_path = c1 / "work" / "material_index.json"
    midx = index_materials(inp)
    idx_path.write_text(json.dumps(midx, ensure_ascii=False, indent=2), encoding="utf-8")
    prompt_copy.unlink(missing_ok=True)

    excluded_names = {e["file"] for e in midx.get("files_excluded", [])}
    prompt_exclusion_ok = (
        set(midx["literature_ids"]) == {"R1", "R2"}
        and midx["own_evidence_ids"] == ["E1"]
        and "R88" not in midx["literature_ids"]
        and "R77" not in midx["literature_ids"]
        and "E99" not in midx["own_evidence_ids"]
        and {"case.json", "task.md", "copied_prompt.md"} <= excluded_names
    )

    # Baseline simulation: cliche opening, only 1 group, cites nonexistent [R99], empty contributions/gaps issues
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
    # Default mode: non-blocking (valid=True with warnings) when contract & JSON are valid
    base_audit_default = audit_intro_related(base_path, material_index_path=idx_path, case_path=inp / "case.json", strict=False)
    # Strict mode: promotes heuristic violations to errors
    base_audit_strict = audit_intro_related(base_path, material_index_path=idx_path, case_path=inp / "case.json", strict=True)

    # Contract failure check: missing required field / case_id mismatch / bad status MUST exit 1 without --strict
    bad_contract = c1 / "work" / "bad_contract.json"
    bad_contract.write_text(json.dumps({"case_id": "wrong-id", "status": "bogus"}), encoding="utf-8")
    contract_proc = subprocess.run(
        [sys.executable, "-B", str(SCRIPTS / "intro_auditor.py"), "audit", "--result", str(bad_contract), "--case", str(inp / "case.json")],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    bad_contract.unlink(missing_ok=True)
    contract_fails_rc1 = contract_proc.returncode == 1

    # With Skill: includes [0, 1] and [Table 1] math/table safety, evidence_table, citation_check, prose-only
    skill_res = {
        "case_id": "intro-sim-01",
        "status": "success",
        "introduction_text": (
            "Multi-column academic PDFs require accurate reading-order reconstruction on normalized [0, 1] "
            "layout scores without interleaving columns [R1], as summarized in [Table 1] and [Fig. 2]."
        ),
        "related_work_text": (
            "Prior methods split into two lines: geometric heuristics [R1], which degrade on spanning captions, "
            "and vision-language models [R2], which incur prohibitive GPU latency under CPU container budgets."
        ),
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
        "evidence_table": [
            {"contribution_id": "C1", "claim": "Spanning-aware XY-cut reaches 1.00 accuracy in 0.26s CPU.", "evidence_ids": ["E1"], "source_file": "materials.json", "status": "verified"},
        ],
        "citation_check": {"cited_refs": ["R1", "R2"], "all_valid": True},
        "uncertainty": [{"item": "Evaluation on non-Latin three-column layouts", "reason": "Not yet covered by E1"}],
        "change_log": ["Indexed 2 refs + 1 internal evidence item (0 prompt items).", "Audited via intro_auditor.py (0 errors, 0 warnings)."],
    }
    skill_path = c1 / "output" / "result.json"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    skill_audit = audit_intro_related(skill_path, material_index_path=idx_path, case_path=inp / "case.json", strict=True)

    # Regression 1: comma-separated bracket citation [R1, R99] caught in strict mode, while [-1, 1] and [Table 1] pass
    comma_path = c1 / "work" / "comma_tmp.json"
    comma_path.write_text(json.dumps({
        "case_id": "intro-sim-01",
        "status": "success",
        "introduction_text": "Methods [R1, R99] differ over [-1, 1] as in [Table 1].",
        "related_work_text": "Compare R1 and R2.",
        "related_work_groups": [
            {"group_name": "G1", "ref_ids": ["R1"], "comparison_dimensions": ["a"], "shared_limitations": ["b"]},
            {"group_name": "G2", "ref_ids": ["R2"], "comparison_dimensions": ["a"], "shared_limitations": ["b"]},
        ],
        "research_gaps": [{"gap_id": "G1", "derived_from_refs": ["R1"]}],
        "contributions": [{"claim": "x", "evidence_ids": ["E1"]}],
        "evidence_table": [{"contribution_id": "C1", "evidence_ids": ["E1"]}],
        "citation_check": {"cited_refs": ["R1", "R2"]},
        "uncertainty": [],
        "change_log": ["Regression check"],
    }), encoding="utf-8")
    comma_audit = audit_intro_related(comma_path, material_index_path=idx_path, case_path=inp / "case.json", strict=True)
    comma_path.unlink(missing_ok=True)
    comma_caught = any("R99" in e for e in comma_audit["errors"]) and not any("Table" in e or "-1" in e for e in comma_audit["errors"])

    # Regression 2: Thin case (no empirical metrics) -> non-empty contributions with [AUTHOR CHECK] placeholder + evidence_table passes strict
    thin_path = c1 / "work" / "thin_tmp.json"
    thin_path.write_text(json.dumps({
        "case_id": "intro-sim-01",
        "status": "partial",
        "introduction_text": "Bounds lie in [0, 1] per [R1].",
        "related_work_text": "Geometric [R1] vs neural [R2].",
        "related_work_groups": [
            {"group_name": "G1", "ref_ids": ["R1"], "comparison_dimensions": ["a"], "shared_limitations": ["b"]},
            {"group_name": "G2", "ref_ids": ["R2"], "comparison_dimensions": ["a"], "shared_limitations": ["b"]},
        ],
        "research_gaps": [{"gap_id": "G1", "derived_from_refs": ["R1", "R2"]}],
        "contributions": [{"claim": "Proposed layout graph module [AUTHOR CHECK: confirm runtime/F1].", "evidence_ids": ["[AUTHOR CHECK]"]}],
        "evidence_table": [{"contribution_id": "C1", "evidence_ids": ["[AUTHOR CHECK]"], "status": "[AUTHOR CHECK]"}],
        "citation_check": {"cited_refs": ["R1", "R2"], "all_valid": True},
        "uncertainty": [{"item": "Empirical metrics", "reason": "Not yet provided"}],
        "change_log": ["Thin-case [AUTHOR CHECK] check"],
    }), encoding="utf-8")
    thin_audit = audit_intro_related(thin_path, material_index_path=idx_path, case_path=inp / "case.json", strict=True)
    thin_path.unlink(missing_ok=True)
    thin_ok = thin_audit["valid"] and thin_audit["error_count"] == 0 and thin_audit["warning_count"] == 0

    # Check v4.0 reference library completeness & synthetic example labeling
    skill_dir = ROOT / "skill"
    refs_dir = skill_dir / "references"
    required_refs = [
        "CARS_AND_TAXONOMY_TEMPLATES.md",
        "GOOD_VS_BAD_FEW_SHOT.md",
        "EVIDENCE_AND_CITATION_BINDING.md",
        "FAILURE_MODES_AND_THIN_CASES.md",
        "WORKED_EXAMPLE_FULL.md",
        "INTRO_RELATED_WORK_GUIDE.md",
        "USAGE.md",
        "EXAMPLES.md",
        "FALLBACK_PLAYBOOK.md",
    ]
    skill_md_txt = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    worked_txt = (refs_dir / "WORKED_EXAMPLE_FULL.md").read_text(encoding="utf-8") if (refs_dir / "WORKED_EXAMPLE_FULL.md").is_file() else ""
    v4_bundle_ok = (
        "version: 4.0.0" in skill_md_txt
        and "/skills/weekly-skill/scripts/intro_auditor.py" in skill_md_txt
        and "${SKILL_DIR}" not in skill_md_txt
        and all((refs_dir / r).is_file() for r in required_refs)
        and "【合成教学示例 / SYNTHETIC EXAMPLE】" in worked_txt
    )

    passed = (
        prompt_exclusion_ok
        and v4_bundle_ok
        and base_audit_default["valid"]
        and base_audit_default["warning_count"] >= 5
        and (not base_audit_strict["valid"])
        and base_audit_strict["error_count"] >= 5
        and contract_fails_rc1
        and comma_caught
        and thin_ok
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
        and skill_audit["literature_coverage_ratio"] == 1.0
    )
    summary = {
        "prompt_exclusion_ok": prompt_exclusion_ok,
        "v4_bundle_ok": v4_bundle_ok,
        "contract_fails_rc1": contract_fails_rc1,
        "comma_citation_and_math_safe": comma_caught,
        "thin_case_author_check_ok": thin_ok,
        "baseline_audit_default": base_audit_default,
        "baseline_audit_strict": base_audit_strict,
        "with_skill_audit": skill_audit,
        "all_checks_passed": passed,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
