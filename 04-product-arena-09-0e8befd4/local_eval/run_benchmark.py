#!/usr/bin/env python3
"""Local Baseline vs Skill benchmark & adversarial checks for Challenge 04 (Nanopublication)."""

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
from prepare_assertions import prepare_assertion_candidates  # noqa: E402
from verify_nanopubs import verify_nanopubs  # noqa: E402


def run_eval() -> Dict[str, Any]:
    c1 = CASES / "nanopub_sim_01"
    (c1 / "input").mkdir(parents=True, exist_ok=True)
    (c1 / "work").mkdir(parents=True, exist_ok=True)
    (c1 / "output").mkdir(parents=True, exist_ok=True)

    paper = """# Catalyst-X Performance Study

## 3. Results

At 450 K under N2 flow, Catalyst-X reduces activation energy by 0.25 eV and improves selectivity to 94.2% [1]. Previous work reported 81.0% selectivity using Catalyst-Y [2].
"""
    src_file = c1 / "input" / "paper.md"
    src_file.write_text(paper, encoding="utf-8")
    case_json = {
        "case_id": "nanopub-sim-01",
        "input_file": str(src_file),
        "output_contract": {
            "required_fields": ["case_id", "status", "nanopublications", "uncertainty", "change_log"]
        },
    }
    (c1 / "input" / "case.json").write_text(json.dumps(case_json, ensure_ascii=False, indent=2), encoding="utf-8")

    cand_path = c1 / "work" / "assertion_candidates.json"
    cands = prepare_assertion_candidates(src_file)
    cand_path.write_text(json.dumps(cands, ensure_ascii=False, indent=2), encoding="utf-8")

    # Baseline simulation: bundles multi-claim sentence, uses uncontrolled relation 'makes better', omits pubinfo/quote match
    base_res = {
        "case_id": "nanopub-sim-01",
        "status": "success",
        "nanopublications": [
            {
                "nanopub_id": "NP-BASE-1",
                "assertion": {
                    "subject": "Catalyst-X",
                    "relation": "makes_better",
                    "object": "activation energy and selectivity",
                    "statement": "Catalyst-X reduces activation energy and also moreover improves selectivity in one big claim.",
                },
                "provenance": {"para_id": "P003", "evidence_quote": "fabricated summary text not verbatim"},
                "pubinfo": {},
            }
        ],
        "uncertainty": [],
        "change_log": ["Simulated baseline"],
    }
    base_path = c1 / "work" / "baseline_result.json"
    base_path.write_text(json.dumps(base_res, ensure_ascii=False, indent=2), encoding="utf-8")
    base_audit = verify_nanopubs(base_path, source_index_path=cand_path, case_path=c1 / "input" / "case.json")

    # With Skill: split compound sentence into 2 atomic direct claims + 1 cited_work claim with exact quotes & conditions
    skill_res = {
        "case_id": "nanopub-sim-01",
        "status": "success",
        "nanopublications": [
            {
                "nanopub_id": "NP-001",
                "assertion": {
                    "subject": "Catalyst-X",
                    "relation": "decreases",
                    "object": "activation energy by 0.25 eV",
                    "qualifiers": "At 450 K under N2 flow",
                    "statement": "Catalyst-X decreases activation energy by 0.25 eV at 450 K under N2 flow.",
                },
                "provenance": {
                    "para_id": "P003",
                    "page": 1,
                    "section": "3. Results",
                    "evidence_quote": "At 450 K under N2 flow, Catalyst-X reduces activation energy by 0.25 eV",
                    "evidence_type": "direct_measurement",
                    "confidence": "high",
                },
                "pubinfo": {"paper_id": "nanopub-sim-01", "doi": "unreported", "title": "Catalyst-X Performance Study", "year": "unreported"},
            },
            {
                "nanopub_id": "NP-002",
                "assertion": {
                    "subject": "Catalyst-X",
                    "relation": "improves",
                    "object": "selectivity to 94.2%",
                    "qualifiers": "At 450 K under N2 flow",
                    "statement": "Catalyst-X improves selectivity to 94.2% at 450 K under N2 flow.",
                },
                "provenance": {
                    "para_id": "P003",
                    "page": 1,
                    "section": "3. Results",
                    "evidence_quote": "improves selectivity to 94.2% [1]",
                    "evidence_type": "direct_measurement",
                    "confidence": "high",
                },
                "pubinfo": {"paper_id": "nanopub-sim-01", "doi": "unreported", "title": "Catalyst-X Performance Study", "year": "unreported"},
            },
            {
                "nanopub_id": "NP-003",
                "assertion": {
                    "subject": "Catalyst-Y",
                    "relation": "reports_value",
                    "object": "81.0% selectivity",
                    "qualifiers": "cited prior work [2]",
                    "statement": "Catalyst-Y achieved 81.0% selectivity in prior work [2].",
                },
                "provenance": {
                    "para_id": "P003",
                    "page": 1,
                    "section": "3. Results",
                    "evidence_quote": "Previous work reported 81.0% selectivity using Catalyst-Y [2]",
                    "evidence_type": "cited_work",
                    "confidence": "medium",
                },
                "pubinfo": {"paper_id": "nanopub-sim-01", "doi": "unreported", "title": "Catalyst-X Performance Study", "year": "unreported"},
            },
        ],
        "uncertainty": [{"item": "DOI and publication year", "reason": "Unreported in excerpt"}],
        "change_log": ["Extracted candidates via prepare_assertions.py", "Split compound claims atomically and exported TriG."],
    }
    skill_path = c1 / "output" / "result.json"
    trig_path = c1 / "output" / "nanopublications.trig"
    skill_path.write_text(json.dumps(skill_res, ensure_ascii=False, indent=2), encoding="utf-8")

    # Also test TriG export directly
    from verify_nanopubs import export_trig  # noqa: E402
    trig_text = export_trig(skill_res["nanopublications"])
    trig_path.write_text(trig_text, encoding="utf-8")
    skill_audit = verify_nanopubs(skill_path, source_index_path=cand_path, case_path=c1 / "input" / "case.json")

    missing_cand = prepare_assertion_candidates(CASES / "missing_np.md")

    # Regression: JSON list with object missing "text", and TriG @prefix : + newline escaping
    bad_json_in = c1 / "work" / "bad_input.json"
    bad_json_in.write_text(json.dumps([{"heading": "Intro"}, {"text": "Catalyst reduces energy by 10%."}]), encoding="utf-8")
    cand_dict_safe = prepare_assertion_candidates(bad_json_in)
    bad_json_in.unlink(missing_ok=True)
    trig_valid = ("@prefix : " in trig_text) and ('\\"' not in trig_text.split("\n")[0])

    passed = (
        cands["candidate_count"] >= 2
        and cand_dict_safe["status"] == "ok"
        and (not base_audit["valid"])
        and base_audit["error_count"] >= 3
        and skill_audit["valid"]
        and skill_audit["error_count"] == 0
        and skill_audit["warning_count"] == 0
        and skill_audit["nanopub_count"] == 3
        and trig_path.is_file() and "@prefix np:" in trig_text and trig_valid
        and missing_cand["status"] == "missing_file"
    )
    summary = {
        "candidates_detected": cands["candidate_count"],
        "baseline_audit": base_audit,
        "with_skill_audit": skill_audit,
        "trig_exported_bytes": trig_path.stat().st_size,
        "missing_file_status": missing_cand["status"],
        "all_checks_passed": passed,
    }
    (Path(__file__).resolve().parent / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    run_eval()
