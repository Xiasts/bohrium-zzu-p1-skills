#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark & v3.0.0 feature test suite for Challenge 06 (Academic Language Polishing)."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skill" / "scripts"
CASES = Path(__file__).resolve().parent / "cases"

sys.path.insert(0, str(SCRIPTS))
from polish_auditor import audit_polishing, export_diff_artifacts, index_manuscript, verify_claim  # noqa: E402


def run_eval() -> Dict[str, Any]:
    failures: List[str] = []

    c1 = CASES / "polish_sim_01"
    (c1 / "input").mkdir(parents=True, exist_ok=True)
    (c1 / "work").mkdir(parents=True, exist_ok=True)
    (c1 / "output").mkdir(parents=True, exist_ok=True)

    draft = (
        "These results suggests that our graph net may reduce MAE by 14.5% under low-temperature settings [1]. "
        "In Fig. 2, we observes a lot of noise when batch size equals 8."
    )
    src_file = c1 / "input" / "draft.md"
    src_file.write_text(draft, encoding="utf-8")
    case_json = {
        "case_id": "polish-sim-01",
        "input_file": str(src_file),
        "output_contract": {
            "required_fields": ["case_id", "status", "glossary", "polished_text", "edits", "uncertainty", "change_log"]
        },
    }
    case_path = c1 / "input" / "case.json"
    case_path.write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")

    idx_path = c1 / "work" / "manuscript_index.json"
    idx_data = index_manuscript(src_file)
    idx_path.write_text(json.dumps(idx_data, ensure_ascii=False, indent=2), encoding="utf-8")

    # 1. Baseline simulation: strips 'may', adds 'proves', drops '[1]', alters 14.5% -> 15%, keeps disallowed 'graph net'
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
    base_lenient = audit_polishing(base_path, index_path=idx_path, case_path=case_path, strict=False)
    base_strict = audit_polishing(base_path, index_path=idx_path, case_path=case_path, strict=True)
    if not base_lenient["valid"] or base_strict["valid"] or len(base_strict["conservation_issues"]) < 3 or len(base_strict["terminology_mismatches"]) < 1:
        failures.append(f"Baseline lenient/strict audit check failed: lenient={base_lenient}, strict={base_strict}")

    # 2. With Skill (card-lite + clean polished_text + zero in-body comparison)
    skill_res = {
        "case_id": "polish-sim-01",
        "status": "success",
        "glossary": [{"preferred": "graph neural network", "disallowed_variants": ["graph net"]}],
        "polished_text": "These results suggest that the proposed graph neural network may reduce MAE by 14.5% under low-temperature settings [1]. In Fig. 2, substantial noise is observed when the batch size is 8.",
        "edits": [
            {
                "sent_id": "C001",
                "original": idx_data["sentences"][0]["text"],
                "revised": "These results suggest that the proposed graph neural network may reduce MAE by 14.5% under low-temperature settings [1].",
                "edit_type": "grammar+terminology",
                "rationale": "Fixed 'suggests'->'suggest', standardized 'graph net'->'graph neural network', preserved hedge 'may', 14.5%, and [1].",
                "risk_flag": "none",
            }
        ],
        "uncertainty": [{"item": "Exact temperature threshold of 'low-temperature settings'", "reason": "Not numerically specified in draft"}],
        "change_log": ["Route: short_excerpt; applied card-lite substantive edits with zero in-body comparison bloat."],
    }
    skill_path = c1 / "output" / "result.json"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")
    skill_audit = audit_polishing(skill_path, index_path=idx_path, case_path=case_path, strict=True)
    if not skill_audit["valid"] or skill_audit["error_count"] != 0 or skill_audit["warning_count"] != 0:
        failures.append(f"With-skill strict audit failed: {skill_audit}")

    # 3. Card-lite + sentence split/merge invariance (2 sentences merged or 1 split, only 1 partial edit card)
    with tempfile.TemporaryDirectory(prefix="ch06_v3_") as tmp:
        td = Path(tmp)
        split_src = td / "section.md"
        split_src.write_text(
            "With the rapid development of ML, our method achieves 92.4% accuracy at 300 K [1], and it may reduce latency by 12 ms [2]. "
            "Fig. 1 shows the loss curve. Table 2 lists ablation numbers.",
            encoding="utf-8",
        )
        split_idx = td / "split_idx.json"
        split_idx_data = index_manuscript(split_src)
        split_idx.write_text(json.dumps(split_idx_data, ensure_ascii=False, indent=2), encoding="utf-8")

        split_res_path = td / "split_res.json"
        split_res_path.write_text(json.dumps({
            "case_id": "split-01",
            "status": "success",
            "polished_text": (
                "Our method achieves 92.4% accuracy at 300 K [1]. "
                "Furthermore, it may reduce latency by 12 ms [2]. "
                "Fig. 1 shows the loss curve, while Table 2 lists the ablation results."
            ),
            "edits": [
                {
                    "sent_id": "C001",
                    "original": "With the rapid development of ML, our method achieves 92.4% accuracy at 300 K [1], and it may reduce latency by 12 ms [2].",
                    "revised": "Our method achieves 92.4% accuracy at 300 K [1]. Furthermore, it may reduce latency by 12 ms [2].",
                    "edit_type": "chinglish+split",
                    "rationale": "Removed opening cliché and split compound clause while preserving 92.4%, 300 K, 12 ms, [1], [2], and hedge 'may'.",
                }
            ],
            "uncertainty": [],
        }, ensure_ascii=False), encoding="utf-8")
        split_strict = audit_polishing(split_res_path, index_path=split_idx, strict=True)
        vc_split = verify_claim(split_idx_data["full_text"], json.loads(split_res_path.read_text(encoding="utf-8"))["polished_text"])
        if not split_strict["valid"] or not vc_split["conservation_ok"]:
            failures.append(f"Split/merge + partial card-lite failed: audit={split_strict}, vc={vc_split}")

        # 4. verify_claim detects unit swap (300 K -> 300 C), Fig->Table swap, and in-body comparison bloat
        vc_bad = verify_claim(
            "Accuracy is 92.4% at 300 K in Fig. 1 [1]. These results may hold.",
            "Accuracy is 92.4% at 300 C in Table 1. These results prove it.\n\n## Before vs After\nImproved fluency.",
            glossary=[{"preferred": "graph neural network", "disallowed_variants": ["graph net"]}],
        )
        iss_types = {i["issue"] for i in vc_bad["issues"]}
        if vc_bad["conservation_ok"] or not {"unit_mismatch", "fig_tab_eq_mismatch", "citation_mismatch", "all_hedging_stripped", "epistemic_overclaim_added"}.issubset(iss_types) or not vc_bad["comparison_bloat_hits"]:
            failures.append(f"verify_claim failed to detect expected violations: {vc_bad}")

        # 5. Boilerplate exclusion (task.md + case.json ignored when draft.md exists) + 3-way route detection
        bp_dir = td / "bp_dir"
        bp_dir.mkdir()
        (bp_dir / "draft.md").write_text("Reviewer #1: Please clarify 14.5%.\n\nResponse: We thank the reviewer for noting 14.5%.", encoding="utf-8")
        (bp_dir / "task.md").write_text("## Task Instructions\nSee output_contract and write /app/output/result.json.\nWith the rapid development of bogus text, 999% fail.", encoding="utf-8")
        (bp_dir / "case.json").write_text(json.dumps({"case_id": "bp-1", "prompt": "Polish text with 888% bogus metric", "output_contract": {"required": ["case_id", "status"]}}), encoding="utf-8")
        bp_idx = index_manuscript(bp_dir)
        if (
            bp_idx["files_indexed"] != ["draft.md"]
            or "999%" in bp_idx["full_text"]
            or "888%" in bp_idx["full_text"]
            or bp_idx["recommended_route"] != "rebuttal_or_mixed"
        ):
            failures.append(f"Boilerplate exclusion / route detection failed: {bp_idx}")

        # 6. Contract failure exits invalid (missing output_contract field, case_id mismatch, invalid status)
        bad_contract = td / "bad_contract.json"
        bad_contract.write_text(json.dumps({"case_id": "wrong-id", "status": "bogus"}), encoding="utf-8")
        bad_audit = audit_polishing(bad_contract, case_path=bp_dir / "case.json", strict=False)
        if bad_audit["valid"] or bad_audit["error_count"] < 2:
            failures.append(f"Contract failure audit should be invalid: {bad_audit}")

    # 7. Existing regressions: no false positive on 12.5 % -> 12.5% and double hedge condense, diagnostics, export-diff, missing_file
    missing_idx = index_manuscript(CASES / "missing_draft.md")
    edge_path = c1 / "work" / "edge_tmp.json"
    edge_path.write_text(json.dumps({
        "case_id": "polish-sim-01",
        "status": "success",
        "glossary": [],
        "polished_text": "These results suggest a 12.5% drop under these conditions.",
        "edits": [{"sent_id": "C001", "original": "These results may possibly suggest a 12.5 % drop.", "revised": "These results suggest a 12.5% drop.", "edit_type": "conciseness", "rationale": "Condensed double hedge and fixed % spacing."}],
        "uncertainty": [],
        "change_log": ["Regression test"],
    }, ensure_ascii=False), encoding="utf-8")
    edge_audit = audit_polishing(edge_path, case_path=case_path, strict=True)
    edge_path.unlink(missing_ok=True)
    no_false_positive = edge_audit["valid"] and edge_audit["error_count"] == 0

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
    ms_out_txt = (c1 / "output" / "polished_manuscript.md").read_text(encoding="utf-8")
    diff_ok = (c1 / "output" / "polished_manuscript.md").is_file() and (c1 / "output" / "revision_diff.md").is_file() and "Before" not in ms_out_txt

    if not (no_false_positive and diag_caught and diff_ok and missing_idx["status"] == "missing_file"):
        failures.append("Core regression checks failed.")

    passed = len(failures) == 0
    summary = {
        "baseline_lenient_valid": base_lenient["valid"],
        "baseline_strict_audit": base_strict,
        "with_skill_audit": skill_audit,
        "regression_no_false_positive": no_false_positive,
        "regression_diagnostics": diag_caught,
        "diff_export": diff_exp,
        "missing_file_status": missing_idx["status"],
        "failures": failures,
        "all_checks_passed": passed,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
