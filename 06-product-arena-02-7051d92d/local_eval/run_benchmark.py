#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark for Challenge 06 (Academic Language Polishing)."""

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
from polish_auditor import audit_polishing, export_diff_artifacts, index_manuscript  # noqa: E402


def run_eval() -> Dict[str, Any]:
    c1 = CASES / "polish_sim_01"
    (c1 / "input").mkdir(parents=True, exist_ok=True)
    (c1 / "work").mkdir(parents=True, exist_ok=True)
    (c1 / "output").mkdir(parents=True, exist_ok=True)

    draft = """These results suggests that our graph net may reduce MAE by 14.5% under low-temperature settings [1]. In Fig. 2, we observes a lot of noise when batch size equals 8."""
    src_file = c1 / "input" / "draft.md"
    src_file.write_text(draft, encoding="utf-8")
    case_json = {
        "case_id": "polish-sim-01",
        "input_file": str(src_file),
        "output_contract": {
            "required_fields": ["case_id", "status", "glossary", "polished_text", "edits", "uncertainty", "change_log"]
        },
    }
    (c1 / "input" / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")

    idx_path = c1 / "work" / "manuscript_index.json"
    idx_data = index_manuscript(src_file)
    idx_path.write_text(json.dumps(idx_data, ensure_ascii=False, indent=2), encoding="utf-8")

    # Baseline simulation: removes 'may' and adds 'proves', drops '[1]', changes 14.5% -> 15%, keeps disallowed 'graph net'
    base_res = {
        "case_id": "polish-sim-01",
        "status": "success",
        "glossary": [{"preferred": "graph neural network", "disallowed_variants": ["graph net"]}],
        "polished_text": "These results prove that the graph net reduces MAE by 15% under low-temperature settings. In Fig. 2, substantial noise is observed when batch size equals 8.",
        "edits": [
            {
                "sent_id": "S001",
                "original": idx_data["sentences"][0]["text"],
                "revised": "These results prove that the graph net reduces MAE by 15% under low-temperature settings.",
                "edit_type": "style",
                "rationale": "Rewrote for punchy tone",
            },
            {
                "sent_id": "S002",
                "original": idx_data["sentences"][1]["text"],
                "revised": "In Fig. 2, substantial noise is observed when batch size equals 8.",
                "edit_type": "register",
                "rationale": "Removed colloquial 'a lot of'",
            },
        ],
        "uncertainty": [],
        "change_log": ["Simulated unconstrained baseline rewrite"],
    }
    base_path = c1 / "work" / "baseline_result.json"
    base_path.write_text(json.dumps(base_res, ensure_ascii=False, indent=2), encoding="utf-8")
    base_audit = audit_polishing(base_path, index_path=idx_path, case_path=c1 / "input" / "case.json")

    # With Skill
    skill_res = {
        "case_id": "polish-sim-01",
        "status": "success",
        "glossary": [{"preferred": "graph neural network", "disallowed_variants": ["graph net"]}],
        "polished_text": "These results suggest that the proposed graph neural network may reduce MAE by 14.5% under low-temperature settings [1]. In Fig. 2, substantial noise is observed when the batch size is 8.",
        "edits": [
            {
                "sent_id": "S001",
                "original": idx_data["sentences"][0]["text"],
                "revised": "These results suggest that the proposed graph neural network may reduce MAE by 14.5% under low-temperature settings [1].",
                "edit_type": "grammar+terminology",
                "rationale": "Corrected subject-verb agreement ('suggests'->'suggest'), standardized 'graph net'->'graph neural network', preserved hedge 'may', figure 14.5%, and citation [1].",
                "risk_flag": "none",
            },
            {
                "sent_id": "S002",
                "original": idx_data["sentences"][1]["text"],
                "revised": "In Fig. 2, substantial noise is observed when the batch size is 8.",
                "edit_type": "grammar+register",
                "rationale": "Corrected 'we observes' and replaced informal 'a lot of' while keeping Fig. 2 and batch size 8.",
                "risk_flag": "none",
            },
        ],
        "uncertainty": [{"item": "Exact temperature threshold of 'low-temperature settings'", "reason": "Not numerically specified in draft"}],
        "change_log": ["Indexed 2 sentences via polish_auditor.py", "Audited qualifier, number, citation, and terminology conservation (0 errors)."],
    }
    skill_path = c1 / "output" / "result.json"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    skill_audit = audit_polishing(skill_path, index_path=idx_path, case_path=c1 / "input" / "case.json")

    missing_idx = index_manuscript(CASES / "missing_draft.md")

    # Regression: Fig. 1 -> Table 1 swap and capitalized "Graph net" must be caught
    swap_path = c1 / "work" / "swap_tmp.json"
    swap_path.write_text(json.dumps({
        "case_id": "polish-sim-01",
        "status": "success",
        "glossary": [{"preferred": "graph neural network", "disallowed_variants": ["graph net"]}],
        "polished_text": "Graph net shows Table 1 results.",
        "edits": [{"sent_id": "S001", "original": "See Fig. 1.", "revised": "See Table 1.", "edit_type": "x", "rationale": "y"}],
        "uncertainty": [],
    }), encoding="utf-8")
    swap_audit = audit_polishing(swap_path, case_path=c1 / "input" / "case.json")
    swap_path.unlink(missing_ok=True)
    swap_caught = any(ci["issue"] == "fig_tab_eq_mismatch" for ci in swap_audit["conservation_issues"]) and len(swap_audit["terminology_mismatches"]) == 1

    # Regression 2: Fixing "12.5 %" -> "12.5%" and condensing redundant hedges "may possibly suggest" -> "suggests" must NOT false-error;
    # stripping ALL hedges ("may possibly suggest" -> "proves" or "shows") MUST still trigger error!
    edge_path = c1 / "work" / "edge_tmp.json"
    edge_path.write_text(json.dumps({
        "case_id": "polish-sim-01",
        "status": "success",
        "glossary": [],
        "polished_text": "These results suggest a 12.5% drop under these conditions.",
        "edits": [{"sent_id": "S001", "original": "These results may possibly suggest a 12.5 % drop.", "revised": "These results suggest a 12.5% drop.", "edit_type": "conciseness", "rationale": "Condensed redundant double hedge and fixed % spacing."}],
        "uncertainty": [],
        "change_log": ["Regression test"],
    }, ensure_ascii=False), encoding="utf-8")
    edge_audit = audit_polishing(edge_path, case_path=c1 / "input" / "case.json")
    edge_path.unlink(missing_ok=True)
    no_false_positive = edge_audit["valid"] and edge_audit["error_count"] == 0

    # Regression 3: Multi-format indexing (.json input + Chinglish + US/UK + undefined acronym) + export-diff
    diag_json = c1 / "work" / "diag_tmp.json"
    diag_json.write_text(json.dumps({"manuscript": "With the rapid development of AI, our XYZM method optimize model behavior and optimise modelling accuracy."}), encoding="utf-8")
    diag_idx = index_manuscript(diag_json)
    diag_json.unlink(missing_ok=True)
    diag_caught = (
        len(diag_idx["chinglish_or_wordy_hits"]) >= 1
        and any(a["acronym"] == "XYZM" for a in diag_idx["undefined_acronyms"])
        and any(s["type"] == "us_uk_mix" for s in diag_idx["style_inconsistencies"])
    )
    diff_exp = export_diff_artifacts(skill_path, c1 / "output")
    diff_ok = (c1 / "output" / "polished_manuscript.md").is_file() and (c1 / "output" / "revision_diff.md").is_file()

    passed = (
        idx_data["total_sentences"] == 2
        and (not base_audit["valid"])
        and len(base_audit["conservation_issues"]) >= 3
        and len(base_audit["terminology_mismatches"]) >= 1
        and swap_caught
        and no_false_positive
        and diag_caught
        and diff_ok
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
        and missing_idx["status"] == "missing_file"
    )
    summary = {
        "baseline_audit": base_audit,
        "with_skill_audit": skill_audit,
        "regression_no_false_positive": no_false_positive,
        "regression_diagnostics": diag_caught,
        "diff_export": diff_exp,
        "missing_file_status": missing_idx["status"],
        "all_checks_passed": passed,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
